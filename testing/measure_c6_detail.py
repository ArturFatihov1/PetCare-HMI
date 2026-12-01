# -*- coding: utf-8 -*-
"""Контрольный замер C6 по неоптимальному пути «Детали» (3 клика).

Нужен, чтобы показать цену дубля кнопки «Принять»: в карточке ленты есть
прямая кнопка (2 клика, 4,80 с по цепочке), а окно деталей добавляет третий
клик. Замер идёт с теми же задержками KLM, что и основной прогон.
"""
import asyncio
import json
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_goms_lab9 import (  # noqa: E402
    BASE, OUT, SHOTS, URL, Ops, attach_logging, ready,
)

sys.stdout.reconfigure(encoding="utf-8")


async def main():
    logs = []
    errors = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900},
                                        locale="ru-RU", timezone_id="Asia/Yekaterinburg")
        page = await ctx.new_page()
        ref = [time.perf_counter()]
        attach_logging(page, logs, ref)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        u = Ops(page, 1.0)
        start = time.perf_counter()
        ref[0] = start
        await ready(page, URL + "/executor.html")
        await u.click('[data-feed-detail][data-detail-id="№128"]', mental="открытие деталей")
        await page.locator("#feed-detail-modal").wait_for(state="visible")
        await u.click("#detail-accept", mental="принятие заказа")
        await page.locator("#feed-detail-modal").wait_for(state="hidden")
        await u.click("#complete-order", mental="отметка выполнения")
        deadline = time.perf_counter() + 15
        while time.perf_counter() < deadline:
            if any("отмечен исполнителем как выполненный" in x["message"] for x in logs):
                break
            await asyncio.sleep(0.01)
        elapsed = time.perf_counter() - start
        await page.screenshot(path=str(SHOTS / "24_lab9_C6_details.png"), full_page=False)
        await ctx.close()
        await browser.close()

    data = {
        "code": "C6-detail",
        "title": "Принять заказ через окно деталей",
        "chain": "M P B M P B M P B",
        "goms": 7.20,
        "actual": round(elapsed, 2),
        "ops_total": u.total_ops(),
        "ops": u.ops,
        "log_total": round(logs[-1]["t"], 3) if logs else None,
        "logs": logs,
        "errors": errors,
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "c6_detail.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"C6-detail: GOMS={data['goms']:.2f} факт={data['actual']:.2f} "
          f"ops={data['ops_total']:.2f} log={data['log_total']:.2f}")
    for item in logs:
        print(f"  {item['t']:7.3f} {item['level']:5} {item['message']}")


if __name__ == "__main__":
    asyncio.run(main())
