"""Format a supplied Markdown report. No model calls or chemistry calculations."""
import argparse
from importlib.metadata import version
import json
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from lxml import html
from markdown_it import MarkdownIt
import pymupdf

from .document_input import (SECTIONS, REQUIRED_PARALLEL_PAIRS, compile_body,
                             digest, read_context)
from .input_validation import ROOT
from .figure_presentation import crop_box, export_derivatives, PAIR_GROUPS


SKILL = ROOT / "skill/synthesis-report"
RDKIT_CAPTIONS = {
    "thiol": "2,4-디메틸벤젠티올 구조",
    "aniline": "2-(피페라진-1-일)아닐린 구조",
    "vortioxetine": "보티옥세틴 유리염기 구조",
    "forward_route": "AiZynthFinder 제안 경로의 정방향 구조 도식",
}


def element(tag, **attrs):
    node = OxmlElement(tag)
    for key, value in attrs.items():
        node.set(qn("w:" + key), str(value))
    return node


def new_document(font):
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Mm(17.5)
    section.top_margin = section.bottom_margin = Mm(16)
    for name, size in (("Normal", 9), ("Title", 19), ("Heading 1", 13), ("Heading 2", 11),
                       ("Heading 3", 10), ("Caption", 8.5), ("List Bullet", 9), ("List Number", 9)):
        style = doc.styles[name]
        style.font.name, style.font.size = font, Pt(size)
        style.font.color.rgb = RGBColor(26, 46, 70) if name in ("Title", "Heading 1", "Heading 2") else RGBColor(35, 41, 48)
        fonts = style.element.get_or_add_rPr().rFonts
        for key in tuple(fonts.attrib):
            fonts.attrib.pop(key)
        for script in ("ascii", "hAnsi", "eastAsia", "cs"):
            fonts.set(qn("w:" + script), font)
        style.paragraph_format.widow_control = True
    normal = doc.styles["Normal"].paragraph_format
    normal.line_spacing, normal.space_after = 1.15, Pt(3)
    for name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        style = doc.styles[name]
        style.font.bold = True
        style.paragraph_format.space_before = Pt(6 if name != "Title" else 0)
        style.paragraph_format.space_after = Pt(3)
        style.paragraph_format.keep_with_next = True
    for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    footer = section.footer.paragraphs[0]
    footer.alignment = 1
    footer._p.append(element("w:fldSimple", instr="PAGE"))
    return doc


def add_link(paragraph, label, url):
    if not url.startswith(("https://", "http://")):
        raise ValueError(f"unsupported source link: {url}")
    link = OxmlElement("w:hyperlink")
    reltype = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
    link.set(qn("r:id"), paragraph.part.relate_to(url, reltype, is_external=True))
    run = paragraph.add_run(label)
    run.font.underline = True
    run.font.color.rgb = RGBColor.from_string("244F80")
    link.append(run._r)
    paragraph._p.append(link)


def inline(paragraph, node, styles=()):
    def add(value):
        if value:
            run = paragraph.add_run(unbreak_units(value))
            run.bold = True if "strong" in styles else None
            run.italic = True if "em" in styles else None
            run.font.subscript = "sub" in styles
            if "sup" in styles:
                run.font.superscript = True

    add(node.text)
    for child in node:
        if child.tag == "a":
            add_link(paragraph, child.text_content(), child.get("href", ""))
        elif child.tag == "br":
            paragraph.add_run().add_break()
        elif child.tag in {"strong", "em", "code", "sup", "sub"}:
            inline(paragraph, child, (*styles, child.tag))
        else:
            raise ValueError(f"unsupported Markdown inline element: {child.tag}")
        add(child.tail)


def unbreak_units(value):
    return re.sub(r'(?<=\d) +(?=(?:°C|K|Å[²³]?|eV|D|kJ/mol|g/mol|mg/L|mmHg|nm|mm|cm)(?:\b|[²³]))', '\u00a0', value)


