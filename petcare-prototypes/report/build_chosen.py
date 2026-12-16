from pathlib import Path
from PIL import Image

SHOTS = Path(r"C:\Users\Artur\Desktop\Лаба1\petcare-prototypes\roles\screenshots")
OUT = Path(r"C:\Users\Artur\Desktop\Лаба1\petcare-prototypes\report\figures")

for role in ("owner", "executor", "support", "admin"):
    img = Image.open(SHOTS / f"chosen_{role}.png").convert("RGB").crop((0, 0, 1440, 1000))
    img.save(OUT / f"{role}_chosen.png")
    print(role, img.size)
