# -*- coding: utf-8 -*-
"""Убирает осиротевшие media из docx (старые версии рисунков без ссылок).

При пересборке отчёта python-docx добавляет новые картинки, но оставляет
в пакете прежние части и их rel-записи. После сборки такие файлы занимают
место, хотя в document.xml на них уже никто не ссылается. Скрипт находит
все media, на которые не ссылается ни одна часть пакета, и удаляет их
вместе с записями в .rels.
"""
from __future__ import annotations

import posixpath
import re
import shutil
import sys
import zipfile
from pathlib import Path

DEFAULT_DOCX = Path(__file__).resolve().parents[2] / "Отчёт_ЛР1_Фатихов.docx"


def _source_part(rels_name: str) -> str:
    """word/_rels/document.xml.rels -> word/document.xml"""
    folder, name = rels_name.rsplit("/", 1)
    if folder == "_rels":  # корневые rels пакета не имеют своей XML-части
        return ""
    assert folder.endswith("/_rels"), rels_name
    return f"{folder.removesuffix('/_rels')}/{name.removesuffix('.rels')}"


def find_orphans(zf: zipfile.ZipFile) -> list[str]:
    media = [n for n in zf.namelist() if n.startswith("word/media/")]
    rels_files = [n for n in zf.namelist() if n.endswith(".rels")]

    used_media: set[str] = set()
    for rels_name in rels_files:
        source = _source_part(rels_name)
        if not source or source not in zf.namelist():
            continue
        rels = zf.read(rels_name).decode("utf-8")
        source_xml = zf.read(source).decode("utf-8")
        used_rids = set(re.findall(r'r:(?:embed|link|id)="(rId\d+)"', source_xml))
        base = posixpath.dirname(source)
        for m in re.finditer(r"<Relationship\b[^>]*>", rels):
            tag = m.group(0)
            rid = re.search(r'Id="([^"]+)"', tag)
            target = re.search(r'Target="([^"]+)"', tag)
            if not rid or not target or rid.group(1) not in used_rids:
                continue
            resolved = posixpath.normpath(posixpath.join(base, target.group(1)))
            if resolved.startswith("word/media/"):
                used_media.add(resolved)

    return [n for n in media if n not in used_media]


def clean(docx: Path = DEFAULT_DOCX) -> int:
    docx = Path(docx)
    tmp = docx.with_suffix(".tmp.docx")
    with zipfile.ZipFile(docx) as zin:
        orphans = find_orphans(zin)
        if not orphans:
            print("осиротевших media нет")
            return 0
        orphan_names = {Path(n).name for n in orphans}
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                name = item.filename
                if name in orphans:
                    continue
                data = zin.read(name)
                if name.endswith(".rels"):
                    text = data.decode("utf-8")
                    before = len(text)
                    text = re.sub(
                        r'<Relationship\b[^>]*Target="(?:\.\./)?media/[^"]+"[^>]*/>',
                        lambda m: "" if any(
                            Path(p).name in orphan_names
                            for p in re.findall(r'Target="([^"]+)"', m.group(0))
                        ) else m.group(0),
                        text,
                    )
                    if len(text) != before:
                        data = text.encode("utf-8")
                zout.writestr(item, data)
    shutil.move(str(tmp), str(docx))
    print(f"удалено осиротевших media: {len(orphans)}")
    for n in orphans:
        print(f"  - {n}")
    print("размер после чистки:", docx.stat().st_size)
    return len(orphans)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(0 if clean() >= 0 else 1)
