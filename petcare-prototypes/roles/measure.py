from pathlib import Path
from playwright.sync_api import sync_playwright

base = Path(__file__).parent
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    for role in ("admin", "support"):
        pg.goto((base / f"{role}.html").as_uri() + "?v=" + ("2" if role == "admin" else "1") + "&shot=1", wait_until="networkidle")
        data = pg.evaluate("""() => {
            const tw = document.querySelector('.table-wrap');
            const t = document.querySelector('.table');
            const panel = document.querySelector('.refs-panel, .queue-panel');
            const r = e => e ? ({w:e.getBoundingClientRect().width, sw:e.scrollWidth, cw:e.clientWidth, min:getComputedStyle(e).minWidth, ov:getComputedStyle(e).overflowX}) : null;
            return {wrap:r(tw), table:r(t), panel:r(panel), doc:{sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}};
        }""")
        print(role, data)
    b.close()