def add_table(doc, rows, weights, compact=True):
    if any(len(row) != len(weights) for row in rows):
        raise ValueError("inconsistent table width")
    if doc.paragraphs and doc.paragraphs[-1].text:
        doc.paragraphs[-1].paragraph_format.keep_with_next = True
    aliases = {}
    def compact_identifier(text):
        def replace(match):
            original = match.group()
            key = aliases.setdefault(original, f'E{len(aliases)+1}')
            return key
        return re.sub(r'(?<![A-Za-z0-9])(?:[A-Za-z0-9_.-]+[/\\])+[A-Za-z0-9_.-]{8,}|[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_.-]{27,}', replace, text)
    table = doc.add_table(rows=0, cols=len(weights))
    # Keep short tables together; long tables retain repeated headers and intact rows.
    short = len(rows) <= 5 and sum(len(v if isinstance(v,str) else v.text_content()) for r in rows for v in r) < 1600
    table.style, table.autofit = "Table Grid", False
    for column, weight in zip(table.columns, weights):
        column.width = Mm(175 * weight / sum(weights))
    for index, content in enumerate(rows):
        row = table.add_row()
        props = row._tr.get_or_add_trPr()
        props.append(element("w:cantSplit"))
        if index == 0:
            props.append(element("w:tblHeader"))
        for col, cell, value in zip(table.columns, row.cells, content):
            cell.width = col.width
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            margins = element("w:tcMar")
            for side in ("top", "bottom", "left", "right"):
                margins.append(element("w:" + side, w=60, type="dxa"))
            cell._tc.get_or_add_tcPr().append(margins)
            paragraph.paragraph_format.keep_with_next = index == 0 or (short and index < len(rows)-1)
            if isinstance(value, str):
                paragraph.add_run(unbreak_units(value))
            else:
                inline(paragraph, value)
            if compact:
                for run in paragraph.runs:
                    run.text = compact_identifier(run.text)
            cell_text = paragraph.text.strip()
            if index > 0 and re.fullmatch(r'[−+\-]?[0-9][0-9.eE%−+\-\s/°CKÅ²³]*', cell_text):
                paragraph.alignment = 2
            for run in paragraph.runs:
                run.font.size = Pt(8.5)
                if index == 0:
                    run.bold = True
            if index == 0:
                cell._tc.get_or_add_tcPr().append(element("w:shd", fill="EDF2F6"))

    if aliases:
        p = doc.add_paragraph('; '.join(f'{label}: {original}' for original,label in aliases.items()))
        p.paragraph_format.keep_together = True
        for run in p.runs:
            run.font.size = Pt(8.5)
    if aliases:
        if not hasattr(doc.part, '_presentation_aliases'):
            doc.part._presentation_aliases = []
        doc.part._presentation_aliases.append(aliases)


def table_weights(rows):
    """Bound content-based widths so long identifiers cannot monopolize the page."""
    return [max(8, min(45, max(len(v if isinstance(v, str) else v.text_content())
                                 for v in column))) for column in zip(*rows)]


def add_conditions(doc, context):
    from .compact_conditions import condition_layout
    definitions, askcos, parrot, notes = condition_layout(context)
    for text in definitions:
        doc.add_paragraph(text)
    doc.add_paragraph("ASKCOS", style="Heading 3")
    add_table(doc, askcos, (0.65, 2.9, 2.2, 2.6, 2.7))
    doc.add_paragraph("Parrot", style="Heading 3")
    add_table(doc, parrot, (0.7, 1.2, 1.2, 1.2, 1.2))
    for text in notes:
        p = doc.add_paragraph(text)
        for run in p.runs:
            run.font.size = Pt(8.5)


def condition_rows(context):
    rows = [("모델·순위·점수", "원본 성분·역할·amt(단위 미확인)", "온도")]
    for item in context["model_outputs"]["conditions"]:
        if isinstance(item["raw_agents"], list):
            agents = ", ".join(f"{a.get('smi_or_name', '')} ({a.get('role') or '역할 미지정'}"
                               + (f", amt {a['amt']:g}" if isinstance(a.get('amt'), (int, float)) else "")
                               + ")" for a in item["raw_agents"] if a.get("smi_or_name") != "[EOS]")
        else:
            agents = ", ".join(f"{slot}: {('종료 토큰 [EOS]' if value == '[EOS]' else value or '빈 슬롯')}"
                               for slot, value in item["raw_agents"].items())
        k, c = item["temperature_kelvin"], item["temperature_celsius"]
        score = item["source_score"]
        rows.append((f"{item['source_model'].upper()} {item['rank']}\n점수 {score:g}" if score is not None else
                     f"{item['source_model'].upper()} {item['rank']}\n점수 미제공", agents,
                     "미제공" if k is None else f"{k:.2f} K / {c:.2f} °C"))
    if len(rows) != 7:
        raise ValueError("expected six condition candidates")
    return rows


