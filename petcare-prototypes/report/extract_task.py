import pymupdf
from pathlib import Path

src = Path(r"C:\Users\Artur\Desktop\Лаба1\ЛАБОРАТОРНАЯ РАБОТА №1.pdf")
out = Path(r"C:\Users\Artur\Desktop\Лаба1\petcare-prototypes\report\task_text.txt")
doc = pymupdf.open(src)
out.write_text("\n".join(page.get_text() for page in doc), encoding="utf-8")
print(out, out.stat().st_size)
