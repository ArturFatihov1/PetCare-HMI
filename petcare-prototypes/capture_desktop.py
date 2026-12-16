# -*- coding: utf-8 -*-
"""Чистые full-page скриншоты прототипов 1-3 для монтажей отчёта.

Снимает страницы без оверлея сетки (?grid=0) и без кнопки переключения
(?shot=1) на ширине 1440 px, затем готовит верхние кропы 1440x1100
(p{i}_desktop_top.png) для увеличенных рисунков.
"""
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "screenshots"

CROP_H = 1100  # высота верхнего кропа, как в прежних рисунках отчёта


def main() -> int:
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            browser = p.chromium.launch(headless=True, channel="chrome")
        page = browser.new_page(viewport={"width": 1440, "height": 1000},
                                device_scale_factor=1)
        for i in (1, 2, 3):
            url = (ROOT / f"prototype{i}.html").as_uri() + "?grid=0&shot=1"
            page.goto(url)
            page.wait_for_timeout(300)
            full = OUT / f"p{i}_desktop.png"
            page.screenshot(path=str(full), full_page=True)
            img = Image.open(full).convert("RGB")
            top = img.crop((0, 0, img.width, min(CROP_H, img.height)))
            top.save(OUT / f"p{i}_desktop_top.png", optimize=True)

            # контроль: на чистом скриншоте не должно быть красных плашек оверлея
            found = False
            for y in (10, 15, 20):
                for x in range(0, img.width, 3):
                    r, g, b = img.getpixel((x, y))
                    if 225 <= r <= 250 and 95 <= g <= 135 and 85 <= b <= 125:
                        found = True
                        break
                if found:
                    break
            print(f"p{i}_desktop.png {img.size}; кроп {top.size}; "
                  f"оверлей {'ВИДЕН (!)' if found else 'скрыт (ок)'}")
        browser.close()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
