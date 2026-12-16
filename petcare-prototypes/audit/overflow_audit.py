# -*- coding: utf-8 -*-
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent.parent
ROLES = ["owner", "executor", "support", "admin"]
bad = 0
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for w in (1440, 1100, 1024, 900, 768, 620, 390, 360):
        pg = b.new_page(viewport={"width": w, "height": 1000})
        urls = [(f"prototype{i}.html", (BASE / f"prototype{i}.html").as_uri()) for i in (1, 2, 3)]
        for role in ROLES:
            for v in (1, 2, 3):
                urls.append((f"{role} v{v}", (BASE / "roles" / f"{role}.html").as_uri() + f"?v={v}&shot=1"))
        for name, url in urls:
            pg.goto(url, wait_until="networkidle")
            d = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, bw: document.body.scrollWidth})")
            if d["sw"] > d["cw"] + 1:
                bad += 1
                print(f"OVERFLOW {w} {name}: scrollWidth={d['sw']} clientWidth={d['cw']} body={d['bw']}")
        pg.close()
    b.close()
print("overflow issues:", bad)
sys.exit(1 if bad else 0)