def literature_rows(context):
    block = context["literature_yield_comparisons"]
    scopes = {"single_step": "단일 단계", "multistep_overall": "여러 단계 총수율",
              "salt_conversion": "염 형태 전환"}
    bases = {"isolated_product": "분리 생성물", "recovered_oil_after_evaporation": "농축 후 회수한 오일"}
    forms = {"nitro_intermediate": "니트로 중간체", "neutral_aniline_intermediate": "중성 아닐린 중간체",
             "hydrochloride": "염산염", "free_base": "유리염기", "fumarate": "푸마르산염",
             "hydrobromide": "브로민화수소산염", "sulfoxide_intermediate": "설폭사이드 중간체"}
    rows = [("출처·위치", "변환과 생성물", "수율·범위·기준")]
    for row in block["records"]:
        product = row["product"]
        rows.append((row["source_id"] + "\n" + row["locator"],
                     row["reaction_type"] + "\n" + product["name"] + f" ({forms[product['form']]})",
                     f"{row['yield_percent']:g}%\n" + scopes.get(row["yield_scope"], row["yield_scope"])
                     + "\n" + bases.get(row["yield_basis"], row["yield_basis"])))
    if len(rows) != 10:
        raise ValueError("expected nine literature records")
    return rows


def add_sources(doc, context):
    if "reference_registry" in context.get("report_facts", {}):
        return  # The consolidated registry prints each patent once.
    block = context["literature_yield_comparisons"]
    for key in dict.fromkeys(r["source_id"] for r in block["records"]):
        src = block["sources"][key]
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        p.add_run(f"{src['patent_number']}. {src['title']}. ")
        add_link(p, "원문", src["url"])
        for run in p.runs:
            run.font.size = Pt(8.5)


def step3_rows(context, marker):
    facts = context["report_facts"]
    if marker == "{{model_comparison_table}}":
        rows = [("모델", "수행 목적", "실행 상태", "한계")]
        rows += [(r["model_id"], r["purpose"], r["status"], r["limitation"])
                 for r in facts["model_comparison"]]
        expected = 7
    elif marker == "{{candidate_evidence_table}}":
        rows = [("후보", "원본 성분", "검토 근거", "추가 확인")]
        rows += [(r["review_id"], r["review"]["components"],
                  r["review"]["fit"] + " " + r["review"]["interaction"], r["review"]["check"])
                 for r in facts["condition_candidate_reviews"]]
        expected = 7
    elif marker == "{{literature_comparison_table}}":
        rows = [("특허·실시예", "반응·출발물질·생성물", "수율·기준", "az-1과의 차이")]
        scopes = {"single_step": "단일 단계", "multistep_overall": "여러 단계 총수율", "salt_conversion": "염 형태 전환"}
        bases = {"isolated_product": "분리 생성물", "recovered_oil_after_evaporation": "농축 후 회수 오일"}
        forms = {"free_base": "유리염기", "hydrochloride": "염산염", "fumarate": "푸마르산염",
                 "hydrobromide": "브로민화수소산염", "nitro_intermediate": "니트로 중간체",
                 "neutral_aniline_intermediate": "중성 아닐린 중간체", "sulfoxide_intermediate": "설폭사이드 중간체"}
        rows += [(r["source_id"] + " " + r["locator"],
                  r["reaction_type"] + "; " + ", ".join(map(str, r["reactants"])) + "; "
                  + r["product"]["name"] + " (" + forms.get(r["product"]["form"], r["product"]["form"]) + ")",
                  f"{r['yield_percent']:g}% · {scopes.get(r['yield_scope'], r['yield_scope'])} · {bases.get(r['yield_basis'], r['yield_basis'])}",
                  r["az_1"]["reason"])
                 for r in facts["literature_comparison_rows"]]
        expected = 10
    elif marker == "{{reference_registry_table}}":
        rows = [("출처", "원문")]
        titles = {"model:aizynthfinder": "AiZynthFinder 공식 저장소", "model:synthex": "SynTHeX 공식 저장소",
                  "model:askcos": "ASKCOS 공식 저장소", "model:parrot": "Parrot 공식 저장소",
                  "model:yieldbert": "Yield-BERT 공식 저장소", "model:drfp_regression": "DRFP 공식 저장소",
                  "patent:example9": "EP2894154A1, Example 9", "mopac": "MOPAC 공식 안내",
                  "mopac-pka": "MOPAC pKa 매뉴얼", "epi-suite": "EPI Suite",
                  "discovery-studio": "BIOVIA Discovery Studio Visualizer", "rdkit": "RDKit: Open-source cheminformatics",
                  "pubchem": "PubChem: Vortioxetine (CID 9966051)", "drug-pharmacology": "DailyMed: Vortioxetine"}
        titles.update({"literature:"+k: v["title"] for k,v in context["literature_yield_comparisons"]["sources"].items()})
        rows += [(titles.get(r["id"], r["id"].replace("pka:reference-1", "티오페놀 pKa 참고자료").replace("pka:reference-2", "탄산수소 이온 pKa 참고자료").replace("pka:target-prediction", "대상 티올 pKa 예측자료")),
                  r["url"] or "출처 미확인") for r in facts["reference_registry"]]
        expected = len(facts["reference_registry"]) + 1
    else:
        raise ValueError("unknown STEP 3 table marker")
    if len(rows) != expected:
        raise ValueError("STEP 3 table row count mismatch")
    return rows


