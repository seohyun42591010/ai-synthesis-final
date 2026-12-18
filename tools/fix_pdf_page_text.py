from pathlib import Path
p=Path('synthesis_pipeline/layout_audit.py');s=p.read_text('utf-8').replace("    text=''.join(p.get_text() for p in pymupdf.open(pdf))", "    text=''.join(re.sub(r'(?m)^\\s*\\d{1,2}\\s*$', '', p.get_text()) for p in pymupdf.open(pdf))")
p.write_text(s,'utf-8')
