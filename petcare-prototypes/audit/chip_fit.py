# -*- coding: utf-8 -*-
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent.parent
JS = """() => {
  const out = [];
  document.querySelectorAll('.owner-card .chip, .service__bottom .chip').forEach(el => {
    const r = el.getBoundingClientRect();
    const card = el.closest('.service, .owner-card');
    const cr = card.getBoundingClientRect();
    out.push({t: el.textContent.trim().slice(0,18), w: +r.width.toFixed(1),
      x: +r.left.toFixed(1), right: +r.right.toFixed(1),
      sw: el.scrollWidth, cw: el.clientWidth,
      inside: r.left >= cr.left - .5 && r.right <= cr.right + .5,
      bottomOver: card.querySelector('.service__bottom') ? card.querySelector('.service__bottom').scrollWidth > card.querySelector('.service__bottom').clientWidth + 1 : false});
  });
  return {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, out};
}"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for w in (1440, 1100, 1024, 900, 768, 620, 390, 360):
        for page in ("prototype1.html", "prototype2.html", "prototype3.html"):
            pg = b.new_page(viewport={"width": w, "height": 900})
            pg.goto((BASE / page).as_uri() + "?grid=0", wait_until="networkidle")
            d = pg.evaluate(JS)
            issues = [e for e in d["out"] if e["sw"] > e["cw"] + 1 or not e["inside"] or e["bottomOver"]]
            label = "OK" if not issues and d["sw"] <= d["cw"] + 1 else "ISSUES"
            print(f"{page} @{w}: {label} chips={len(d['out'])} doc={d['sw']}/{d['cw']}")
            for e in issues:
                print(f"   \"{e['t']}\" w={e['w']} sw={e['sw']} cw={e['cw']} inside={e['inside']} bottomOver={e['bottomOver']}")
            pg.close()
    b.close()