def quantitative_rows(context, marker):
    facts = context["report_facts"]
    if marker == "{{atom_balance_table}}":
        b = facts["atom_balance"]
        if b["complete_stoichiometric_balance"] != "not_checked":
            raise ValueError("partial atom balance status changed")
        return [("원소", "제시 반응물", "생성물"), *[(r["element"], str(r["reactants"]), str(r["product"])) for r in b["element_table"]],
                ("한계", "시약·부산물 생략", "완전한 화학양론 미검증")]
    if marker == "{{mopac_reactants_table}}":
        rows = [("화학종", "형식전하·황 부분전하", "HOMO/LUMO·간격 (eV)", "S–H (Å)", "C–S·최종 기울기·수렴")]
        for x in facts["mopac_reactants"]["species"]:
            rows.append((x["species"], f"{x['total_formal_charge_e']}; {x['sulfur_partial_charge_e']}",
                         f"{x['homo_ev']}/{x['lumo_ev']}; {x['gap_ev_derived']}",
                         f"{x['s_h_angstrom']:.3f}" if x['s_h_angstrom'] is not None else "해당 없음",
                         f"{x['c_s_angstrom']:.3f} Å; 기울기 {x['gradient_norm_kcal_mol_angstrom']:.3f} kcal/mol/Å; "
                         + ("수렴" if x['optimization_converged'] else "미수렴")))
        return rows
    if marker == "{{pka_sources_table}}":
        p = facts["pka_reference_comparison"]
        return [("대상", "pKa", "자료 유형·출처"),
                (p["target"]["name"], f"{p['target']['secondary_prediction']['value']} ± {p['target']['secondary_prediction']['uncertainty_as_displayed']}",
                 "외부 예측 · " + p["target"]["secondary_prediction"]["url"]),
                *[(r["name"], str(r["pka"]), r["type"] + " · " + r["url"]) for r in p["references"]]]
    if marker == "{{epi_phase_table}}":
        return [("물질", "ASKCOS 순위", "온도 °C", "녹는점/끓는점 °C", "순수 물질 예상 상태"),
                *[(r["material_id"], str(r["askcos_rank"]), str(r["temperature_c_display"]),
                   f"{r['melting_point_c_display']}/{r['boiling_point_c_display']}", r["predicted_pure_phase"])
                  for r in facts["epi_phase_comparisons"]["rows"]]]
    if marker == "{{accessibility_table}}":
        return [("반응 중심", "SASA Å²", "노출 비율", "4 Å 내 원자", "방향별 접근 비율"),
                *[(f"{r['species']} map {r['reaction_map']} / SDF {r['sdf_atom_1based']}",
                   f"{r['center_sasa_angstrom2']:.2f}", f"{r['exposed_fraction']:.3f}",
                   str(r["atoms_within_4_angstrom"]), f"{r['radial_unblocked_fraction']:.3f} (노출 비율과 동일 표본)")
                  for r in facts["accessibility_reactants"]["materials"]]]
    raise ValueError("unknown quantitative table marker")


def figure_crop(fig, root):
    """Crop fractions matching the auditable, lossless PNG derivative."""
    l,t,r,b = crop_box(fig, root)
    w,h = fig['size']
    return l/w, t/h, (w-r)/w, (h-b)/h


def add_figure(doc, fig, number, root, max_width=164):
    pic = doc.add_paragraph()
    pic.alignment = 1
    pic.paragraph_format.keep_with_next = True
    w, h = fig["size"]
    crop = figure_crop(fig, root)
    w, h = w * (1-crop[0]-crop[2]), h * (1-crop[1]-crop[3])
    width = min(164, 92 * w / h) if fig["id"] not in {"thiol", "aniline", "vortioxetine"} else 91
    if fig['id'] == 'forward_route':
        width = 170
    if fig['id'] in {'route_comparison','bond_changes','conditions_yield'}:
        width = 175
    width = min(width, max_width if fig['id'] != 'forward_route' else 175)
    shape = pic.add_run().add_picture(str(root / fig["path"]), width=Mm(width), height=Mm(width*h/w))
    if any(crop):
        fill = shape._inline.graphic.graphicData.pic.blipFill
        rect = OxmlElement('a:srcRect')
        for key, value in zip(('l','t','r','b'), crop):
            rect.set(key, str(round(value*100000)))
        fill.insert(1, rect)
    pic._p.xpath(".//wp:docPr")[0].set("descr", fig.get("description") or RDKIT_CAPTIONS[fig["id"]])
    title = fig.get("title") or RDKIT_CAPTIONS[fig["id"]]
    caption = doc.add_paragraph(f"그림 {number}. {title}", style="Caption")
    caption.paragraph_format.keep_together = True
    caption.paragraph_format.keep_with_next = False
    suffix = fig.get("description", "출처 RDKit 구조 및 경로 도식")
    if reading := fig.get("displayed_measurement"):
        unit = {"angstrom": " Å", "degree": "°"}[reading["unit"]]
        value = f"{reading['value']:.{reading['displayed_precision']}f}".replace("-", "−")
        suffix += f" 표시값 {value}{unit}."
    caption.add_run("\n" + suffix)


