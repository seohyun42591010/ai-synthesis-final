"""Evidence-backed tokens for a Solar-authored Markdown report."""
from hashlib import sha256
import json
import re
import xml.etree.ElementTree as ET

from .build_context import validate_context


SECTIONS = (
    "연구 개요 및 대상 화합물", "AI 역합성 경로 분석", "반응 조건 예측 및 비교",
    "수율 모델 적용성 및 문헌 수율 비교", "MOPAC 양자화학 분석", "EPI Suite 물성 예측",
    "Discovery Studio 입체구조 분석", "종합 논의 및 결론", "참고문헌",
)
TOKEN = re.compile(r"\{\{([a-z][a-z0-9_:-]*)\}\}")
FORBIDDEN = re.compile(
    r"unrecognized|템플릿\s*(?:미\s*매칭|매칭\s*실패|검색\s*실패)|"
    r"기존\s*템플릿.{0,30}라벨링하지\s*못|싸일렌|자일렌|축합|아임계|"
    r"그림\s*[0-9]|!\[|\b[0-9a-f]{64}\b|"
    r"(?:육안|픽셀).{0,18}(?:확인|검사|검증)(?:하였|하였다|했|완료)", re.I)

REQUIRED_PARALLEL_PAIRS = (
    ("thiol", "aniline"),
    ("ds_ball_and_stick", "ds_space_filling"),
    ("ds_bond_distance", "ds_bond_angle"),
    ("ds_dihedral_angle", "ds_nonbonded_distance"),
    ("ds_rf_thiol_ball_and_stick", "ds_rf_thiol_cpk"),
    ("ds_rf_aniline_ball_and_stick", "ds_rf_aniline_cpk"),
)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_context(path):
    root = path.parent.resolve()
    manifest = json.loads((root / "run_manifest.json").read_bytes())
    if manifest["phase"] != "B-2" or manifest["run_mode"] != "report_reproduce":
        raise ValueError("a verified B-2 report input is required")
    if path.name != "report_context.json" or manifest["artifacts"][path.name] != digest(path):
        raise ValueError("report_context.json hash mismatch")
    for rel, expected in manifest["artifacts"].items():
        artifact = (root / rel).resolve()
        if not artifact.is_relative_to(root) or not artifact.is_file() or digest(artifact) != expected:
            raise ValueError(f"missing or changed artifact: {rel}")
    context = json.loads(path.read_bytes())
    validate_context(context, root)
    if "report_facts" not in context:
        raise ValueError("prepare-report must provide report_facts")
    figures = {}
    for fig in context["figures"]:
        registered = context["evidence"][fig["evidence_id"]]
        if (fig["id"] in figures or fig["path"] != registered["path"]
                or fig.get("sha256", registered["sha256"]) != registered["sha256"]
                or manifest["artifacts"].get(fig["path"]) != registered["sha256"]):
            raise ValueError(f"invalid figure link: {fig['id']}")
        figures[fig["id"]] = {**fig, "sha256": registered["sha256"]}
    expected_ids = {f["id"] for f in context["figures"]}
    from .figure_presentation import REQUIRED_ORIGINALS
    if len(figures) != len(expected_ids) or not REQUIRED_ORIGINALS.issubset(figures):
        raise ValueError("verified figure manifest must contain the 14 required originals (additional verified figures allowed)")
    return context, manifest, figures


