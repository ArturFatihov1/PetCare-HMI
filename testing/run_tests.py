# -*- coding: utf-8 -*-
"""ЛР2: автоматизированное тестирование прототипа PetCare в headless-режиме.

Моделирует 6 испытуемых, каждый выполняет 4 тестовых задания (сценария).
Задержки между действиями имитируют операции GOMS: перемещение руки 0,4 с,
обдумывание 1,2 с, позиционирование курсора 1,1 с, клик 0,4 с, набор 0,28 с/символ.
Каждому испытуемому назначен коэффициент скорости (0.75–1.35).

Результаты: logs/u_<id>.jsonl (лог-файлы), logs/petcare_log_all.jsonl,
results/test_report.json (проверки соответствия сценариев).
"""
import asyncio
import json
import random
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

BASE = Path(__file__).resolve().parent.parent
PROTO = BASE / "prototype"
LOGS = BASE / "logs"
RESULTS = BASE / "results"
LOGS.mkdir(exist_ok=True)
RESULTS.mkdir(exist_ok=True)

URL = PROTO.as_uri()

USERS = [
    {"id": "u_101", "factor": 0.75},
    {"id": "u_102", "factor": 0.90},
    {"id": "u_103", "factor": 1.00},
    {"id": "u_104", "factor": 1.10},
    {"id": "u_105", "factor": 1.20},
    {"id": "u_106", "factor": 1.35},
]

ROLE_BY_TASK = {"S1": "owner", "S2": "executor", "S3": "support", "S4": "admin"}

REPLY_TEXT = "Возврат оформим в течение суток."
SERVICE_NAME = "Груминг кошек"
SERVICE_PRICE = "900"
ORDER_DATE = "2026-11-18"


def jit(lo=0.8, hi=1.25):
    return random.uniform(lo, hi)


