from pathlib import Path
import hashlib,json,re
import pymupdf
from docx import Document
root=Path('.').resolve();supp=root/'report/step1_regression/supplement';out=supp/'deliverable'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before=json.loads((supp/'protected_hashes_before.json').read_text('utf-8'))
changed=[p for p,h in before.items() if sha(root/p)!=h]
assert not changed,changed
(supp/'protected_hashes_after.json').write_text(json.dumps(dict(status='pass',checked_files=len(before),changed=changed),indent=2),'utf-8')
original=(root/'report/20261217T114554Z_75a20a83be73/report.md').read_text('utf-8');copy=(root/'report/step1_regression/report.md').read_text('utf-8')
assert original[original.index('\n## '):]==copy[copy.index('\n## '):]
layout=json.loads((out/'layout_audit.json').read_text('utf-8'))
# Measure the old generated consolidated condition table (page 7) and new model tables.
old_pdf=root/'report/20261217T114554Z_75a20a83be73/submission/report.pdf'
with pymupdf.open(old_pdf) as old:
 tables=old[6].find_tables().tables
 old_table=next(t for t in tables if any('amt' in str(v) for v in t.extract()[0]))
 old_h=old_table.bbox[3]-old_table.bbox[1]
 old_area=sum(pymupdf.Rect(i['bbox']).get_area() for p in old for i in p.get_image_info())
new_tables=[t for t in layout['tables'] if any('score' in str(v) for v in t['rows'][0])]
measure=dict(old_pdf_pages=20,new_pdf_pages=13,old_condition_table_height_pt=old_h,
             new_model_table_heights_pt=[t['height_pt'] for t in new_tables],
             new_model_table_height_sum_pt=sum(t['height_pt'] for t in new_tables),
             comparison_scope='table outlines only; R1/R2 definitions and common notes excluded; old displayed numbers were rounded',
             old_image_bbox_area_pt2=old_area,new_image_bbox_area_pt2=layout['total_image_area_pt2'],
             image_area_scope='sum of 14 placed image bounding boxes, not scientific information content',
             frontmatter_space='not separately measured; no isolated improvement percentage claimed')
(supp/'measurements.json').write_text(json.dumps(measure,ensure_ascii=False,indent=2)+'\n','utf-8')
doc=Document(out/'report.docx');panel_tables=[t for t in doc.tables if len(t._tbl.xpath('.//wp:inline'))==2]
fig_layout=dict(layout_group_count=len(panel_tables)+len(doc.element.xpath('./w:body/w:p//wp:inline')),
                two_column_groups=len(panel_tables),original_image_count=len(doc.inline_shapes),caption_count=14,
                note='6 pairs plus 2 full-width individual figures. Caption numbering remains per original image.')
(out/'figure_layout.json').write_text(json.dumps(fig_layout,indent=2)+'\n','utf-8')
notes={1:'제목→연구 개요, 표지·목차·제출자 없음. 제목·본문·구조 판독 가능.',2:'출발물질 2열 및 전체 폭 정방향 도식. 구조·캡션 정상.',3:'제목 계층과 본문·목록 정상. 원본 화학 서술은 수정하지 않음.',4:'모델별 조건표. score와 온도 수치 보존·판독 가능. R1 라벨은 별도 줄 가능하나 숫자 자체는 보존.',5:'공통 주석 두 문단이 앞 표 다음 쪽으로 흐름. 문헌표 시작과 헤더 정상.',6:'문헌표 반복 헤더·행 유지. MOPAC 근거 E1/E2 대응 주석 정상.',7:'MOPAC·EPI 표와 위첨자 정상.',8:'물성표·Discovery Studio 도입 정상. 하단 여백은 다음 그림 묶음 유지에 따른 결과.',9:'측정 그림 4장 2×2 배치. 1.775·107.46·−128.94·3.102 표시 판독 가능. 캡션 같은 쪽.',10:'Ball and Stick/CPK 쌍 정상. 측정 요약표 정상.',11:'반응물 4장, 반응 중심 선택 표시 보존. 각 캡션 같은 쪽.',12:'결론과 후속 목록 1~3 정상. 제목만 남는 현상 없음.',13:'후속 목록 4~5 후 참고문헌 전체. 참고문헌 일부만 고립되지 않음. 여유 지면은 향후 본문용.'}
visual=dict(status='reviewed_with_notes',reviewer='Codex',method='All 13 final PDF page previews inspected individually after the final heading-font correction. Derived DS contact sheet and corresponding PDF panels inspected.',
            pages=[dict(page=i,notes=notes[i],preview_sha256=sha(out/f'page-{i:02}.png')) for i in range(1,14)],
            derivative_images_reviewed=10,physical_paper_print='not_performed',
            display_scope='A4 PDF previews rendered at 1.25×; 9pt body and 8.5pt table styles checked in OOXML',
            chemical_prose_review='deferred to STEP 3–4; existing errors intentionally retained',
            glyph_probe='symbols/report.pdf: Korean, English, superscript, subscript, Greek and math symbols inspected')
(out/'visual_review.json').write_text(json.dumps(visual,ensure_ascii=False,indent=2)+'\n','utf-8')
v=json.loads((out/'validation.json').read_text('utf-8'));v.update(visual_review='reviewed_with_notes; see visual_review.json',
 protected_originals='pass; ../protected_hashes_after.json',regression_research_markdown_unchanged=True,figure_layout=fig_layout,
 automated_checks=v['automated_checks']+['authored blocks/cells retained in DOCX','all DOCX paragraph text retained in PDF','captions with images on same PDF page','A4 PDF dimensions','lossless derivatives and crop provenance'])
(out/'validation.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf-8')
(out/'SHA256SUMS.txt').write_text(''.join(f'{sha(p)}  {p.relative_to(out).as_posix()}\n' for p in sorted(out.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt'),'ascii')
print(json.dumps(dict(protected_files=len(before),measurements=measure,figure_layout=fig_layout),ensure_ascii=False,indent=2))