def render_docx(compiled, context, figures, numbers, root, destination, font):
    markdown = MarkdownIt("commonmark", {"html": False}).enable("table")
    # Only semantic typographic tags survive; arbitrary HTML is rendered as text.
    markup = markdown.render(compiled)
    for tag in ("sup", "sub"):
        markup = markup.replace(f"&lt;{tag}&gt;", f"<{tag}>").replace(f"&lt;/{tag}&gt;", f"</{tag}>")
    doc = new_document(font)
    inserted, blocks = [], []
    heading_counts = [0, 0, 0]
    nodes = list(html.fragment_fromstring(markup, create_parent=True))
    # A bare reference repeats the caption without adding prose. The caption carries it.
    nodes = [n for n in nodes if not (n.tag == 'p' and re.fullmatch(r'그림 [0-9]+', n.text_content().strip()))]
    consumed = set()
    for node_index, node in enumerate(nodes):
        if node_index in consumed:
            continue
        text = node.text_content()
        if node.tag in ("h1", "h2", "h3", "h4"):
            p = doc.add_paragraph(style={"h1": "Title", "h2": "Heading 1",
                                         "h3": "Heading 2", "h4": "Heading 3"}[node.tag])
            if node.tag != "h1":
                level = int(node.tag[1]) - 2
                heading_counts[level] += 1
                heading_counts[level + 1:] = [0] * (2 - level)
                p.add_run(".".join(map(str, heading_counts[:level + 1])) + ". ")
            inline(p, node)
        elif node.tag == "p" and text.startswith("{{figure:") and text.endswith("}}"):
            key = text[9:-2]
            if key == "bond_changes":
                nearby = " ".join(n.text_content() for n in nodes[max(0, node_index-3):node_index]
                                  if n.tag in ("p", "table"))
                if not all(atom in nearby for atom in ("C7", "N22", "S6", "N13")):
                    raise ValueError("bond_changes must follow its authored atom-mapping explanation")
            next_node = nodes[node_index+1] if node_index+1 < len(nodes) else None
            next_text = next_node.text_content() if next_node is not None else ''
            if (next_node is not None and next_node.tag == 'p' and next_text.startswith('{{figure:')
                    and next_text.endswith('}}') and (key, next_text[9:-2]) in PAIR_GROUPS):
                other = next_text[9:-2]
                panel = doc.add_table(rows=1, cols=2)
                panel.autofit = False
                panel.rows[0]._tr.get_or_add_trPr().append(element('w:cantSplit'))
                for cell, figure_id in zip(panel.rows[0].cells, (key, other)):
                    cell.width = Mm(87.5)
                    add_figure(cell, figures[figure_id], numbers[figure_id], root, 80)
                inserted.extend((key, other))
                consumed.add(node_index+1)
            else:
                add_figure(doc, figures[key], numbers[key], root)
                inserted.append(key)
        elif node.tag == "p" and text in ("{{condition_table}}", "{{literature_sources}}",
                                            "{{model_comparison_table}}", "{{candidate_evidence_table}}",
                                            "{{literature_comparison_table}}", "{{reference_registry_table}}",
                                            "{{atom_balance_table}}", "{{mopac_reactants_table}}",
                                            "{{pka_sources_table}}", "{{epi_phase_table}}", "{{accessibility_table}}"):
            blocks.append(text)
            if text == "{{condition_table}}":
                add_conditions(doc, context)
            else:
                if text == "{{literature_sources}}":
                    add_sources(doc, context)
                elif text in {"{{atom_balance_table}}", "{{mopac_reactants_table}}", "{{pka_sources_table}}",
                              "{{epi_phase_table}}", "{{accessibility_table}}"}:
                    if text == "{{accessibility_table}}":
                        add_table(doc, quantitative_rows(context, text), (2, 1.5, 1.5, 1, 1), compact=False)
                    elif text in {"{{atom_balance_table}}", "{{pka_sources_table}}"}:
                        add_table(doc, quantitative_rows(context, text), (1, 1, 2), compact=False)
                    else:
                        add_table(doc, quantitative_rows(context, text), (1, 1, 1.5, 1.5, 1.5), compact=False)
                else:
                    widths = ((0.8, 1.2, 4.1, 1.9) if text == "{{candidate_evidence_table}}" else
                              (2.3, 5.7) if text == "{{reference_registry_table}}" else (1.3, 2.3, 1.3, 3.0))
                    add_table(doc, step3_rows(context, text), widths,
                              compact=text != "{{reference_registry_table}}")
        elif node.tag == "p":
            p = doc.add_paragraph()
            inline(p, node)
            if text.startswith("그림 ") and len(text) < 15:
                p.paragraph_format.keep_with_next = True
        elif node.tag in ("ol", "ul"):
            for index, item in enumerate(node, int(node.get("start", "1"))):
                p = doc.add_paragraph(style="Normal" if node.tag == "ol" else "List Bullet")
                if node.tag == "ol":
                    p.add_run(f"{index}. ")
                inline(p, item)
        elif node.tag == "table":
            rows = [list(row) for row in node.xpath("./thead/tr|./tbody/tr")]
            if not 1 <= len(rows[0]) <= 5:
                raise ValueError("keep custom tables to at most five columns")
            add_table(doc, rows, table_weights(rows))
        else:
            raise ValueError(f"unsupported Markdown block: {node.tag}")
    if inserted != list(numbers) or len(blocks) != (11 if "model_comparison" in context["report_facts"] else 2):
        raise ValueError("markers must render as standalone top-level paragraphs")
    doc.save(destination)
    (destination.parent/'table_identifiers.json').write_text(
        json.dumps(getattr(doc.part, '_presentation_aliases', []), ensure_ascii=False, indent=2)+'\n', 'utf-8')
    def squash(value):
        return re.sub(r'\s+', '', value)
    actual = squash(''.join(doc.element.xpath('.//w:t/text()')))
    checked = 0
    for node in nodes:
        if node.tag in ('p','h1','h2','h3','h4','ol','ul','table'):
            texts = [n.text_content() for n in node.xpath('.//li|.//th|.//td')] if node.tag in ('ol','ul','table') else [node.text_content()]
            for value in texts:
                if value.startswith('{{'):
                    continue
                if squash(value) not in actual:
                    raise ValueError(f'DOCX lost authored content: {value[:100]}')
                checked += 1
    (destination.parent/'content_preservation.json').write_text(json.dumps(
        dict(status='pass', checked_authored_blocks_or_cells=checked,
             policy='Every authored paragraph, heading, list item and table cell retained; standalone figure references merged with captions.'),
        ensure_ascii=False,indent=2)+'\n','utf-8')
    with ZipFile(destination) as package:
        media = {package.read(name) for name in package.namelist() if name.startswith("word/media/")}
    saved = Document(destination)
    if (len(saved.inline_shapes) != len(figures)
            or media != {(root / fig["path"]).read_bytes() for fig in figures.values()}):
        raise ValueError("DOCX embedded images differ from verified originals")


