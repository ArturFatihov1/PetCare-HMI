# -*- coding: utf-8 -*-
"""Постобработка docx: ширины колонок и запрет разрыва строк таблиц."""
import sys
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

WIDTHS = {
    0: [2.8, 4.0, 7.3, 2.4],
    1: [7.0, 3.5, 6.0],
    2: [2.7, 1.8, 6.4, 3.2, 2.4],
    3: [3.0, 4.0, 2.2, 3.8, 3.5],
    4: [3.4, 2.8, 2.0, 2.0, 2.0, 2.0, 2.3],
    5: [2.8, 2.6, 1.8, 1.7, 2.5, 1.8, 3.3],
    6: [5.4, 6.9, 4.2],
}

KEEP_TOGETHER = {0, 3, 4, 5, 6}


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
