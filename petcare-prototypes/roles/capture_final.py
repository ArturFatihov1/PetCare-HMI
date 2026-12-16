from pathlib import Path
from playwright.sync_api import sync_playwright

base = Path(__file__).parent
out = base / "screenshots"
out.mkdir(exist_ok=True)

roles = ["owner", "executor", "support", "admin"]
chosen = {"owner": 2, "executor": 1, "support": 1, "admin": 2}

with sync_playwright() as p:
    b = p.chromium.launch()

    # Desktop variants 1440 x 1100
    pg = b.new_page(viewport={"width": 1440, "height": 1100})
    for role in roles:
        for v in (1, 2, 3):
            pg.goto((base / f"{role}.html").as_uri() + f"?v={v}&shot=1", wait_until="networkidle")
            pg.screenshot(path=str(out / f"{role}_v{v}.png"))
            print("saved", f"{role}_v{v}.png")

    # Chosen layouts with more vertical space
    pg.set_viewport_size({"width": 1440, "height": 1250})
    for role in roles:
        v = chosen[role]
        pg.goto((base / f"{role}.html").as_uri() + f"?v={v}&shot=1", wait_until="networkidle")
        pg.screenshot(path=str(out / f"chosen_{role}.png"))
        print("saved", f"chosen_{role}.png")
    pg.close()

    # Mobile chosen layouts
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    for role in roles:
        v = chosen[role]
        pg.goto((base / f"{role}.html").as_uri() + f"?v={v}&shot=1", wait_until="networkidle")
        pg.screenshot(path=str(out / f"mobile_{role}.png"))
        print("saved", f"mobile_{role}.png")
    pg.close()

    b.close()
print("done")
