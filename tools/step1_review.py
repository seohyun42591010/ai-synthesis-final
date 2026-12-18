from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
paths=list(Path('report/step1_regression/final').glob('page-*.png'))
canvas=Image.new('RGB',(1200, 430*((len(paths)+3)//4)), 'gray')
for i,p in enumerate(paths):
 im=Image.open(p);im.thumbnail((296,410));canvas.paste(im,((i%4)*300,(i//4)*430));ImageDraw.Draw(canvas).text(((i%4)*300,(i//4)*430+410),p.stem,fill='white')
canvas.save('report/step1_regression/contact.png')
import pymupdf,json
for file in ['report/20261217T114554Z_75a20a83be73/submission/report.pdf','report/step1_regression/final/report.pdf']:
 d=pymupdf.open(file); print(file,len(d));print([(i+1,len(p.get_text()),len(p.get_image_info())) for i,p in enumerate(d)])
