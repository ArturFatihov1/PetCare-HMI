"""Готовит увеличенные скриншоты всех вариантов компоновки."""

from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "screenshots"
ROLES = ROOT / "roles" / "screenshots"
OUT = Path(__file__).resolve().parent / "figures" / "enlarged"
OUT.mkdir(parents=True, exist_ok=True)

LINE = (216, 211, 199)
SOURCES = {
    "auth_v1": AUTH / "p1_desktop_top.png",
    "auth_v2": AUTH / "p2_desktop_top.png",
    "auth_v3": AUTH / "p3_desktop_top.png",
}
for role in ("owner", "executor", "support", "admin"):
    for v in (1, 2, 3):
        SOURCES[f"{role}_v{v}"] = ROLES / f"{role}_v{v}.png"

for name, src in SOURCES.items():
    img = Image.open(src).convert("RGB")
    img = ImageOps.expand(img, border=2, fill=LINE)
    img.save(OUT / f"{name}.png", optimize=True)
    print(f"{name}.png {img.size}")