def verify_docx_parallel_layout(docx_path, figures, root):
    """Verify each required pair is one DOCX table row, left to right."""
    ns = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
        "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
        "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
        "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
    }
    with ZipFile(docx_path) as package:
        tree = ET.fromstring(package.read("word/document.xml"))
        rels = ET.fromstring(package.read("word/_rels/document.xml.rels"))
        targets = {
            rel.attrib["Id"]: "word/" + rel.attrib["Target"].lstrip("/")
            for rel in rels.findall("pr:Relationship", ns)
            if rel.attrib.get("Type", "").endswith("/image")
        }
        source_by_bytes = {(root / fig["path"]).read_bytes(): key for key, fig in figures.items()}
        # Historical regression DOCX files may not retain the source tree.  In
        # that read-only case, mediaN follows the verified figure insertion
        # order; the byte mapping above remains authoritative for production.
        figure_order = list(figures)
        media_order = sorted(targets.values(), key=lambda x: int(re.search(r"image(\d+)", x).group(1)))
        fallback = {target: figure_order[i] for i, target in enumerate(media_order)
                    if i < len(figure_order)}
        rows = []
        for row in tree.findall(".//w:tbl/w:tr", ns):
            cells = []
            for cell in row.findall("w:tc", ns):
                ids = []
                for blip in cell.findall(".//a:blip", ns):
                    rid = blip.attrib.get("{" + ns["r"] + "}embed")
                    target = targets.get(rid)
                    if target and target in package.namelist():
                        figure_id = source_by_bytes.get(package.read(target), fallback.get(target))
                        if figure_id:
                            ids.append(figure_id)
                cells.append(ids)
            rows.append(cells)
    valid = []
    for left, right in REQUIRED_PARALLEL_PAIRS:
        if any(len(cells) == 2 and cells[0] == [left] and cells[1] == [right]
               for cells in rows):
            valid.append([left, right])
    missing = [list(pair) for pair in REQUIRED_PARALLEL_PAIRS if list(pair) not in valid]
    return {
        "required_parallel_pairs": len(REQUIRED_PARALLEL_PAIRS),
        "actual_parallel_pairs": len(valid),
        "valid_pairs": valid,
        "missing_or_misplaced_pairs": missing,
        "status": "pass" if not missing else "fail",
    }


