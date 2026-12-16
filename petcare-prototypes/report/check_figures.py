# -*- coding: utf-8 -*-
"""Сверка: встроенные в docx картинки совпадают с актуальными файлами figures."""
import hashlib
import sys
import zipfile
from pathlib import Path

from docx import Document

HERE = Path(__file__).resolve().parent
DOCX = HERE.parents[1] / "Отчёт_ЛР1_Фатихов.docx"


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def main() -> int:
    fig_hashes = {}
    for f in sorted((HERE / "figures").rglob("*.png")):
        fig_hashes[md5(f.read_bytes())] = f.relative_to(HERE / "figures").as_posix()

    doc = Document(str(DOCX))
    print(f"inline-рисунков в документе: {len(doc.inline_shapes)}")

    fresh, stale = [], []
    with zipfile.ZipFile(str(DOCX)) as z:
        media = [n for n in z.namelist() if n.startswith("word/media/")]
        print(f"файлов в word/media: {len(media)}")
        for name in media:
            h = md5(z.read(name))
            if h in fig_hashes:
                fresh.append(fig_hashes[h])
            else:
                stale.append(name)
    print(f"совпадают с актуальными figures: {len(fresh)}")
    for f in fresh:
        print("  ok:", f)
    if stale:
        print("НЕ совпадают (устаревшие?):", stale)
    return 0 if not stale else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
