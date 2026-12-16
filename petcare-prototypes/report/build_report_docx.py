"""Собирает новый отчёт в существующем файле, сохраняя титульный лист."""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from PIL import Image

SKILL = Path.home() / ".config" / "opencode" / "skills" / "report-writer" / "scripts"
sys.path.insert(0, str(SKILL))
import build_docx as bd  # noqa: E402

HERE = Path(__file__).resolve().parent
BASE_DOCX = HERE.parent.parent / "Отчёт_ЛР1_Фатихов.docx"
TARGET = Path(os.environ.get("REPORT_OUT", BASE_DOCX))
SOURCE = HERE / "report_lr1.md"
BACKUP = HERE / "Отчёт_ЛР1_Фатихов_старый.docx"
JPEG_MODE = os.environ.get("REPORT_JPEG") == "1"
JPEG_CACHE = Path(os.environ.get("LOCALAPPDATA", str(HERE))) / "Temp" / "opencode" / "report_jpeg"

FIGURE_RE = re.compile(r"\[\[FIGURE:([^|]+)\|([^|]+)\|([^\]]+)\]\]")
CAPTION_RE = re.compile(r"(Рисунок\s+\d+[а-в]?\.|Таблица\s+\d+\.)\s*(.*)")


def set_para(p, first_indent=1.25, spacing=1.5, before=0, after=0,
             align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    pf = p.paragraph_format
    pf.first_line_indent = Cm(first_indent) if first_indent is not None else None
    pf.left_indent = Cm(0)
    pf.right_indent = Cm(0)
    pf.line_spacing = spacing
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    p.alignment = align
    return p


def figure_for_word(image: Path) -> Path:
    """При REPORT_JPEG=1 отдаёт JPEG-копию рисунка: Word быстрее собирает PDF."""
    if not JPEG_MODE:
        return image
    JPEG_CACHE.mkdir(parents=True, exist_ok=True)
    out = JPEG_CACHE / (image.stem + ".jpg")
    if not out.is_file() or out.stat().st_mtime < image.stat().st_mtime:
        with Image.open(image) as im:
            im.convert("RGB").save(out, "JPEG", quality=94, optimize=True)
    return out


def add_figure(doc, image: Path, width_cm: float, caption: str, compact: bool = False):
    p = doc.add_paragraph(style="ReportBody")
    set_para(p, first_indent=0, spacing=1.0,
             before=2 if compact else 6, after=1 if compact else 2,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.keep_together = True
    p.add_run().add_picture(str(figure_for_word(image)), width=Cm(width_cm))
    add_caption(doc, caption, compact=compact)


def add_caption(doc, text: str, compact: bool = False):
    p = doc.add_paragraph(style="ReportTable")
    set_para(p, first_indent=0, spacing=1.0,
             before=1 if compact else 2, after=4 if compact else 8,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    p.paragraph_format.keep_together = True
    m = CAPTION_RE.match(text)
    if m:
        prefix, rest = m.groups()
        run = p.add_run(prefix + " ")
        run.bold = True
        bd.set_run_font(run, bd.BODY_FONT, bd.BODY_SIZE)
        run = p.add_run(rest)
        bd.set_run_font(run, bd.BODY_FONT, bd.BODY_SIZE)
    else:
        run = p.add_run(text)
        run.bold = True
        bd.set_run_font(run, bd.BODY_FONT, bd.BODY_SIZE)


def add_table_caption(doc, text: str):
    text = text.strip().strip("*").strip()
    p = doc.add_paragraph(style="ReportTable")
    set_para(p, first_indent=0, spacing=1.0, before=8, after=4,
             align=WD_ALIGN_PARAGRAPH.LEFT)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.keep_together = True
    run = p.add_run(text)
    run.bold = True
    bd.set_run_font(run, bd.BODY_FONT, bd.BODY_SIZE)


def add_data_table(doc, rows):
    bd.add_table(doc, rows)
    table = doc.tables[-1]
    widths = [6.3, 3.4, 3.4, 3.4]
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), str(int(sum(widths) * 567)))
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    for idx, width in enumerate(widths):
        table.columns[idx].width = Cm(width)
    for r_idx, row in enumerate(table.rows):
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
        for idx, cell in enumerate(row.cells):
            cell.width = Cm(widths[idx])
            for p in cell.paragraphs:
                p.paragraph_format.keep_together = True
                if r_idx == 0:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                elif idx == 0:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                if r_idx == len(table.rows) - 1:
                    for run in p.runs:
                        run.bold = True


def clear_body(doc, keep_paragraph):
    body = doc.element.body
    keep = keep_paragraph._p
    deleting = False
    for child in list(body):
        if child is keep:
            deleting = True
            continue
        if deleting and child.tag != qn("w:sectPr"):
            body.remove(child)


def update_title(doc):
    p = doc.paragraphs[15]
    for run in list(p.runs):
        run._element.getparent().remove(run._element)
    r1 = p.add_run("Тема:")
    bd.set_run_font(r1, bd.BODY_FONT, bd.BODY_SIZE)
    r2 = p.add_run("\nПрототипы компоновки экранных форм сервиса PetCare")
    bd.set_run_font(r2, bd.BODY_FONT, bd.BODY_SIZE)


def main() -> int:
    if not BACKUP.exists():
        shutil.copy2(BASE_DOCX, BACKUP)

    doc = Document(str(BASE_DOCX))
    update_title(doc)
    for par in doc.paragraphs[:42]:
        for run in par.runs:
            bd.set_run_font(run, bd.BODY_FONT, bd.BODY_SIZE)
    clear_body(doc, doc.paragraphs[42])

    blocks = bd.parse(SOURCE.read_text(encoding="utf-8-sig").splitlines())
    after_table = False

    for kind, payload in blocks:
        if kind == "heading":
            level, text = payload
            if level == 1:
                continue  # заголовок документа уже есть на титульном листе
            p = bd.add_heading(doc, level, text, "")
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.keep_together = True
            after_table = False
            continue

        if kind == "body":
            text = payload
            m = FIGURE_RE.fullmatch(text.strip())
            if m:
                raw_path, caption, width = m.groups()
                image = (HERE / raw_path.strip()).resolve()
                if not image.is_file():
                    raise FileNotFoundError(image)
                compact = "enlarged" in raw_path.replace("\\", "/")
                add_figure(doc, image, float(width.strip()), caption.strip(),
                           compact=compact)
                after_table = False
                continue
            if text.startswith("**Таблица "):
                add_table_caption(doc, text)
                after_table = False
                continue
            bd.add_body_paragraph(doc, text, bd.CODE_SIZE)
            if after_table:
                doc.paragraphs[-1].paragraph_format.space_before = Pt(6)
                after_table = False
            continue

        if kind == "list":
            marker, text = payload
            bd.add_list_item(doc, marker, text)
            if after_table:
                doc.paragraphs[-1].paragraph_format.space_before = Pt(6)
                after_table = False
            continue

        if kind == "code":
            bd.add_code_block(doc, payload, bd.CODE_SIZE)
            continue

        if kind == "table":
            add_data_table(doc, payload)
            after_table = True
            continue

        if kind == "pagebreak":
            p = doc.add_paragraph(style="ReportBody")
            p.add_run().add_break(WD_BREAK.PAGE)
            after_table = False
            continue

    doc.save(str(TARGET))
    print("saved", TARGET)
    print("paragraphs", len(doc.paragraphs), "tables", len(doc.tables),
          "shapes", len(doc.inline_shapes))

    # python-docx оставляет в пакете части заменённых рисунков — вычищаем их
    try:
        from drop_orphan_media import clean as clean_orphans
        clean_orphans(TARGET)
    except Exception as exc:  # чистка не должна ломать сборку отчёта
        print("warning: не удалось вычистить осиротевшие media:", exc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
