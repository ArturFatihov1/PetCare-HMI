# -*- coding: utf-8 -*-
"""Добирает недостающие снимки логирования ЛР2: панель с выбранным заданием
и фрагменты выгруженных лог-файлов JSONL / CSV / TXT."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

BASE = Path(__file__).resolve().parent.parent
PROTO = BASE / "prototype"
URL = PROTO.as_uri()
SHOTS = BASE / "screenshots"
LOGS = BASE / "logs"


async def widget_shot(page):
    await page.goto(URL + "/admin.html")
    await page.evaluate("""() => {
        localStorage.setItem('pc2_actor', JSON.stringify({id: 'u_demo', role: 'admin'}));
        localStorage.removeItem('pc2_log');
        localStorage.removeItem('pc2_task');
    }""")
    await page.reload()
    await page.locator("[data-log-toggle]").first.click()
    await page.locator("#log-task").select_option("S4")
    await page.locator("[data-log-start]").first.click()
    await page.locator('[data-open="#record-modal"]').first.click()
    await page.locator("#record-name").fill("Груминг кошек")
    await page.locator("#record-category").select_option("Груминг")
    await page.locator("#record-price").fill("900")
    await page.locator('#record-form button[type="submit"]').click()
    await page.locator('[data-view-link="verification"]').first.click()
    await page.locator("[data-verify-approve]").first.click()
    await page.locator("[data-log-toggle]").first.click()
    await page.wait_for_timeout(300)
    await page.screenshot(path=str(SHOTS / "20_lab2_widget_active.png"), full_page=False)


async def text_shot(browser, title, path, out, lines=26):
    text = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[:lines]
    body = "\n".join(text).replace("&", "&amp;").replace("<", "&lt;")
    html = ("<!doctype html><meta charset='utf-8'><style>"
            "body{background:#1e1e1e;color:#d4d4d4;font:14px Consolas,monospace;padding:18px}"
            "h3{color:#7fd1ff;font:600 15px Segoe UI,sans-serif;margin:0 0 12px}"
            "pre{white-space:pre-wrap;line-height:1.5;margin:0}"
            "</style><h3>" + title + "</h3><pre>" + body + "</pre>")
    tmp = BASE / "results" / ("_view_" + out.replace(".png", ".html"))
    tmp.write_text(html, encoding="utf-8")
    page = await browser.new_page(viewport={"width": 1200, "height": 900})
    await page.goto(tmp.as_uri())
    await page.screenshot(path=str(SHOTS / out), full_page=True)
    await page.close()


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        await widget_shot(page)
        await ctx.close()
        await text_shot(browser, "logs/u_103.jsonl — фрагмент (8 записей)",
                        LOGS / "u_103.jsonl", "21_lab2_log_jsonl.png", lines=8)
        await text_shot(browser, "logs/petcare_log_sample.csv — фрагмент (5 записей)",
                        LOGS / "petcare_log_sample.csv", "22_lab2_log_csv.png", lines=6)
        await text_shot(browser, "logs/petcare_log_sample.txt — фрагмент (6 записей)",
                        LOGS / "petcare_log_sample.txt", "23_lab2_log_txt.png", lines=12)
        await browser.close()
    print("готово")


asyncio.run(main())
