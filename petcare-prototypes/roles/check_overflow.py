from pathlib import Path
from playwright.sync_api import sync_playwright

base = Path(__file__).parent
roles = ["owner", "executor", "support", "admin"]

with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in [(1440, 1000), (1024, 900), (768, 900), (390, 844), (360, 780)]:
        pg = b.new_page(viewport={"width": w, "height": h})
        for role in roles:
            for v in (1, 2, 3):
                pg.goto((base / f"{role}.html").as_uri() + f"?v={v}&shot=1", wait_until="networkidle")
                sw = pg.evaluate("document.documentElement.scrollWidth")
                cw = pg.evaluate("document.documentElement.clientWidth")
                flag = "OVERFLOW" if sw > cw else "ok"
                print(f"{w}x{h} {role} v{v}: scroll={sw} client={cw} {flag}")
        pg.close()
    b.close()
