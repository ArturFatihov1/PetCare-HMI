"""Insert figures into the built report and format captions."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = Path(__file__).resolve().parent
FIGURE_RE = re.compile(r"\[\[FIGURE:([^|]+)\|([^|]+)\|([^\]]+)\]\]")


def load_figures(md_path: Path) -> list[tuple[str, Path, float]]:
    text = md_path.read_text(encoding="utf-8")
    figures = []
    for raw_path, caption, width in FIGURE_RE.findall(text):
        image = (HERE / raw_path).resolve()
        if not image.is_file():
            raise FileNotFoundError(image)
        figures.append((caption.strip(), image, float(width)))
    return figures


def find_paragraph(doc, text: str):
    for paragraph in doc.paragraphs:
        if paragraph.text.strip() == text:
            return paragraph
    return None


def format_caption(paragraph) -> None:
    pf = paragraph.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.first_line_indent = Cm(1.25)
    pf.left_indent = Cm(0)
    pf.right_indent = Cm(0)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.keep_together = True

    text = paragraph.text
    for run in list(paragraph.runs):
        run._element.getparent().remove(run._element)
    match = re.match(r"(Рисунок\s+\d+\.)\s*(.*)", text)
    if match:
        prefix, rest = match.groups()
        prefix_run = paragraph.add_run(prefix + " ")
        prefix_run.bold = True
        prefix_run.font.size = Pt(14)
        prefix_run.font.name = "Times New Roman"
        text_run = paragraph.add_run(rest)
        text_run.font.size = Pt(14)
        text_run.font.name = "Times New Roman"
    else:
        run = paragraph.add_run(text)
        run.font.size = Pt(14)
        run.font.name = "Times New Roman"


def keep_headings_with_text(doc) -> None:
    for paragraph in doc.paragraphs:
        if paragraph.style is not None and paragraph.style.name in {"ReportH2", "ReportH3"}:
            paragraph.paragraph_format.keep_with_next = True
            paragraph.paragraph_format.keep_together = True
        if paragraph.style is not None and paragraph.style.name == "ReportCode":
            paragraph.paragraph_format.keep_together = True
            paragraph.paragraph_format.keep_with_next = True
        if paragraph.text.strip().startswith("Таблица "):
            paragraph.paragraph_format.keep_with_next = True
            paragraph.paragraph_format.keep_together = True

    for table in doc.tables:
        for index, row in enumerate(table.rows):
            tr_pr = row._tr.get_or_add_trPr()
            cant_split = OxmlElement("w:cantSplit")
            tr_pr.append(cant_split)
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.keep_together = True
                    if index < len(table.rows) - 1:
                        paragraph.paragraph_format.keep_with_next = True


def main() -> int:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "report_lr1.docx"
    doc = Document(str(target))
    figures = load_figures(HERE / "report.md")
    print(f"figures: {len(figures)}")
    keep_headings_with_text(doc)

    for caption, image, width in figures:
        paragraph = find_paragraph(doc, caption)
        if paragraph is None:
            print(f"NOT FOUND: {caption}")
            return 1
        picture_paragraph = paragraph.insert_paragraph_before()
        pf = picture_paragraph.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.first_line_indent = Cm(0)
        pf.left_indent = Cm(0)
        pf.right_indent = Cm(0)
        pf.line_spacing = 1.0
        pf.space_before = Pt(6)
        pf.space_after = Pt(4)
        pf.keep_with_next = True
        pf.keep_together = True
        run = picture_paragraph.add_run()
        run.add_picture(str(image), width=Cm(width))
        format_caption(paragraph)
        print(f"inserted: {image.name} -> {width} cm")

    doc.save(str(target))
    print(f"saved: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
