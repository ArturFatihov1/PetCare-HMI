# -*- coding: utf-8 -*-
"""Геометрия мелких элементов prototype1 относительно карточек и колонок."""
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
  const out = [];
  const add = (sel, el) => {
    if (!el) return;
    const b = el.getBoundingClientRect();
    const card = el.closest('.service, .owner-card, .hero');
    const cb = card ? card.getBoundingClientRect() : null;
    const st = getComputedStyle(el);
    out.push({
      sel,
      text: (el.textContent || '').trim().slice(0, 22),
      x: +b.left.toFixed(2), right: +b.right.toFixed(2), w: +b.width.toFixed(2),
      y: +(b.top + scrollY).toFixed(2),
      dl: +snap(b.left).toFixed(2), dr: +snap(b.right).toFixed(2),
      card: card ? card.className.slice(0, 24) : '',
      insideCard: cb ? (b.left >= cb.left - .5 && b.right <= cb.right + .5) : null,
      cardPad: card ? getComputedStyle(card).padding : '',
      sw: el.scrollWidth, cw: el.clientWidth,
    });
  };
  document.querySelectorAll('.check-list .tick').forEach(e => add('tick', e));
  document.querySelectorAll('.owner-card .chip').forEach(e => add('owner-chip', e));
  document.querySelectorAll('.service .chip').forEach(e => add('service-chip', e));
  return {left, right, col: +col.toFixed(2), gap, lines: lines.map(v => +v.toFixed(2)), out};
}"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for w in (1440, 1100, 1024, 900, 768, 620, 390, 360):
        pg = b.new_page(viewport={"width": w, "height": 1000})
        pg.goto((BASE / "prototype1.html").as_uri() + "?grid=0", wait_until="networkidle")
        d = pg.evaluate(JS)
        print(f"\n=== {w} grid {d['left']:.1f}..{d['right']:.1f} col={d['col']} gap={d['gap']}")
        for e in d["out"]:
            flag = "" if e["insideCard"] in (True, None) else "  OUTSIDE CARD"
            if e["sw"] > e["cw"] + 1: flag += "  CLIP"
            print(f"  {e['sel']:<12} \"{e['text']:<22}\" x={e['x']:>7}..{e['right']:>7} w={e['w']:>6} dL={e['dl']:>5} dR={e['dr']:>5}{flag}")
        pg.close()
    b.close()