class User:
    def __init__(self, page, info):
        self.page = page
        self.id = info["id"]
        self.f = info["factor"]
        self.checks = []

    async def hand(self):
        await asyncio.sleep(0.40 * self.f * jit())

    async def think(self):
        await asyncio.sleep(1.20 * self.f * jit())

    async def pos(self):
        await asyncio.sleep(1.10 * self.f * jit())

    async def click_step(self):
        await asyncio.sleep(0.40 * self.f * jit(0.7, 1.2))

    async def list_pick(self):
        await asyncio.sleep(0.40 * self.f * jit())

    async def char_delay(self):
        return 0.28 * self.f * jit(0.85, 1.15) * 1000  # мс

    async def click(self, selector, **kw):
        await self.click_step()
        await self.page.locator(selector).first.click(**kw)

    async def check(self, name, ok, detail=""):
        self.checks.append({"user": self.id, "check": name, "ok": bool(ok), "detail": detail})

    async def prepare(self, task):
        """Открыть вход, назначить актёра и роль, начать задание."""
        role = ROLE_BY_TASK[task]
        await self.page.goto(URL + "/index.html")
        await self.page.evaluate(
            """([userId, role, task]) => {
                 try { sessionStorage.clear(); } catch (e) {}
                 try {
                   localStorage.setItem('pc2_actor', JSON.stringify({id: userId, role: role}));
                   localStorage.removeItem('pc2_task');
                 } catch (e) {}
               }""",
            [self.id, role, task],
        )
        await self.page.reload()
        await self.page.locator("[data-log-toggle]").first.click()
        await self.page.locator("#log-task").first.select_option(task)
        await self.click("[data-log-start]")

    async def login(self, code):
        await self.think()
        await self.hand()
        await self.pos()
        await self.page.locator(f'button.demo-card[data-login-code="{code}"]').first.click()

    async def open_widget(self):
        panel = self.page.locator("[data-log-panel]").first
        if await panel.is_hidden():
            await self.page.locator("[data-log-toggle]").first.click()

    async def finish(self):
        await self.think()
        await self.open_widget()
        await self.hand()
        await self.pos()
        await self.page.locator("[data-log-stop]").first.click()

    # ---------------- сценарий 1: владелец ----------------
    async def s1(self):
        await self.prepare("S1")
        await self.login("1")                       # шаг 1: вход
        await self.page.wait_for_url("**/owner.html*")
        await self.hand()                            # шаг 2: выбор услуги
        await self.think()
        await self.pos()
        await self.page.locator('[data-order-service="Выгул собаки"]').first.click()
        await self.page.wait_for_selector("#order-modal:not([hidden])")
        await self.hand()                            # шаг 3: дата выгула
        await self.pos()
        await self.list_pick()
        await self.page.fill("#order-date", ORDER_DATE)
        await self.hand()                            # шаг 4: переход к оплате
        await self.pos()
        await self.click("#to-payment")
        await self.page.wait_for_selector("#payment-modal:not([hidden])")
        await self.hand()                            # шаг 5: оплата
        await self.think()
        await self.pos()
        await self.click("#pay-submit")
        await self.page.wait_for_url("**/owner.html#orders")
        card = self.page.locator("#orders-list .order-card").first
        await card.wait_for(state="visible")
        text = await card.inner_text()
        await self.check("S1: заказ №132 появился в «Мои заказы»", "№132" in text, text[:60].replace("\n", " "))
        await self.finish()                          # шаг 6: контроль + завершение
        ok = "№132" in text
        await self.check("S1: заказ оформлен и оплачен", ok)

    # ---------------- сценарий 2: исполнитель ----------------
    async def s2(self):
        await self.prepare("S2")
        await self.login("2")
        await self.page.wait_for_url("**/executor.html*")
        await self.hand()                            # шаг 2: детали заказа №128
        await self.think()
        await self.pos()
        await self.page.locator('[data-feed-detail][data-detail-id="№128"]').first.click()
        await self.page.wait_for_selector("#feed-detail-modal:not([hidden])")
        await self.hand()                            # шаг 3: принятие заказа
        await self.think()
        await self.pos()
        await self.click("#detail-accept")
        accept = self.page.locator('[data-accept-order="№128"]').first
        state = (await accept.inner_text()).strip()
        await self.check("S2: кнопка заказа №128 перешла в «Принят»", state == "Принят", state)
        await self.hand()                            # шаг 4: отметка выполнения
        await self.think()
        await self.pos()
        await self.click("#complete-order")
        complete = self.page.locator("#complete-order")
        text = (await complete.inner_text()).strip()
        await self.check("S2: активный заказ отмечен выполненным", "выполнен" in text.lower(), text)
        await self.finish()                          # шаг 5: завершение

    # ---------------- сценарий 3: поддержка ----------------
    async def s3(self):
        await self.prepare("S3")
        await self.login("3")
        await self.page.wait_for_url("**/support.html*")
        await self.hand()                            # шаг 2: выбор обращения T-339
        await self.think()
        await self.pos()
        await self.page.locator('tr[data-case-id="T-339"]').first.click()
        await self.hand()                            # шаг 3: набор ответа (32 символа)
        await self.pos()
        delay = await self.char_delay()
        await self.page.locator("#case-reply").press_sequentially(REPLY_TEXT, delay=delay)
        await self.page.locator("#case-reply").blur()
        await self.hand()                            # шаг 4: отправка ответа
        await self.pos()
        await self.click("#case-reply-btn")
        await self.hand()                            # шаг 5: выбор решения «полный возврат»
        await self.think()
        await self.pos()
        await self.page.locator('input[name="decision"][value="full"]').first.click()
        await self.hand()                            # шаг 6: применение решения
        await self.think()
        await self.pos()
        await self.click("#case-apply")
        row = self.page.locator('tr[data-case-id="T-339"]')
        closed = await row.get_attribute("class")
        badge = await row.locator(".badge--closed").count()
        await self.check("S3: обращение T-339 закрыто, строка отмечена в очереди",
                         "is-closed" in (closed or "") and badge == 1)
        await self.finish()                          # шаг 7: завершение

    # ---------------- сценарий 4: администратор ----------------
    async def s4(self):
        await self.prepare("S4")
        await self.login("4")
        await self.page.wait_for_url("**/admin.html*")
        await self.hand()                            # шаг 2: форма добавления записи
        await self.pos()
        await self.click('[data-open="#record-modal"]')
        await self.page.wait_for_selector("#record-modal:not([hidden])")
        await self.hand()                            # шаг 3: название услуги (13 символов)
        await self.pos()
        delay = await self.char_delay()
        await self.page.locator("#record-name").press_sequentially(SERVICE_NAME, delay=delay)
        await self.page.locator("#record-name").blur()
        await self.hand()                            # шаг 4: категория «Груминг»
        await self.pos()
        await self.list_pick()
        await self.page.select_option("#record-category", "Груминг")
        await self.hand()                            # шаг 5: цена 900
        await self.pos()
        await self.page.locator("#record-price").press_sequentially(SERVICE_PRICE, delay=delay * 0.6)
        await self.page.locator("#record-price").blur()
        await self.hand()                            # шаг 6: сохранение записи
        await self.pos()
        await self.click('#record-form button[type="submit"]')
        first_row = await self.page.locator("#services-tbody tr").first.inner_text()
        await self.check("S4: запись «Груминг кошек» добавлена в справочник", SERVICE_NAME in first_row)
        await self.hand()                            # шаг 7: переход к верификации
        await self.pos()
        await self.click('a[data-view-link="verification"]')
        await self.hand()                            # шаг 8: одобрение заявки
        await self.think()
        await self.pos()
        await self.page.locator("[data-verify-approve]").first.click()
        item = self.page.locator(".verification-item").first
        status_text = await item.locator("[data-verify-status]").inner_text()
        await self.check("S4: заявка «Петрова Анна» верифицирована", "Верифицирован" in status_text, status_text)
        await self.finish()                          # шаг 9: завершение


