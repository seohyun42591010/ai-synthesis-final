"""PDF layout measurements and regression preservation checks."""
import json
import re
import pymupdf
from docx import Document


def squash(text):
    return re.sub(r'\s+', '', text)


def inspect_pdf(pdf, numbers):
    captions, images, tables = {}, [], []
    all_text = ''
    with pymupdf.open(pdf) as doc:
        for n, page in enumerate(doc, 1):
            if abs(page.rect.width-595.276)>1 or abs(page.rect.height-841.89)>1:
                raise ValueError('PDF is not A4')
            text = page.get_text()
            all_text += text
            for info in page.get_image_info():
                images.append(dict(page=n,bbox=list(info['bbox']),area_pt2=pymupdf.Rect(info['bbox']).get_area()))
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines',[]):
                    value=''.join(s['text'] for s in line['spans'])
                    match=re.match(r'그림 (\d+)\. ',value)
                    if match:
                        key=int(match[1]);box=pymupdf.Rect(line['bbox'])
                        nearest=[im for im in images if im['page']==n and
                                 im['bbox'][3] <= box.y0+3 and
                                 min(im['bbox'][2],box.x1)>max(im['bbox'][0],box.x0)]
                        if not nearest or min(box.y0-im['bbox'][3] for im in nearest)>24:
                            raise ValueError(f'caption {key} separated from image')
                        captions[key]=n
            for table in page.find_tables().tables:
                extracted=table.extract()
                tables.append(dict(page=n,bbox=list(table.bbox),height_pt=table.bbox[3]-table.bbox[1],
                                   rows=extracted))
    if set(captions)!=set(numbers.values()):
        raise ValueError('caption coverage mismatch')
    refs={int(n) for n in re.findall(r'그림\s+(\d+)',all_text)}
    if refs-set(numbers.values()):
        raise ValueError('reference to absent figure')
    return dict(status='pass',caption_pages=captions,images=images,tables=tables,
                total_image_area_pt2=sum(i['area_pt2'] for i in images))


def verify_pdf_text(docx, pdf):
    text=''.join(re.sub(r'(?m)^\s*\d{1,2}\s*$', '', p.get_text()) for p in pymupdf.open(pdf))
    actual=squash(text)
    document=Document(docx)
    missing=[]
    paragraphs=document.element.xpath('.//w:p')
    checked=0
    for p in paragraphs:
        value=''.join(p.xpath('.//w:t/text()'))
        if value and squash(value) not in actual:
            missing.append(value)
        checked += bool(value)
    if missing:
        raise ValueError(f'PDF lost DOCX text: {missing[:3]}')
    return dict(status='pass',checked_docx_paragraphs=checked,missing_paragraphs=missing)
