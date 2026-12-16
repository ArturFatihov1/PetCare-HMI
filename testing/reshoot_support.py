# -*- coding: utf-8 -*-
"""Пересъёмка 09_support_closed.png: строка T-339 с бейджем «Закрыт» полностью в кадре."""
import asyncio
import sys
from pathlib import Path

from playwright.async_api import async_playwright

BASE = Path(__file__).resolve().parent.parent
PROTO = BASE / "prototype"
SHOTS = BASE / "screenshots"


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2, locale="ru-RU")
        page = await ctx.new_page()
        await page.goto((PROTO / "support.html").as_uri())

        # выполняем сценарий 3 до фиксации решения
        await page.locator('tr[data-case-id="T-339"]').first.click()
        await page.locator('input[name="decision"][value="full"]').first.click()
        await page.locator("#case-reply").fill("Возврат оформим в течение суток.")
        await page.locator("#case-reply-btn").click()
        await page.locator("#case-apply").click()

        # диагностика: нет ли открытых dropdown-панелей
        panels = await page.evaluate(
            "() => Array.from(document.querySelectorAll('.dropdown__panel'))"
            ".filter(p => !p.hidden).map(p => (p.textContent || '').trim().slice(0, 40))"
        )
        print("open dropdown panels:", panels)

        # закрываем служебные панели и сбрасываем скроллы
        await page.keyboard.press("Escape")
        await page.evaluate(
            "() => {"
            " document.querySelectorAll('.dropdown__panel').forEach(p => { p.hidden = true; });"
            " document.querySelectorAll('.table-wrap').forEach(t => { t.scrollTop = 0; t.scrollLeft = 0; });"
            " window.scrollTo(0, 0);"
            "}"
        )
        await page.wait_for_timeout(600)

        # проверяем состояние строки T-339
        row = page.locator('tr[data-case-id="T-339"]')
        box = await row.bounding_box()
        print("T-339 bbox:", box)
        cls = await row.get_attribute("class")
        print("T-339 class:", cls)

        await page.screenshot(path=str(SHOTS / "09_support_closed.png"))
        print("saved 09_support_closed.png")
        await browser.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