def facts(context):
    outputs = context["model_outputs"]["aizynthfinder"]
    route, = [r for r in outputs["routes"] if r["route_id"] == outputs["selected_route_id"]]
    label = route["steps"][0]["reaction_class"]["label"]
    public = context["report_facts"]
    precursor = next(v for v in public["precursor_names"].values()
                     if v["canonical_smiles"] == "Sc1ccccc1N1CCNCC1")
    bonus = context["bonus_analyses"]
    mopac = bonus["mopac"]["result"]["values"]
    gap = public["derived"]["homo_lumo_gap"]["value"]
    epi = bonus["epi_suite"]["result"]["predictions"]
    ds = bonus["discovery_studio"]["result"]
    external = ds["external_rdkit_calculations"]
    distance = external["S_to_nitrogen_distances_angstrom"]["S6···N13_aryl_bound"]
    direct = ds["discovery_studio_direct"]["measurements"]["S···N_nonbonded_distance"]["value"]
    b = public["derived"]["s6_n13_bondi_comparison"]
    bondi = next(r["radii_sum_angstrom"] for r in
                 external["vdw_contact_analysis"]["pairs_excluding_1_2_and_1_3_bonded_atoms"]
                 if r["atoms_one_based"] == [6, 13])
    yields = context["yield_assessments"]
    if any(r["status"] != "not_applicable" or r["inference_performed"]
           or r["raw_model_output_percent"] is not None or r["reportable_yield_percent"] is not None
           for r in yields):
        raise ValueError("AI yield state differs from the report contract")
    return {
        "classification": (
            f"해당 반응의 분류 필드에는 ‘{label}’가 기록되었다. 이 값만으로 템플릿 검색 여부, "
            "학습 사례 존재 여부, 반응 기전 및 예측 신뢰도를 판단할 수 없다."),
        "az2_thiol": f"{precursor['name_ko']} ({precursor['canonical_smiles']})",
        "yield_status": "Yield-BERT와 DRFP 회귀는 적용 범위를 벗어나 수율 추론을 수행하지 않았다. 두 모델의 수율은 미제시다.",
        "mopac_values": (f"생성 엔탈피 {mopac['heat_of_formation_kj_mol']:.5f} kJ/mol, "
                         f"쌍극자 모멘트 {mopac['dipole_debye']:.5f} D, "
                         f"HOMO {mopac['homo_eV']:.3f} eV, LUMO {mopac['lumo_eV']:.3f} eV이다. "
                         f"두 궤도 에너지 차이는 {gap:.3f} eV이다(파생값).").replace("-", "−"),
        "epi_values": (f"모델 예측 녹는점은 {epi['melting_point']['value']:.2f} °C, "
                       f"끓는점은 {epi['boiling_point']['value']:.2f} °C이다. "
                       f"25 °C에서 증기압은 {epi['vapor_pressure']['value']:.4g} mmHg, "
                       f"과냉각 액체 증기압은 {epi['subcooled_vapor_pressure']['value']:.4g} mmHg이다. "
                       f"log Kow는 {epi['log_kow']['value']:.4f}이다. 물 용해도 예측은 "
                       f"WSKOWWIN {epi['water_solubility_wskowwin']['value']:.4f} mg/L와 "
                       f"WATERNT {epi['water_solubility_waternt']['value']:.4f} mg/L로 구분한다."),
        "ds_values": (f"외부 좌표 계산에서 방향족 고리 평면각은 "
                      f"{external['aromatic_ring_plane_angle_degrees']:.4f}°, "
                      f"분자 부피는 {external['molecular_volume']['value']:.1f} Å³, "
                      f"SASA는 {external['sasa']['value']:.3f} Å²이다."),
        "ds_contact": (f"S6···N13은 Discovery Studio 표시값 {direct:.3f} Å, SDF 좌표 기준 {distance:.6f} Å이다. "
                       f"Bondi 반지름 합 {bondi:.2f} Å보다 {abs(b['distance_minus_sum']):.6f} Å 짧고 "
                       f"거리/반지름 합은 {b['distance_over_sum']:.4f}이다(파생값)."),
    }


