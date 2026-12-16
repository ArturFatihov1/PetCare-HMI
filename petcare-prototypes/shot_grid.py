# -*- coding: utf-8 -*-
"""Headless-скриншоты прототипов с включённой макетной сеткой."""
import sys
from playwright.sync_api import sync_playwright

BASE = r"C:\Users\laten\OneDrive\Desktop\Документы\4 курс 4 семестр\ПЧМИ\Лаба1\petcare-prototypes"
OUT = BASE + r"\screenshots"

JOBS = [
    ("prototype1.html", "grid_p1.png"),
    ("prototype2.html", "grid_p2.png"),
    ("prototype3.html", "grid_p3.png"),
]

def main():
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            browser = p.chromium.launch(headless=True, channel="chrome")
        pg = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        for src, out in JOBS:
            pg.goto("file:///" + (BASE + "\\" + src).replace("\\", "/") + "?grid=1&shot=1")
            pg.wait_for_timeout(300)
            pg.screenshot(path=OUT + "\\" + out, full_page=True)
            print("saved", out)
        browser.close()

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