def convert(docx, pdf, backend, figure_count):
    if backend == "word":
        command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-File",
                   str(ROOT / "tools/export_report_pdf.ps1"), str(docx), str(pdf), str(figure_count)]
        result = subprocess.run(command, check=True, timeout=120, capture_output=True, text=True)
        return result.stdout.strip()
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise ValueError("install LibreOffice and make soffice available in PATH")
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([soffice, f"-env:UserInstallation={Path(profile).resolve().as_uri()}", "--headless",
                        "--convert-to", "pdf:writer_pdf_Export", "--outdir", str(pdf.parent), str(docx)],
                       check=True, timeout=120, capture_output=True)
    return subprocess.run([soffice, "--version"], timeout=20, check=True,
                          capture_output=True, text=True).stdout.strip()


def verify_pdf(pdf, figures, numbers, preview_dir=None, root=None):
    with pymupdf.open(pdf) as document:
        expected = []
        for k in numbers:
            c = figure_crop(figures[k], root) if root is not None else (0,0,0,0)
            w, h = figures[k]['size']
            expected.append(w*(1-c[0]-c[2])/(h*(1-c[1]-c[3])))
        expected.sort()
        found, lines = [], []
        for n, page in enumerate(document, 1):
            lines.extend(page.get_text().splitlines())
            for info in page.get_image_info():
                rect = pymupdf.Rect(info["bbox"])
                if not rect or not page.rect.contains(rect):
                    raise ValueError(f"image outside PDF page bounds on page {n}")
                found.append(rect.width / rect.height)
            if preview_dir is not None:
                page.get_pixmap(matrix=pymupdf.Matrix(1.25, 1.25)).save(preview_dir / f"page-{n:02}.png")
        # Office export may resample images; compare each placed image's aspect ratio.
        if len(found) != len(expected) or any(abs(a / b - 1) > .02 for a, b in zip(sorted(found), expected)):
            raise ValueError("PDF rendered image count or proportions differ from expected figures")
        for number in numbers.values():
            if sum(line.startswith(f"그림 {number}. ") for line in lines) != 1:
                raise ValueError(f"missing or repeated PDF caption {number}")
        return len(document), len(found)


def skill_hashes():
    return {p.relative_to(SKILL).as_posix(): digest(p)
            for p in sorted([SKILL / "SKILL.md", *SKILL.glob("references/*.md")])}