async def run_user(browser, info, picks):
    context = await browser.new_context(locale="ru-RU", timezone_id="Asia/Yekaterinburg",
                                        viewport={"width": 1440, "height": 900},
                                        device_scale_factor=2)
    page = await context.new_page()
    user = User(page, info)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    scenarios = [getattr(user, name) for name in picks]
    t0 = time.perf_counter()
    for scenario in scenarios:
        try:
            await scenario()
        except Exception as exc:  # noqa: BLE001 — протоколируем сбой и продолжаем
            user.checks.append({"user": info["id"], "check": scenario.__name__, "ok": False, "detail": repr(exc)})
    wall = time.perf_counter() - t0
    logs = await page.evaluate("window.petcareLog.dumpJSONL()")
    out = LOGS / f"{info['id']}.jsonl"
    out.write_text(logs, encoding="utf-8")
    summary = await page.evaluate("window.petcareLog.results()")
    await context.close()
    return {
        "user": info["id"], "factor": info["factor"], "wall_s": round(wall, 1),
        "events": logs.count("\n") + 1 if logs else 0, "summary": summary,
        "checks": user.checks, "page_errors": errors,
    }


async def main():
    random.seed(2026)
    args = sys.argv[1:]
    users = USERS
    picks = [User.s1, User.s2, User.s3, User.s4]
    if "--tasks" in args:
        names = args[args.index("--tasks") + 1].split(",")
        picks = [getattr(User, name) for name in names]
    elif "--smoke" in args:
        picks = [User.s1]
    if "--smoke" in args:
        users = USERS[:1]
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        pick_names = [p.__name__ for p in picks]
        reports = await asyncio.gather(*[run_user(browser, info, pick_names) for info in users])
        await browser.close()

    all_lines = []
    for user in reports:
        text = (LOGS / f"{user['user']}.jsonl").read_text(encoding="utf-8")
        all_lines.extend([line for line in text.splitlines() if line.strip()])
    (LOGS / "petcare_log_all.jsonl").write_text("\n".join(all_lines), encoding="utf-8")

    report = {"users": reports}
    (RESULTS / "test_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    ok_all = True
    for user in reports:
        bad = [c for c in user["checks"] if not c["ok"]]
        ok_all = ok_all and not bad
        print(f"[{user['user']}] фактор={user['factor']} wall={user['wall_s']}с "
              f"событий={user['events']} проверок={len(user['checks'])} ошибок={len(bad)} "
              f"page_errors={len(user['page_errors'])}")
        for check in user["checks"]:
            mark = "OK " if check["ok"] else "FAIL"
            print(f"   {mark} {check['check']} :: {check.get('detail', '')[:80]}")
    print("ИТОГ:", "все проверки пройдены" if ok_all else "есть непройденные проверки")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
