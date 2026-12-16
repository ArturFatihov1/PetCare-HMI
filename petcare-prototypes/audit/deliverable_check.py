# -*- coding: utf-8 -*-
import sys
import zipfile
from pathlib import Path

import pymupdf
from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
root = Path(__file__).resolve().parents[2]
docx = root / "Отчёт_ЛР1_Фатихов.docx"
pdf = root / "Отчёт_ЛР1_Фатихов.pdf"

with zipfile.ZipFile(docx) as z:
    media = [n for n in z.namelist() if n.startswith("word/media/")]
print("docx:", round(docx.stat().st_size / 1024 / 1024, 2), "MB",
      "| media:", len(media), "| jpg:", sum(n.lower().endswith(".jpg") for n in media))
d = Document(str(docx))
print("paras", len(d.paragraphs), "tables", len(d.tables), "shapes", len(d.inline_shapes))
p = pymupdf.open(pdf)
text = " ".join(" ".join(pg.get_text().split()) for pg in p)
print("pdf:", round(pdf.stat().st_size / 1024), "KB | pages", p.page_count,
      "| images", sum(len(pg.get_images(full=True)) for pg in p))
print("checks:", "1560 px" in text, "1200 px" in text, "120 проверках" in text, "восьми ширинах" in text)
p.close()
