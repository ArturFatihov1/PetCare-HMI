# -*- coding: utf-8 -*-
"""ЛР4: фоновые скриншоты прототипа PetCare без окон на рабочем столе.

Снимки делаются в headless-режиме Microsoft Edge. Результаты:
screenshots/01_login.png ... 06_admin.png, prototype_montage.png,
log_panel.png.
"""
import asyncio
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

BASE = Path(__file__).resolve().parent.parent
PROTO = BASE / "prototype"
SHOTS = BASE / "screenshots"
SHOTS.mkdir(exist_ok=True)
URL = PROTO.as_uri() + "/index.html"


async def set_actor(page, actor, role):
    await page.goto(URL)
    await page.evaluate(
        """([id, role]) => {
             try { sessionStorage.clear(); } catch (e) {}
             try {
               localStorage.setItem('pc2_actor', JSON.stringify({id: id, role: role}));
               localStorage.removeItem('pc2_task');
             } catch (e) {}
           }""",
        [actor, role],
    )


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        context = await browser.new_context(locale="ru-RU", timezone_id="Asia/Yekaterinburg",
                                            viewport={"width": 1440, "height": 900},
                                            device_scale_factor=1)
        page = await context.new_page()

        await page.goto(URL)
        await page.wait_for_timeout(500)
        await page.screenshot(path=str(SHOTS / "01_login.png"))

        await set_actor(page, "u_capture", "owner")
        await page.goto(PROTO.as_uri() + "/owner.html")
        await page.wait_for_timeout(500)
        await page.screenshot(path=str(SHOTS / "02_owner.png"))

        await page.locator('[data-order-service="Выгул собаки"]').first.click()
        await page.wait_for_selector("#order-modal:not([hidden])")
        await page.wait_for_timeout(350)
        await page.screenshot(path=str(SHOTS / "03_order_modal.png"))
        await page.locator("#order-modal [data-close]").first.click()

        await set_actor(page, "u_capture", "executor")
        await page.goto(PROTO.as_uri() + "/executor.html")
        await page.wait_for_timeout(500)
        await page.screenshot(path=str(SHOTS / "04_executor.png"))

        await set_actor(page, "u_capture", "support")
        await page.goto(PROTO.as_uri() + "/support.html")
        await page.wait_for_timeout(400)
        await page.locator('tr[data-case-id="T-339"]').first.click()
        await page.wait_for_timeout(300)
        await page.screenshot(path=str(SHOTS / "05_support.png"))

        await set_actor(page, "u_capture", "admin")
        await page.goto(PROTO.as_uri() + "/admin.html#verification")
        await page.wait_for_timeout(500)
        await page.screenshot(path=str(SHOTS / "06_admin.png"))

        # Панель журнала: открыть и снять отдельным элементом.
        await page.goto(PROTO.as_uri() + "/owner.html")
        await page.wait_for_timeout(400)
        await page.locator("[data-log-toggle]").first.click()
        await page.wait_for_timeout(300)
        await page.locator("#log-widget").screenshot(path=str(SHOTS / "log_panel.png"))

        await context.close()
        await browser.close()

    make_montage()


def make_montage():
    items = [
        ("01_login.png", "Вход по демо-аккаунту"),
        ("02_owner.png", "Каталог услуг владельца"),
        ("03_order_modal.png", "Форма оформления заказа"),
        ("04_executor.png", "Лента заказов исполнителя"),
        ("05_support.png", "Очередь обращений поддержки"),
        ("06_admin.png", "Верификация исполнителей"),
    ]
    thumb_w, thumb_h, caption_h, pad = 700, 438, 38, 14
    cols, rows = 2, 3
    width = cols * thumb_w + (cols + 1) * pad
    height = rows * (thumb_h + caption_h) + (rows + 1) * pad
    canvas = Image.new("RGB", (width, height), "#eef2f7")
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    for index, (name, caption) in enumerate(items):
        img = Image.open(SHOTS / name).convert("RGB")
        img.thumbnail((thumb_w, thumb_h), Image.LANCZOS)
        col, row = index % cols, index // cols
        x = pad + col * (thumb_w + pad)
        y = pad + row * (thumb_h + caption_h + pad)
        canvas.paste(img, (x + (thumb_w - img.width) // 2, y))
        draw.text((x + 8, y + thumb_h + 8), caption, fill="#1f2937", font=font)
    canvas.save(SHOTS / "prototype_montage.png")
    print("montage:", SHOTS / "prototype_montage.png")


if __name__ == "__main__":
    asyncio.run(main())
