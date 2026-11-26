#!/bin/sh
# Dựng báo cáo, cập nhật mục lục bằng Word, xuất PDF và ảnh xem trước từng trang
cd "$(dirname "$0")/../.." || exit 1
export PYTHONIOENCODING=utf-8
.venv/Scripts/python report/assets/figs_extra.py || exit 1
.venv/Scripts/python report/assets/build_report.py || exit 1
B=$(cygpath -w "$PWD")
powershell.exe -ExecutionPolicy Bypass -File "$B\report\assets\update_docx.ps1" -Docx "$B\report\BAO_CAO_BTL.docx" -Pdf "$B\report\assets\preview.pdf"
rm -rf report/assets/pages && mkdir report/assets/pages
.venv/Scripts/python -W ignore -c "
import pymupdf
from PIL import Image
d=pymupdf.open('report/assets/preview.pdf'); print('pages', d.page_count)
ims=[]
for i,p in enumerate(d):
    f=f'report/assets/pages/p{i+1:02d}.png'; p.get_pixmap(dpi=60).save(f); ims.append(Image.open(f))
w,h=ims[0].size
for k in range(0,len(ims),8):
    s=Image.new('RGB',(w*4,h*2),'white')
    for i,im in enumerate(ims[k:k+8]): s.paste(im,((i%4)*w,(i//4)*h))
    s.save(f'report/assets/pages/sheet{k//8+1}.png')
"