def compile_body(body, context, figures):
    """Validate author markers before expanding any facts or figure numbers."""
    normalized = body.replace("\r\n", "\n")
    checks = (
        (r"az-2.{0,60}2-메틸아닐린|2-메틸아닐린.{0,60}az-2", "az-2: 검증 명칭은 2,4-디메틸아닐린", "report_facts.precursor_names"),
        (r"N\s*3\s*[→➡-]\s*3", "부분 원자 수지 N은 3→2", "report_facts.atom_balance.element_table"),
        (r"(?:학습 사례|학습 데이터).{0,25}(?:없|부재).{0,45}Unrecognized|Unrecognized.{0,45}(?:학습 사례|학습 데이터).{0,25}(?:없|부재)", "분류 필드만으로 학습 사례 부재를 판단할 수 없음", "interpretation.bond_changes; chemistry_rules.md"),
        (r"MOPAC.{0,45}(?:pKa\s*7[.,]02|티오페놀.{0,15}pKa\s*6[.,]6|탄산수소.{0,15}pKa\s*10[.,]33)", "외부 pKa 자료를 MOPAC 계산값으로 귀속하지 말 것", "pka_reference_data; bonus_analyses.mopac.reaction_feasibility"),
        (r"Discovery Studio.{0,55}(?:SASA|노출 비율|방향별 접근).{0,20}(?:계산|산출)", "접근성 정량 지표의 계산 주체는 RDKit", "report_facts.accessibility_reactants.calculation_origin"),
    )
    for pattern, message, evidence in checks:
        match = re.search(pattern, normalized, re.I)
        if match:
            line = normalized.count("\n", 0, match.start()) + 1
            raise ValueError(f"학술 근거 검수 {line}행: {message}; 근거 {evidence}")
    for pattern in FORBIDDEN.finditer(normalized):
        raise ValueError(f"review prohibited wording or literal figure reference: {pattern.group()}")
    if re.search(r"(?m)^(?:목차|.*(?:학교|학번|제출자|성명).*)$", normalized):
        raise ValueError("TOC and submitter metadata are prohibited")
    if re.search(r"(?m)^#{2,4} +[0-9]+[.]", normalized):
        raise ValueError("heading numbers belong to the converter")
    titles = re.findall(r"^## ([^\n]+)$", normalized, re.M)
    if tuple(titles) != SECTIONS or len(re.findall(r"^# \S", normalized, re.M)) != 1:
        raise ValueError("one title and the nine required section headings in contract order are required")
    headings = list(re.finditer(r"^## ([^\n]+)$", normalized, re.M))
    if not re.search(r"(?m)^\{\{classification\}\}$", normalized):
        raise ValueError("classification marker requires a standalone paragraph")
    scalars = facts(context)
    step3 = "model_comparison" in context["report_facts"]
    blocks = {"condition_table", "literature_sources"}
    if step3:
        az2 = next(r for r in context["model_outputs"]["aizynthfinder"]["routes"] if r["route_id"] == "az-2")
        names = context["report_facts"]["precursor_names"]
        for item in az2["starting_materials"]:
            expected_name = names[item["smiles"]]["name_ko"]
            if expected_name and expected_name not in normalized:
                line = normalized.count("\n", 0, headings[1].start()) + 1
                raise ValueError(f"az-2 출발물질 명칭 누락 ({line}행 AI 역합성 절): {expected_name}; 근거 report_facts.precursor_names")
        if not re.search(r"az-2.{0,100}" + re.escape(f"{az2['route_score']:.4f}"), normalized):
            line = normalized.count("\n", 0, headings[1].start()) + 1
            raise ValueError(f"az-2 점수 누락 또는 불일치 ({line}행 AI 역합성 절); 근거 model_outputs.aizynthfinder.routes")
        if not re.search(r"CHARGE\s*=\s*0", normalized, re.I) or not re.search(r"CHARGE\s*=\s*-1", normalized, re.I):
            line = normalized.count("\n", 0, headings[4].start()) + 1
            raise ValueError(f"MOPAC 설정 누락 ({line}행 MOPAC 절): 중성 티올 CHARGE=0, 티올레이트 CHARGE=-1을 원본 입력과 대조; 근거 bonus_analyses.mopac.reaction_feasibility")
        blocks |= {"model_comparison_table", "candidate_evidence_table", "literature_comparison_table",
                   "reference_registry_table", "atom_balance_table", "mopac_reactants_table",
                   "pka_sources_table", "epi_phase_table", "accessibility_table"}
    mandatory_sections = {
        "classification": 1, "az2_thiol": 1, "condition_table": 2,
        "yield_status": 3, "mopac_values": 4, "epi_values": 5,
        "ds_contact": 6, "ds_values": 6, "literature_sources": 8,
    }
    if step3:
        mandatory_sections.update({"model_comparison_table": 1, "candidate_evidence_table": 2,
                                   "literature_comparison_table": 3, "reference_registry_table": 8,
                                   "atom_balance_table": 1, "mopac_reactants_table": 4,
                                   "pka_sources_table": 4, "epi_phase_table": 5, "accessibility_table": 6})
    for key, section in mandatory_sections.items():
        marker = "{{" + key + "}}"
        end = headings[section + 1].start() if section + 1 < len(headings) else len(normalized)
        if normalized.count(marker) != 1 or marker not in normalized[headings[section].end():end]:
            raise ValueError(f"required once in section {section + 1}: {marker}")
    placements = re.findall(r"^\{\{figure:([a-z0-9_]+)\}\}$", normalized, re.M)
    if len(placements) != len(figures) or set(placements) != figures.keys():
        raise ValueError("each verified figure ID requires exactly one standalone placement")
    placement_matches = {
        match.group(1): match
        for match in re.finditer(r"(?m)^\{\{figure:([a-z0-9_]+)\}\}$", normalized)
    }
    for left, right in REQUIRED_PARALLEL_PAIRS:
        left_match, right_match = placement_matches[left], placement_matches[right]
        if left_match.start() > right_match.start():
            line = normalized.count("\n", 0, left_match.start()) + 1
            raise ValueError(
                f"parallel placement contract violation: {left}, {right}; "
                f"error line {line}; required fix: place {left} before {right}"
            )
        if normalized[left_match.end():right_match.start()].strip():
            line = normalized.count("\n", 0, right_match.start()) + 1
            raise ValueError(
                f"parallel placement contract violation: {left}, {right}; "
                f"error line {line}; required fix: move all prose, headings, tables, "
                f"and other blocks before both markers so the two markers are consecutive"
            )
    if step3:
        for match in re.finditer(r"(?m)^\{\{figure:[a-z0-9_]+\}\}$", normalized):
            if ((match.start() and normalized[match.start() - 2:match.start()] != "\n\n")
                    or (match.end() < len(normalized) and normalized[match.end():match.end() + 2] != "\n\n")):
                line = normalized.count("\n", 0, match.start()) + 1
                raise ValueError(f"그림 배치 {line}행: 배치 마커를 단독 문단으로 작성")
    numbers = {key: i for i, key in enumerate(placements, 1)}
    refs = {key for key in re.findall(r"\{\{ref:([a-z0-9_]+)\}\}", normalized)}
    if refs != figures.keys():
        raise ValueError("each figure requires a body reference")
    if step3:
        reference_order = []
        for match in re.finditer(r"(?ms)(?:\A|\n[ \t]*\n)(.*?)(?=\n[ \t]*\n|\Z)", normalized):
            paragraph = match.group(1).strip()
            ids = re.findall(r"\{\{ref:([a-z0-9_]+)\}\}", paragraph)
            if not ids:
                continue
            line = normalized.count("\n", 0, match.start(1)) + 1
            if (len(ids) != 1 or "\n" in paragraph
                    or not re.search(r"\(\{\{ref:[a-z0-9_]+\}\}\)\.?$", paragraph)):
                raise ValueError(f"그림 참조 {line}행: 한 그림의 완결된 설명 문장 끝에 ({{{{ref:ID}}}})를 배치")
            reference_order.append(ids[0])
        if reference_order != placements:
            raise ValueError("그림 참조 순서와 배치 ID가 다름: 그림별 설명·참조와 실제 그림 대응 확인")
        bond = normalized.find("{{figure:bond_changes}}")
        synthex = normalized.find("SynTHeX", headings[1].end())
        if bond < 0 or (synthex >= 0 and bond > synthex):
            raise ValueError("bond_changes는 az-1 설명 직후, SynTHeX 논의 이전에 배치")
    for token in TOKEN.finditer(normalized):
        value = token[1]
        if value in scalars or value.startswith("ref:") and value[4:] in numbers:
            continue
        if value in blocks or (value.startswith("figure:") and value[7:] in numbers):
            if normalized.rfind("\n", 0, token.start()) + 1 == token.start() and (
                token.end() == len(normalized) or normalized[token.end()] == "\n"
            ):
                continue
        raise ValueError(f"invalid or misplaced report marker: {token[0]}")
    if "{{" in TOKEN.sub("", normalized) or "}}" in TOKEN.sub("", normalized):
        raise ValueError("unrecognized marker syntax")
    compiled = TOKEN.sub(lambda m: scalars.get(m[1], (
        f"그림 {numbers[m[1][4:]]}" if m[1].startswith("ref:") else m[0])), normalized)
    return compiled, numbers
