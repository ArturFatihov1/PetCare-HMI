# -*- coding: utf-8 -*-
"""Строгая проверка геометрии прототипов PetCare.

Проверяется:
1. Левый и правый край каждого значимого блока лежит на линии колонки.
2. Блок не выходит за крайние линии сетки.
3. Верх и низ блочных карточек кратны 8 px (вертикальный ритм).
4. Нет горизонтального переполнения документа.

Запуск: python audit/grid_audit.py [ширина ...]
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent.parent
TOL = 0.75
RHYTHM = 8
RHYTHM_TOL = 0.75

JS = r"""(cfg) => {
  const root = document.querySelector(cfg.grid);
  if (!root) return {error: 'no grid: ' + cfg.grid};
  const cs = getComputedStyle(root);
  const r = root.getBoundingClientRect();
  const padL = parseFloat(cs.paddingLeft), padR = parseFloat(cs.paddingRight);
  const gap = parseFloat(cs.columnGap) || 0;
  const left = r.left + padL;
  const right = r.right - padR;
  const width = right - left;
  const col = (width - 11 * gap) / 12;
  const lines = [];
  for (let i = 0; i < 12; i++) {
    lines.push(left + i * (col + gap));
    lines.push(left + i * (col + gap) + col);
  }
  const uniq = [...new Set(lines.map(v => Math.round(v * 100) / 100))].sort((a, b) => a - b);
  const snap = x => {
    let best = null, bd = 1e9;
    for (const L of uniq) { const d = Math.abs(x - L); if (d < bd) { bd = d; best = L; } }
    return {line: best, d: bd};
  };

  const SKIP = '.icon,.tick,.avatar,.step-num,.demo-card__num,.brand__mark,.service__icon,.badge,.stars,.chip,.form-note,.grid-overlay,.grid-overlay *,.owner-card .chip,.hero-meta span,.field label,.check,.icon-btn,.user-chip';
  const STRUCT = /(^|\s)(card|hero|auth-card|auth-tabs|demo-card|owner-card|stats__item|service|trust|cta|help|guarantee|quote|p2-band|p3-steps|p3-stats|p3-small|p3-quarter|p3-feature|panel|view-head|toolbar|next-order|kpi|balance-card|info-card|feed-card|service-card|queue-panel|case-panel|decision-panel|refs-panel|rights-panel|verify-panel|log-panel|sidebar|service-grid|content-col|rail-col|refs-toolbar|catalog-meta|table|table-wrap|top-nav|header-actions)(\s|$)/;
  const out = [];
  const all = document.querySelectorAll('body *');
  for (const el of all) {
    if (el.matches(SKIP)) continue;
    if (el.closest('.grid-overlay')) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 20 || r.height < 12) continue;
    const st = getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden' || st.opacity === '0') continue;
    if (el.closest('[hidden]')) continue;
    const tag = el.tagName.toLowerCase();
    const cls = (el.getAttribute('class') || '');
    const inSmall = el.closest('.toolbar,.view-head,.header-actions,.service-card__foot,.feed-card__actions,.table,.next-order__actions,.panel,.reply-box,.active-order__foot,.decision-options,.top-nav,.balance-actions');
    const isBoxed = STRUCT.test(cls) || (el.matches('button,input,select,textarea') && !inSmall);
    if (!isBoxed) continue;
    const L = snap(r.left), R = snap(r.right);
    const topOffset = r.top + window.scrollY;
    const rhythmBlock = el.matches('.card,.cta,.service,.trust,.stats__item,.hero,.auth-card,.p2-band,.p3-steps,.p3-stats,.p3-small,.p3-quarter,.p3-feature,.panel,.view-head,.toolbar,.next-order,.kpi,.balance-card,.info-card,.feed-card,.service-card,.queue-card,.case-panel,.decision-panel,.refs-panel,.rights-panel,.verify-panel,.log-panel,.sidebar');
    out.push({
      tag, cls: cls.slice(0, 90),
      text: (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 34),
      left: +r.left.toFixed(2), right: +r.right.toFixed(2),
      top: +topOffset.toFixed(2), bottom: +(topOffset + r.height).toFixed(2),
      dl: +L.d.toFixed(2), dr: +R.d.toFixed(2),
      rhythmBlock,
      modTop: +(((topOffset % 8) + 8) % 8).toFixed(2),
      modBottom: +((((topOffset + r.height) % 8) + 8) % 8).toFixed(2),
    });
  }
  return {left, right, col: +col.toFixed(2), gap, lines: uniq.length, rows: out,
          doc: {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth}};
}"""


def audit_page(pg, url, grid, label):
    pg.goto(url, wait_until="networkidle")
    pg.wait_for_timeout(80)
    res = pg.evaluate(JS, {"grid": grid})
    if "error" in res:
        print(f"\n=== {label} ===\n  ОШИБКА: {res['error']}")
        return 1
    bad_h, bad_v = [], []
    for row in res["rows"]:
        if max(row["dl"], row["dr"]) > TOL:
            bad_h.append(row)
        if row["rhythmBlock"]:
            mv = min(row["modTop"], 8 - row["modTop"], row["modBottom"], 8 - row["modBottom"])
            if mv > RHYTHM_TOL:
                bad_v.append(row)
    doc = res["doc"]
    overflow = doc["sw"] > doc["cw"] + 1
    print(f"\n=== {label} ===")
    print(f"  сетка x: {res['left']:.1f}..{res['right']:.1f}; колонка {res['col']} px; проверено блоков: {len(res['rows'])}")
    if not bad_h and not bad_v and not overflow:
        print("  OK: все блоки по линиям колонок и в ритме 8 px")
        return 0
    for row in bad_h:
        flags = []
        if row["dl"] > TOL: flags.append(f"лево {row['dl']:.2f}")
        if row["dr"] > TOL: flags.append(f"право {row['dr']:.2f}")
        print(f"  H  <{row['tag']} class=\"{row['cls']}\"> \"{row['text']}\" x=[{row['left']:.1f},{row['right']:.1f}] -> {', '.join(flags)}")
    for row in bad_v:
        print(f"  V  <{row['tag']} class=\"{row['cls']}\"> \"{row['text']}\" y=[{row['top']:.1f},{row['bottom']:.1f}] mod8=({row['modTop']:.1f},{row['modBottom']:.1f})")
    if overflow:
        print(f"  !!! ПЕРЕПОЛНЕНИЕ: scrollWidth={doc['sw']} > clientWidth={doc['cw']}")
    return len(bad_h) + len(bad_v) + (1 if overflow else 0)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    filters = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--pages=")]
    widths = [int(w) for w in args] or [1440, 1100, 1024, 900, 768, 620, 390, 360]
    pages = [
        ("prototype1.html", ".layout", "p1"),
        ("prototype2.html", ".layout", "p2"),
        ("prototype3.html", ".layout", "p3"),
        ("roles/owner.html?v=1&shot=1", ".app-body", "owner v1"),
        ("roles/owner.html?v=2&shot=1", ".app-body", "owner v2"),
        ("roles/owner.html?v=3&shot=1", ".app-body", "owner v3"),
        ("roles/executor.html?v=1&shot=1", ".app-body", "executor v1"),
        ("roles/executor.html?v=2&shot=1", ".app-body", "executor v2"),
        ("roles/executor.html?v=3&shot=1", ".app-body", "executor v3"),
        ("roles/support.html?v=1&shot=1", ".app-body", "support v1"),
        ("roles/support.html?v=2&shot=1", ".app-body", "support v2"),
        ("roles/support.html?v=3&shot=1", ".app-body", "support v3"),
        ("roles/admin.html?v=1&shot=1", ".app-body", "admin v1"),
        ("roles/admin.html?v=2&shot=1", ".app-body", "admin v2"),
        ("roles/admin.html?v=3&shot=1", ".app-body", "admin v3"),
    ]
    if filters:
        wanted = [x.strip() for x in filters[0].split(",")]
        pages = [p for p in pages if any(p[2].startswith(w) for w in wanted)]
    total = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for w in widths:
            pg = browser.new_page(viewport={"width": w, "height": 1000})
            for rel, grid, label in pages:
                url = (BASE / rel).as_uri()
                if "?" in rel:
                    # as_uri already keeps no query; append
                    url = (BASE / rel.split("?")[0]).as_uri() + "?" + rel.split("?")[1]
                total += audit_page(pg, url, grid, f"{label} @{w}")
            pg.close()
        browser.close()
    print(f"\nИТОГО замечаний: {total}")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
