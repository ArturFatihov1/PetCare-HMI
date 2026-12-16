from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ROLES = ROOT / "roles"
SHOTS = ROLES / "screenshots"
AUTH = ROOT / "screenshots"
OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(parents=True, exist_ok=True)

FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_REG = r"C:\Windows\Fonts\arial.ttf"

BG = (255, 255, 255)
INK = (34, 48, 58)
MUTED = (110, 120, 126)
LINE = (216, 211, 199)

VARIANTS = {
    1: ("Вариант 1", "Классическая двухколоночная"),
    2: ("Вариант 2", "Одноколоночная секционная"),
    3: ("Вариант 3", "Мозаичная"),
}

CHOSEN = {"owner": 2, "executor": 1, "support": 1, "admin": 2}
ROLE_NAMES = {
    "owner": "Владелец питомца",
    "executor": "Исполнитель",
    "support": "Техподдержка",
    "admin": "Администратор",
}


def font(path, size):
    return ImageFont.truetype(path, size)


def label_block(width, title, subtitle, title_size=42, sub_size=26):
    h = title_size + sub_size + 26
    img = Image.new("RGB", (width, h), BG)
    d = ImageDraw.Draw(img)
    f1 = font(FONT_BOLD, title_size)
    f2 = font(FONT_REG, sub_size)
    w1 = d.textlength(title, font=f1)
    w2 = d.textlength(subtitle, font=f2)
    d.text(((width - w1) / 2, 0), title, font=f1, fill=INK)
    d.text(((width - w2) / 2, title_size + 6), subtitle, font=f2, fill=MUTED)
    return img


def bordered(img):
    out = img.convert("RGB").copy()
    d = ImageDraw.Draw(out)
    d.rectangle([0, 0, out.width - 1, out.height - 1], outline=LINE, width=2)
    return out


def compose(cells, cols, gap, margin):
    # cells: list of (image, title, subtitle)
    cw = max(c[0].width for c in cells)
    ch = max(c[0].height for c in cells)
    label_h = 92
    rows = (len(cells) + cols - 1) // cols
    width = margin * 2 + cols * cw + (cols - 1) * gap
    height = margin * 2 + rows * (ch + label_h) + (rows - 1) * gap
    canvas = Image.new("RGB", (width, height), BG)
    for i, (img, title, subtitle) in enumerate(cells):
        r, c = divmod(i, cols)
        x = margin + c * (cw + gap) + (cw - img.width) // 2
        y = margin + r * (ch + label_h + gap)
        lab = label_block(cw, title, subtitle, 40, 25)
        canvas.paste(lab, (margin + c * (cw + gap), y))
        canvas.paste(bordered(img), (x, y + label_h))
    return canvas


# --- Auth: three full-page variants, equal height ---
auth_imgs = [Image.open(AUTH / f"p{i}_desktop.png").convert("RGB") for i in (1, 2, 3)]
target_h = 950
auth_scaled = []
for img in auth_imgs:
    w = round(img.width * target_h / img.height)
    auth_scaled.append(img.resize((w, target_h), Image.LANCZOS))
auth_cells = [
    (auth_scaled[i], VARIANTS[i + 1][0], VARIANTS[i + 1][1]) for i in range(3)
]
auth = compose(auth_cells, 3, 34, 30)
auth.save(OUT / "auth_compare.png")
print("auth_compare.png", auth.size)

# --- Role comparison strips ---
ROLES_ORDER = ["owner", "executor", "support", "admin"]
for role in ROLES_ORDER:
    cells = []
    for v in (1, 2, 3):
        img = Image.open(SHOTS / f"{role}_v{v}.png").convert("RGB")
        img = img.resize((700, round(img.height * 700 / img.width)), Image.LANCZOS)
        cells.append((img, VARIANTS[v][0], VARIANTS[v][1]))
    montage = compose(cells, 3, 24, 24)
    montage.save(OUT / f"{role}_compare.png")
    print(f"{role}_compare.png", montage.size)

# --- Chosen 2 x 2 (crop extra vertical space) ---
chosen_cells = []
for role in ROLES_ORDER:
    img = Image.open(SHOTS / f"chosen_{role}.png").convert("RGB").crop((0, 0, 1440, 1000))
    img = img.resize((700, round(img.height * 700 / img.width)), Image.LANCZOS)
    v = CHOSEN[role]
    chosen_cells.append((img, ROLE_NAMES[role], f"вариант {v} · {VARIANTS[v][1].lower()}"))
chosen = compose(chosen_cells, 2, 22, 24)
chosen.save(OUT / "chosen_desktop.png")
print("chosen_desktop.png", chosen.size)

# --- Mobile 4-up ---
mobile_cells = []
for role in ROLES_ORDER:
    img = Image.open(SHOTS / f"mobile_{role}.png").convert("RGB")
    h = 820
    img = img.resize((round(img.width * h / img.height), h), Image.LANCZOS)
    mobile_cells.append((img, ROLE_NAMES[role], f"вариант {CHOSEN[role]} · 390 px"))
mobile = compose(mobile_cells, 4, 22, 28)
mobile.save(OUT / "mobile_chosen.png")
print("mobile_chosen.png", mobile.size)
