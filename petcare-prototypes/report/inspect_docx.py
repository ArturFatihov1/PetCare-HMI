from pathlib import Path

from docx import Document

p = Path(__file__).resolve().parents[2] / "Отчёт_ЛР1_Фатихов.docx"
d = Document(p)
par = d.paragraphs[15]
print(repr(par.text), par.style.name, par.alignment)
for i, r in enumerate(par.runs):
    print(i, repr(r.text), r.bold, r.font.size, r.font.name)
print(par._p.xml[:2000])
