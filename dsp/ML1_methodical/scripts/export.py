"""Losslessly compact the compiled PDF and create an eight-page preview."""
from pathlib import Path
import fitz

root=Path(__file__).resolve().parents[1]
output=root/'output';output.mkdir(exist_ok=True)
doc=fitz.open(root/'build/main.pdf')
doc.save(output/'ML1_methodical.pdf',garbage=4,deflate=True,
         deflate_images=True,deflate_fonts=True)
preview=fitz.open()
preview.insert_pdf(doc,from_page=0,to_page=min(7,len(doc)-1))
preview.set_metadata({'title':'ML-1: первые восемь страниц методички',
                      'subject':'Предпросмотр; полная книга находится в ML1_methodical.pdf'})
preview.save(output/'ML1_preview.pdf',garbage=4,deflate=True)
print(f'{len(doc)} pages; full PDF {((output/"ML1_methodical.pdf").stat().st_size/1048576):.1f} MiB; '
      f'preview {((output/"ML1_preview.pdf").stat().st_size/1048576):.1f} MiB')
