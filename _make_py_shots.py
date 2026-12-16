# -*- coding: utf-8 -*-
"""Практика 9: скриншоты консольных прогонов Python-логгера (headless).

Прогоны `_petcare_check.py --mode ...` уже записаны в _run_*.txt.
Скрипт рендерит их в окна консоли и снимает headless-Chrome'ом:

  04-python-default.png  - режим default: только WARNING и ERROR;
  05-python-debug.png    - режим debug: все уровни в консоли;
  06-python-file.png     - режим file: консоль пустая, вывод в файл;
  07-python-log.png      - содержимое petcare.log (файл открыт в браузере);
  08-python-both.png     - режим both: вывод и в файл, и в консоль.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
TMP = BASE / "_console_html"
TMP.mkdir(exist_ok=True)
OUT = BASE / "screenshots"
OUT.mkdir(exist_ok=True)

PAGE = """<!doctype html>
<html><head><meta charset="utf-8">
<style>
  body {{ background: #0c0c0c; color: #cccccc; margin: 0;
         font: 13px/1.5 "Consolas", "Courier New", monospace; }}
  .wrap {{ padding: 18px 22px; }}
  .title {{ color: #8a8a8a; margin: 0 0 10px 0; }}
  .cmdline {{ color: #e8e8e8; }}
  pre {{ font: inherit; color: inherit; margin: 0; white-space: pre-wrap; }}
</style></head>
<body><div class="wrap">
  <p class="title">Консоль Windows - python -X utf8 - файл: _petcare_check.py</p>
  <pre><span class="cmdline">PS C:\\...\\ПЧМИ\\9&gt; python -X utf8 _petcare_check.py --mode {mode}</span>

{body}</pre>
</div></body></html>
"""


def read_lines(name):
    path = BASE / name
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").rstrip("\n")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1000, "height": 760})

        jobs = [
            ("04-python-default.png", "default", read_lines("_run_default.txt")),
            ("05-python-debug.png", "debug", read_lines("_run_debug.txt")),
            ("06-python-file.png", "file", ""),
            ("08-python-both.png", "both", read_lines("_run_both.txt")),
        ]
        for name, mode, body in jobs:
            html = PAGE.format(mode=mode, body=body if body else "")
            html_path = TMP / (mode + ".html")
            html_path.write_text(html, encoding="utf-8")
            page.goto(html_path.as_uri())
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / name), full_page=True)
            print("saved:", name)

        # лог-файл: содержимое petcare.log
        log = (BASE / "petcare.log").read_text(encoding="utf-8")
        html = (
            '<!doctype html><html><head><meta charset="utf-8">'
            '<title>petcare.log</title>'
            '<style>body{font:14px/1.6 "Consolas","Courier New",monospace;'
            'background:#ffffff;margin:0;padding:18px 24px;color:#1b1b1b}</style>'
            '<style>.head{font-family:Segoe UI,Arial,sans-serif;color:#444;'
            'margin-bottom:12px}</style></head>'
            '<body><div class="head">petcare.log - лог-файл проверки (UTF-8)</div>'
            '<pre>' + log.rstrip() + '</pre></body></html>'
        )
        path = TMP / "petcare_log.html"
        path.write_text(html, encoding="utf-8")
        page2 = browser.new_page(viewport={"width": 1000, "height": 760})
        page2.goto(path.as_uri())
        page2.wait_for_timeout(300)
        page2.screenshot(path=str(OUT / "07-python-log.png"), full_page=True)
        print("saved: 07-python-log.png")
        path = TMP / "petcare_log.html"
        path.write_text(html, encoding="utf-8")
        page2 = browser.new_page(viewport={"width": 1000, "height": 760})
        page2.goto(path.as_uri())
        page2.wait_for_timeout(300)
        page2.screenshot(path=str(OUT / "07-python-log.png"), full_page=True)
        print("saved: 07-python-log.png")

        browser.close()


if __name__ == "__main__":
    main()
