import pymupdf
from pathlib import Path

pdf = Path(r"C:\Users\Artur\Desktop\Лаба1\Отчёт_ЛР1_Фатихов.pdf")
out = Path(r"C:\Users\Artur\Desktop\Лаба1\petcare-prototypes\report\preview")
out.mkdir(exist_ok=True)
doc = pymupdf.open(pdf)
print("pages", len(doc))
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=110)
    path = out / f"page_{i+1:02d}.png"
    pix.save(path)
    print(path.name, pix.width, pix.height)
