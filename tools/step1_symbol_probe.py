from pathlib import Path
from docx import Document
from lxml import html
from synthesis_pipeline.render_report import new_document,inline,convert
from synthesis_pipeline.layout_audit import verify_pdf_text
import json
p=Path('report/step1_regression/supplement/symbols');p.mkdir(exist_ok=True)
d=new_document('Malgun Gothic')
inline(d.add_paragraph(),html.fragment_fromstring('<p>한글·English 서식 시험: C<sub>18</sub>H<sub>22</sub>N<sub>2</sub>S, 10<sup>−8</sup>, α β γ Δ μ, ≤ ≥ ± × −, Å Å² Å³, 25 °C.</p>'))
d.save(p/'report.docx');convert((p/'report.docx').resolve(),(p/'report.pdf').resolve(),'word',0)
r=verify_pdf_text(p/'report.docx',p/'report.pdf');(p/'validation.json').write_text(json.dumps(r,indent=2),'utf-8')
import pymupdf
with pymupdf.open(p/'report.pdf') as pdf:pdf[0].get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(p/'page-01.png')
