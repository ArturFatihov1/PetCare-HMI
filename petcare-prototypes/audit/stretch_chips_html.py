# -*- coding: utf-8 -*-
"""Растягивает чипы на всю ширину ячейки сетки. Правятся только HTML-файлы."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STYLE_CELL = ('style="width:clamp(48px, calc((100vw - 312px) / 12), 74px); '
              'min-width:max-content; padding:0; justify-content:center"')
STYLE_WIDE = ('style="width:clamp(100px, calc((100vw - 312px) / 6 + 24px), 172px); '
              'min-width:max-content; padding:0; justify-content:center"')

LABELS_CELL = ["2 заказа", "Свободен", "Хит", "Занятие", "Вызов", "Записаться"]
LABELS_WIDE = ["Свободен сегодня"]

def stretch(path: Path) -> int:
    text = path.read_text(encoding="utf-8-sig")
    changed = 0
    for label in LABELS_WIDE + LABELS_CELL:
        style = STYLE_WIDE if label in LABELS_WIDE else STYLE_CELL
        needle = f'<span class="chip'
        # точная замена только того чипа, у которого совпадает подпись
        for cls in ('chip chip--green', 'chip chip--amber', 'chip chip--violet',
                    'chip chip--blue', 'chip'):
            old = f'<span class="{cls}">{label}</span>'
            new = f'<span class="{cls}" {style}>{label}</span>'
            if old in text:
                changed += text.count(old)
                text = text.replace(old, new)
    path.write_text(text, encoding="utf-8-sig")
    return changed

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for name in ("prototype1.html", "prototype2.html", "prototype3.html"):
        p = ROOT / name
        print(name, "chips changed:", stretch(p))
