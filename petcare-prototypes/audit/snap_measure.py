# -*- coding: utf-8 -*-
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent.parent
JS = """() => {
  const root = document.querySelector('.layout');
  const cs = getComputedStyle(root);
  const r = root.getBoundingClientRect();
  const padL = parseFloat(cs.paddingLeft), padR = parseFloat(cs.paddingRight);
  const gap = parseFloat(cs.columnGap);
  const left = r.left + padL, right = r.right - padR;
  const col = (right - left - 11 * gap) / 12;
  const lines = [];
  for (let i = 0; i < 12; i++) {
    lines.push(left + i * (col + gap));
    lines.push(left + i * (col + gap) + col);
  }
  const snap = x => Math.min(...lines.map(L => Math.abs(x - L)));
  const rows = [];
  const add = (sel, el) => {
    const b = el.getBoundingClientRect();
    rows.push({sel, text: (el.textContent||'').trim().slice(0,18),
      x: +b.left.toFixed(2), right: +b.right.toFixed(2), w: +b.width.toFixed(2),
      dl: +snap(b.left).toFixed(2), dr: +snap(b.right).toFixed(2)});
  };
  document.querySelectorAll('.check-list .tick').forEach(e => add('tick', e));
  document.querySelectorAll('.check-list .check-text').forEach(e => add('checktext', e));
  document.querySelectorAll('.owner-card .chip').forEach(e => add('owner-chip', e));
  document.querySelectorAll('.service__bottom .chip').forEach(e => add('service-chip', e));
  return {left, right, col: +col.toFixed(2), gap, rows};
}"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for w in (1440, 1100, 620):
        for page in ("prototype1.html", "prototype2.html", "prototype3.html"):
            pg = b.new_page(viewport={"width": w, "height": 1000})
            pg.goto((BASE / page).as_uri() + "?grid=0", wait_until="networkidle")
            d = pg.evaluate(JS)
            print(f"\n=== {page} @{w}  grid {d['left']:.1f}..{d['right']:.1f} col={d['col']}")
            for e in d["rows"]:
                flag = "  ON-LINE" if e["dr"] < 0.75 else ""
                print(f"  {e['sel']:<12} \"{e['text']:<18}\" x={e['x']:>7}..{e['right']:>7} w={e['w']:>6} dL={e['dl']:>5} dR={e['dr']:>5}{flag}")
            pg.close()
    b.close()