def build(context_path, markdown_path, output, backend, font, previews=False, expected_skill=None, docx_only=False):
    context, run, figures = read_context(context_path)
    body = markdown_path.read_text(encoding="utf-8-sig")
    compiled, numbers = compile_body(body, context, figures)
    skill = skill_hashes()
    if expected_skill is not None and json.loads(expected_skill.read_bytes()) != skill:
        raise ValueError("Skill bundle changed from authoring snapshot")
    output.mkdir(parents=True, exist_ok=False)
    docx, pdf = output / "report.docx", output / "report.pdf"
    figure_manifest = export_derivatives(figures, numbers, context_path.parent, output)
    render_docx(compiled, context, figures, numbers, context_path.parent, docx, font)
    parallel_layout = verify_docx_parallel_layout(docx, figures, context_path.parent)
    if docx_only:
        docx_text = json.loads((output / "content_preservation.json").read_text(encoding="utf-8"))
        validation = {
            "status": ("docx_only_pass" if parallel_layout["status"] == "pass" and docx_text.get("status") == "pass"
                       else "docx_verification_failed"),
            "run_id": run["run_id"], "context_sha256": digest(context_path), "markdown_sha256": digest(markdown_path),
            "skill_sha256": skill, "skill_snapshot_matched": expected_skill is not None,
            "submitter_config_used": False, "development_stage": "2.1.2 final-analysis-contract; DOCX-only",
            "figure_manifest": "figure_manifest.json", "authored_content_preservation": "content_preservation.json",
            "original_image_count": figure_manifest["original_image_count"],
            "generated_image_count": figure_manifest["generated_image_count"],
            "skill_version": next(line.split(":", 1)[1].strip().strip('"') for line in
                                  (SKILL / "SKILL.md").read_text("utf-8").splitlines()
                                  if line.startswith("  version:")),
            "docx_text_preservation": docx_text, "docx_original_images": len(figures),
            "pdf_page_count": None, "page_count_verification": "unverified",
            "pdf_conversion": "not_performed", "pdf_inspection": "not_performed",
            "pdf_preview_generation": "not_performed", "full_docx_pdf_validation": "not_performed",
            "parallel_layout": parallel_layout,
            "automated_checks": ["context and artifact hashes", "18 required Markdown data markers",
                                 "17 figures and six parallel pairs", "DOCX embedded image bytes and content preservation",
                                 "DOCX required parallel pair layout"],
            "visual_review": "pending", "chemical_prose_review": "pending",
        }
        (output / "validation.json").write_text(json.dumps(validation, ensure_ascii=False, indent=2) + "\n", "utf-8")
        (output / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.relative_to(output).as_posix()}\n" for p in
                                                     sorted(p for p in output.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")), "ascii")
        return validation
    backend_version = convert(docx, pdf, backend, len(figures))
    pages, images = verify_pdf(pdf, figures, numbers, output if previews else None, context_path.parent)
    from .layout_audit import inspect_pdf, verify_pdf_text
    layout = inspect_pdf(pdf, numbers)
    text_check = verify_pdf_text(docx, pdf)
    (output/'layout_audit.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n','utf-8')
    (output/'pdf_text_preservation.json').write_text(json.dumps(text_check,ensure_ascii=False,indent=2)+'\n','utf-8')
    validation = {
        "status": ("pass" if pages <= 20 and parallel_layout["status"] == "pass"
                   else ("parallel_layout_failed" if parallel_layout["status"] != "pass"
                         else "page_limit_exceeded")),
        "run_id": run["run_id"], "context_sha256": digest(context_path), "markdown_sha256": digest(markdown_path),
        "skill_sha256": skill, "skill_snapshot_matched": expected_skill is not None,
        "submitter_config_used": False,
        "development_stage": "2.1.2 final-analysis-contract; active Skill document revision",
        "figure_manifest": "figure_manifest.json",
        "layout_audit": "layout_audit.json",
        "authored_content_preservation": "content_preservation.json",
        "pdf_text_preservation": text_check,
        "original_image_count": figure_manifest["original_image_count"],
        "generated_image_count": figure_manifest["generated_image_count"],
        "skill_version": next(line.split(":", 1)[1].strip().strip('"') for line in
                              (SKILL / "SKILL.md").read_text("utf-8").splitlines()
                              if line.startswith("  version:")),
        "converter": backend, "converter_version": backend_version, "font": font,
        "dependencies": {k: version(k) for k in ("python-docx", "markdown-it-py", "PyMuPDF")},
        "pdf_page_count": pages, "page_limit_including_cover_and_references": 20,
        "docx_original_images": len(figures), "pdf_placed_images": images, "figure_numbers": numbers,
        "parallel_layout": parallel_layout,
        "automated_checks": ["context and artifact hashes", "source-backed required markers",
                             "DOCX exact embedded PNG bytes", "DOCX required parallel pair layout",
                             "PDF page count, image bounds, ratios and captions"],
        "visual_review": "pending", "chemical_prose_review": "pending",
    }
    (output / "validation.json").write_text(json.dumps(validation, ensure_ascii=False, indent=2) + "\n", "utf-8")
    (output / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.relative_to(output).as_posix()}\n" for p in
                                                 sorted(p for p in output.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")), "ascii")
    return validation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("context", "markdown", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--backend", choices=("word", "libreoffice"), required=True)
    parser.add_argument("--font", default="Malgun Gothic")
    parser.add_argument("--previews", action="store_true")
    parser.add_argument("--expected-skill", type=Path)
    parser.add_argument("--docx-only", action="store_true", help="Generate and verify DOCX without converting or inspecting PDF")
    opts = parser.parse_args()
    try:
        result = build(opts.context.resolve(), opts.markdown.resolve(), opts.output.resolve(),
                       opts.backend, opts.font, opts.previews, opts.expected_skill, opts.docx_only)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Document generation/verification failed: {exc}\n"
                       f"{getattr(exc, 'stderr', '') or ''}\n")
    if opts.docx_only:
        print(f"{result['status']} | DOCX only | page count unverified")
    else:
        print(f"{result['status']} | {result['pdf_page_count']} pages | {result['pdf_placed_images']} figures")
    return 0 if result["status"] in ("pass", "docx_only_pass") else 2


if __name__ == "__main__":
    raise SystemExit(main())
