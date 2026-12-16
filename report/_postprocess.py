# -*- coding: utf-8 -*-
"""Постобработка docx: ширины колонок и запрет разрыва строк таблиц."""
import sys
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

WIDTHS = {
    0: [2.9, 4.0, 5.7, 3.9],
    1: [3.2, 3.2, 2.3, 2.5, 2.5, 2.8],
    2: [3.2, 1.8, 1.8, 1.8, 1.8, 6.1],
    3: [3.2, 2.5, 2.6, 2.6, 2.5, 3.1],
    4: [3.0, 2.2, 3.2, 2.8, 2.5, 2.8],
    5: [3.2, 4.9, 2.6, 2.4, 3.4],
    6: [2.2, 5.4, 2.6, 2.8, 3.5],
    7: [3.1, 4.5, 3.9, 5.0],
    8: [3.2, 4.8, 2.6, 2.4, 3.5],
    9: [3.6, 3.6, 2.8, 2.8, 3.7],
    10: [0.8, 5.2, 3.4, 3.2, 3.9],
}

KEEP_TOGETHER = set(range(9))


def set_fixed_layout(table):
    tblPr = table._tbl.tblPr
    for el in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(el)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)


def main():
    path = Path(sys.argv[1])
    doc = Document(path)
    for index, table in enumerate(doc.tables):
        widths = WIDTHS.get(index)
        if not widths:
            continue
        set_fixed_layout(table)
        for row in table.rows:
            trPr = row._tr.get_or_add_trPr()
            if not trPr.findall(qn("w:cantSplit")):
                trPr.append(OxmlElement("w:cantSplit"))
            for cell, width in zip(row.cells, widths):
                cell.width = Cm(width)
        for col, width in zip(table.columns, widths):
            col.width = Cm(width)
        if index in KEEP_TOGETHER:
            for row in table.rows[:-1]:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        paragraph.paragraph_format.keep_with_next = True
    for paragraph in doc.paragraphs:
        if paragraph.text.startswith("Таблица "):
            paragraph.paragraph_format.keep_with_next = True
    doc.save(path)
    print("postprocessed", path)


if __name__ == "__main__":
    main()
