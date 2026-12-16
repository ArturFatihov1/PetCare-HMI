# -*- coding: utf-8 -*-
"""Диагностика горизонтального переполнения: какой элемент вылезает за вьюпорт."""
import sys
from playwright.sync_api import sync_playwright

BASE = r"C:\Users\laten\OneDrive\Desktop\Документы\4 курс 4 семестр\ПЧМИ\Лаба1\petcare-prototypes"

JS = """
() => {
  const cw = document.documentElement.clientWidth;
  const out = [];
  document.querySelectorAll('*').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width < 1) return;
    const st = getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden') return;
    // что-то, чей правый край уходит за вьюпорт
    const rightOver = +(r.right - cw).toFixed(2);
    const leftOver = +(-r.left).toFixed(2);
    if (rightOver > 0.5 || leftOver > 0.5) {
      out.push({
        tag: el.tagName.toLowerCase(),
        cls: (el.className && el.className.baseVal !== undefined) ? el.className.baseVal : String(el.className||''),
        id: el.id || '',
        left: +r.left.toFixed(2), right: +r.right.toFixed(2), w: +r.width.toFixed(2),
        rightOver, leftOver,
        pos: st.position, ml: st.marginLeft, mr: st.marginRight,
        text: (el.textContent||'').trim().slice(0, 30),
      });
    }
  });
  return {cw, sw: document.documentElement.scrollWidth, out};
}
"""

def main():
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            browser = p.chromium.launch(headless=True, channel="chrome")
        for w in (360, 390):
            pg = browser.new_page(viewport={"width": w, "height": 800})
            for i in (1, 2, 3):
                url = "file:///" + (BASE + f"\\prototype{i}.html").replace("\\", "/")
                pg.goto(url)
                pg.wait_for_timeout(250)
                res = pg.evaluate(JS)
                print(f"\n=== prototype{i}.html @{w}px  cw={res['cw']} sw={res['sw']} ===")
                for e in res["out"]:
                    print(f"  <{e['tag']} class='{e['cls']}' id='{e['id']}'> x=[{e['left']},{e['right']}] w={e['w']} "
                          f"rightOver={e['rightOver']} leftOver={e['leftOver']} pos={e['pos']} ml={e['ml']} mr={e['mr']} «{e['text']}»")
                if not res["out"]:
                    print("  (нет элементов за пределами вьюпорта)")
            pg.close()
        browser.close()

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
