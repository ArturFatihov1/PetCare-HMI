# -*- coding: utf-8 -*-
"""ЛР2: скриншоты прототипа и модуля анализа в headless-режиме (без видимых окон)."""
import asyncio
import sys
from pathlib import Path

from playwright.async_api import async_playwright

BASE = Path(__file__).resolve().parent.parent
PROTO = BASE / "prototype"
SHOTS = BASE / "screenshots"
LOGS = BASE / "logs"
SHOTS.mkdir(exist_ok=True)
URL = PROTO.as_uri()


async def shot(page, path, full=False):
    await page.wait_for_timeout(400)
    await page.screenshot(path=str(path), full_page=full)
    print("shot:", path.name)


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        context = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2, locale="ru-RU")
        page = await context.new_page()

        # 1. экран входа
        await page.goto(URL + "/index.html")
        await shot(page, SHOTS / "01_login.png")

        # 2. каталог владельца
        await page.goto(URL + "/owner.html")
        await shot(page, SHOTS / "02_owner_catalog.png")

        # 3. оформление заказа (модальное окно)
        await page.locator('[data-order-service="Выгул собаки"]').first.click()
        await shot(page, SHOTS / "03_order_modal.png")

        # 4. оплата заказа
        await page.locator("#to-payment").click()
        await shot(page, SHOTS / "04_payment_modal.png")

        # 5. заказы владельца после оплаты
        await page.locator("#pay-submit").click()
        await shot(page, SHOTS / "05_owner_orders.png")

        # 6. лента заказов исполнителя
        await page.goto(URL + "/executor.html")
        await shot(page, SHOTS / "06_executor_feed.png")

        # 7. детали заказа исполнителя
        await page.locator('[data-feed-detail][data-detail-id="№128"]').first.click()
        await shot(page, SHOTS / "07_executor_detail.png")

        # 8. очередь обращений поддержки
        await page.goto(URL + "/support.html")
        await shot(page, SHOTS / "08_support_queue.png")

        # 9. очередь после закрытия обращения T-339 (корректива ЛР2)
        await page.locator('tr[data-case-id="T-339"]').first.click()
        await page.locator('input[name="decision"][value="full"]').first.click()
        await page.locator("#case-reply").fill("Возврат оформим в течение суток.")
        await page.locator("#case-reply-btn").click()
        await page.locator("#case-apply").click()
        row339 = page.locator('tr[data-case-id="T-339"]')
        await row339.scroll_into_view_if_needed()
        await page.evaluate("document.querySelector('.view.is-active') && window.scrollTo(0, 0)")
        await page.wait_for_timeout(500)
        await shot(page, SHOTS / "09_support_closed.png")

        # 10. справочники администратора
        await page.goto(URL + "/admin.html")
        await shot(page, SHOTS / "10_admin_refs.png")

        # 11. верификация администратора
        await page.locator('a[data-view-link="verification"]').first.click()
        await shot(page, SHOTS / "11_admin_verification.png")

        # 12. панель журнала событий (модуль фиксации)
        await page.locator("[data-log-toggle]").first.click()
        await page.locator("#log-task").first.select_option("S1")
        await shot(page, SHOTS / "12_log_widget.png")

        # 13-14. модуль анализа: загрузка лог-файла и таблицы
        page2 = await context.new_page()
        await page2.goto(URL + "/analysis.html")
        await shot(page2, SHOTS / "13_analysis_empty.png")
        await page2.locator("#log-file").set_input_files(str(LOGS / "petcare_log_all.jsonl"))
        await page2.wait_for_timeout(800)
        await shot(page2, SHOTS / "14_analysis_summary.png", full=True)
        await page2.locator('[data-steps-tab="S3"]').first.click()
        await page2.wait_for_timeout(300)
        await shot(page2, SHOTS / "15_analysis_steps.png")

        await browser.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
