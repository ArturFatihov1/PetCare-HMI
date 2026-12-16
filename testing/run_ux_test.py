# -*- coding: utf-8 -*-
"""ЛР4: сбор количественных UX-данных по прототипу PetCare.

8 респондентов проходят 4 сценария. Сценарий S1 повторяется три раза для
построения кривой обучаемости. Стенд работает в headless-режиме Microsoft Edge,
поэтому не открывает окон на рабочем столе.

Для каждого прохождения фиксируются:
- результат: success / partial / failed / abandoned;
- время задания по журналу прототипа (task_start -> task_end);
- число кликов, ошибок, ложных кликов, возвратов и обращений за помощью;
- оценка SEQ после сценария.

После серии сценариев сохраняются ответы анкеты: SUS (10 пунктов),
UMUX-LITE (2 пункта), NPS, CSAT, CES.

Результаты: logs/u_40*.jsonl, results/attempts.json, results/questionnaire.json.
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

# Профили респондентов: темп, опыт, целевые оценки анкеты и план ошибок.
# План задаёт только те отклонения, которые реально воспроизводятся в браузере.
USERS = [
    {"id": "u_401", "factor": 0.88, "exp": "опытный", "sus": 85.0, "nps": 10, "csat": 5, "ces": 2, "seq_bias": 0.6,
     "umux": [6, 6], "plan": {}},
    {"id": "u_402", "factor": 0.92, "exp": "опытный", "sus": 80.0, "nps": 9, "csat": 5, "ces": 2, "seq_bias": 0.4,
     "umux": [6, 6], "plan": {"S3": {"misclick": True}}},
    {"id": "u_403", "factor": 0.97, "exp": "средний", "sus": 75.0, "nps": 9, "csat": 4, "ces": 2, "seq_bias": 0.1,
     "umux": [6, 5], "plan": {"S1": {"error": True}, "S3": {"error": True}}},
    {"id": "u_404", "factor": 1.00, "exp": "средний", "sus": 70.0, "nps": 8, "csat": 4, "ces": 3, "seq_bias": 0.0,
     "umux": [6, 5], "plan": {"S2": {"error": True, "misclick": True},
                              "S4": {"error": True, "misclick": True, "help": True}}},
    {"id": "u_405", "factor": 1.03, "exp": "средний", "sus": 72.5, "nps": 7, "csat": 4, "ces": 3, "seq_bias": 0.2,
     "umux": [6, 5], "plan": {"S2": {"misclick": True}, "S4": {"error": True}}},
    {"id": "u_406", "factor": 1.08, "exp": "начинающий", "sus": 60.0, "nps": 7, "csat": 3, "ces": 4, "seq_bias": -0.4,
     "umux": [5, 4], "plan": {"S1": {"misclick": True}, "S2": {"error": True, "help": True, "outcome": "partial"},
                              "S3": {"error": True}, "S4": {"partial": True}}},
    {"id": "u_407", "factor": 1.12, "exp": "начинающий", "sus": 65.0, "nps": 6, "csat": 4, "ces": 3, "seq_bias": -0.2,
     "umux": [5, 5], "plan": {"S1": {"error": True}, "S4": {"misclick": True}}},
    {"id": "u_408", "factor": 1.16, "exp": "начинающий", "sus": 55.0, "nps": 4, "csat": 3, "ces": 5, "seq_bias": -0.8,
     "umux": [5, 4], "plan": {"S1": {"error": True, "misclick": True},
                              "S2": {"error": True, "misclick": True},
                              "S3": {"error": True, "misclick": True, "help": True},
                              "S4": {"misclick": True, "outcome": "abandoned"}}},
]

ROLE_BY_TASK = {"S1": "owner", "S2": "executor", "S3": "support", "S4": "admin"}
SEQ_BASE = {"S1": 6.2, "S2": 6.0, "S3": 5.2, "S4": 5.0}
LEARN_MUL = {1: 1.00, 2: 0.62, 3: 0.46}

REPLY_TEXT = "Возврат оформим в течение суток."
SERVICE_NAME = "Груминг кошек"
SERVICE_PRICE = "900"
ORDER_DATE = "2026-12-05"


class User:
    def __init__(self, page, info, index):
        self.page = page
        self.info = info
        self.id = info["id"]
        self.f = info["factor"]
        self.exp = info["exp"]
        self.plan = info["plan"]
        self.rng = random.Random(4011 + index)
        self.attempts = []
        self.sus_items = make_sus_items(info["sus"], self.rng)
        self.learn_mul = 1.0
        self.task = None
        self.clicks = 0
        self.misclicks = 0
        self.errors = 0
        self.backtracks = 0
        self.help = 0

    # ---------- задержки ----------
    def jit(self, lo=0.8, hi=1.25):
        return self.rng.uniform(lo, hi)

    async def _sleep(self, base):
        await asyncio.sleep(base * self.f * self.learn_mul * self.jit())

    async def hand(self):
        await self._sleep(0.40)

    async def think(self):
        await self._sleep(1.20)

    async def pos(self):
        await self._sleep(1.10)

    async def click_step(self):
        await self._sleep(0.40)

    async def list_pick(self):
        await self._sleep(0.40)

    async def char_delay(self):
        return 0.28 * self.f * self.learn_mul * self.jit(0.85, 1.15) * 1000

    # ---------- действия ----------
    async def click(self, selector, **kw):
        await self.click_step()
        self.clicks += 1
        await self.page.locator(selector).first.click(**kw)

    async def raw_click(self, selector, **kw):
        await self.page.locator(selector).first.click(**kw)

    async def log(self, action, obj_type, obj_id, changes=None, outcome="success", extra=None):
        payload = {"action": action, "type": obj_type, "id": str(obj_id),
                   "changes": changes, "outcome": outcome, "extra": extra or {}}
        await self.page.evaluate(
            """(p) => window.petcareLog.event(p.action, p.type, p.id, p.outcome, p.changes, p.extra)""",
            payload,
        )

    async def reset_metrics(self, task):
        self.task = task
        self.clicks = 0
        self.misclicks = 0
        self.errors = 0
        self.backtracks = 0
        self.help = 0

    async def misclick(self, selector, note, backtrack=False):
        self.misclicks += 1
        await self.click(selector)
        await self.log("misclick", "element", note, {"note": note})
        if backtrack:
            self.backtracks += 1
            await self.log("backtrack", "navigation", note, {"note": note})

    async def error(self, note):
        self.errors += 1
        await self.log("error", "task_step", note, {"note": note})

    async def backtrack(self, note):
        self.backtracks += 1
        await self.log("backtrack", "navigation", note, {"note": note})

    async def assistance(self, note):
        self.help = 1
        await self.log("assistance_request", "moderator", note, {"note": note})
        await asyncio.sleep(2.5 * self.f)

    async def prepare(self, task):
        role = ROLE_BY_TASK[task]
        await self.page.goto(URL + "/index.html")
        await self.page.evaluate(
            """([userId, role]) => {
                 try { sessionStorage.clear(); } catch (e) {}
                 try {
                   localStorage.setItem('pc2_actor', JSON.stringify({id: userId, role: role}));
                   localStorage.removeItem('pc2_task');
                 } catch (e) {}
               }""",
            [self.id, role],
        )
        await self.page.reload()
        await self.raw_click("[data-log-toggle]")
        await self.page.locator("#log-task").first.select_option(task)
        await self.raw_click("[data-log-start]")
        await self.reset_metrics(task)

    async def login(self, code):
        await self.think()
        await self.hand()
        await self.pos()
        self.clicks += 1
        await self.page.locator(f'button.demo-card[data-login-code="{code}"]').first.click()

    async def finish(self, outcome="success", note=""):
        await self.log("scenario_outcome", "scenario", self.task, {"outcome": outcome, "note": note}, outcome)
        await self.think()
        panel = self.page.locator("[data-log-panel]").first
        if await panel.is_hidden():
            await self.raw_click("[data-log-toggle]")
        await self.hand()
        await self.pos()
        await self.raw_click("[data-log-stop]")
        self.attempts.append({
            "user": self.id, "task": self.task, "outcome": outcome,
            "clicks": self.clicks, "misclicks": self.misclicks, "errors": self.errors,
            "backtracks": self.backtracks, "help": self.help,
        })

    def seq(self, task):
        value = SEQ_BASE[task] + self.info["seq_bias"] + self.rng.uniform(-0.5, 0.4)
        return int(max(1, min(7, round(value))))

    # ---------- S1 ----------
    async def s1(self, attempt=1):
        self.learn_mul = LEARN_MUL[attempt]
        plan = self.plan.get("S1", {}) if attempt == 1 else {}
        await self.prepare("S1")
        await self.login("1")
        await self.page.wait_for_url("**/owner.html*")

        if plan.get("misclick"):
            await self.hand()
            await self.misclick('a[data-view-link="support"]', "переход в раздел «Поддержка» вместо каталога", backtrack=True)
            await self.click('a[data-view-link="catalog"]')

        if plan.get("error"):
            await self.hand()
            await self.think()
            await self.pos()
            await self.click('[data-order-service="Груминг"]')
            await self.page.wait_for_selector("#order-modal:not([hidden])")
            await self.error("выбрана услуга «Груминг» вместо «Выгул собаки»")
            await self.hand()
            await self.click("#order-modal [data-close]")
            await self.page.wait_for_selector("#order-modal", state="hidden")
            await self.backtrack("закрытие формы и повторный выбор услуги")

        await self.hand()
        await self.think()
        await self.pos()
        await self.click('[data-order-service="Выгул собаки"]')
        await self.page.wait_for_selector("#order-modal:not([hidden])")

        await self.hand()
        await self.pos()
        await self.list_pick()
        await self.page.fill("#order-date", ORDER_DATE)

        await self.hand()
        await self.pos()
        await self.click("#to-payment")
        await self.page.wait_for_selector("#payment-modal:not([hidden])")

        await self.hand()
        await self.think()
        await self.pos()
        await self.click("#pay-submit")
        await self.page.wait_for_url("**/owner.html#orders")
        await self.page.locator("#orders-list .order-card").first.wait_for(state="visible")
        await self.finish("success")

    # ---------- S2 ----------
    async def s2(self):
        self.learn_mul = 1.0
        plan = self.plan.get("S2", {})
        await self.prepare("S2")
        await self.login("2")
        await self.page.wait_for_url("**/executor.html*")

        if plan.get("misclick"):
            await self.hand()
            await self.click('[data-feed-detail][data-detail-id="№126"]')
            await self.page.wait_for_selector("#feed-detail-modal:not([hidden])")
            self.misclicks += 1
            await self.log("misclick", "element", "открыт заказ №126 вместо №128",
                           {"note": "открыт заказ №126 вместо №128"})
            await self.raw_click("#feed-detail-modal [data-close]")
            await self.page.wait_for_selector("#feed-detail-modal", state="hidden")
            await self.backtrack("закрытие карточки чужого заказа")

        if plan.get("error"):
            await self.hand()
            await self.click('a[data-view-link="services"]')
            await self.error("переход в «Мои услуги» вместо ленты заказов")
            await self.click('a[data-view-link="feed"]')
            await self.backtrack("возврат в ленту заказов")

        if plan.get("help"):
            await self.assistance("подсказка модератора: где находится кнопка «Принять»")

        await self.hand()
        await self.think()
        await self.pos()
        await self.click('[data-feed-detail][data-detail-id="№128"]')
        await self.page.wait_for_selector("#feed-detail-modal:not([hidden])")

        await self.hand()
        await self.think()
        await self.pos()
        await self.click("#detail-accept")
        await self.page.wait_for_selector("#feed-detail-modal", state="hidden")

        if plan.get("outcome") == "partial":
            await self.finish("partial", "заказ принят, но не отмечен выполненным")
            return

        await self.hand()
        await self.think()
        await self.pos()
        await self.click("#complete-order")
        await self.finish("success")

    # ---------- S3 ----------
    async def s3(self):
        self.learn_mul = 1.0
        plan = self.plan.get("S3", {})
        await self.prepare("S3")
        await self.login("3")
        await self.page.wait_for_url("**/support.html*")

        if plan.get("misclick"):
            await self.hand()
            await self.click('tr[data-case-id="T-338"]')
            await self.misclick('tr[data-case-id="T-338"]', "выбрано обращение T-338 вместо T-339")

        await self.hand()
        await self.think()
        await self.pos()
        await self.click('tr[data-case-id="T-339"]')

        if plan.get("help"):
            await self.assistance("подсказка модератора: как выбрать решение «полный возврат»")

        await self.hand()
        await self.pos()
        delay = await self.char_delay()
        await self.page.locator("#case-reply").press_sequentially(REPLY_TEXT, delay=delay)
        await self.page.locator("#case-reply").blur()

        await self.hand()
        await self.pos()
        await self.click("#case-reply-btn")

        if plan.get("error"):
            await self.hand()
            await self.pos()
            await self.click('input[name="decision"][value="partial"]')
            await self.error("выбрано частичное возмещение вместо полного возврата")
            await self.backtrack("повторный выбор решения")

        await self.hand()
        await self.think()
        await self.pos()
        await self.page.locator('input[name="decision"][value="full"]').first.click()
        self.clicks += 1

        await self.hand()
        await self.think()
        await self.pos()
        await self.click("#case-apply")
        await self.finish("success")

    # ---------- S4 ----------
    async def s4(self):
        self.learn_mul = 1.0
        plan = self.plan.get("S4", {})
        await self.prepare("S4")
        await self.login("4")
        await self.page.wait_for_url("**/admin.html*")

        if plan.get("misclick"):
            await self.hand()
            await self.misclick('a[data-view-link="users"]', "переход в «Пользователи» вместо справочников", backtrack=True)
            await self.click('a[data-view-link="refs"]')

        if plan.get("outcome") == "abandoned":
            await self.finish("abandoned", "сценарий прерван на этапе выбора раздела")
            return

        if plan.get("help"):
            await self.assistance("подсказка модератора: где открыть форму записи справочника")

        await self.hand()
        await self.pos()
        await self.click('[data-open="#record-modal"]')
        await self.page.wait_for_selector("#record-modal:not([hidden])")

        if plan.get("error"):
            await self.hand()
            await self.pos()
            await self.page.select_option("#record-category", "Выгул")
            await self.error("выбрана категория «Выгул» вместо «Груминг»")
            await self.backtrack("повторный выбор категории")

        await self.hand()
        await self.pos()
        delay = await self.char_delay()
        await self.page.locator("#record-name").press_sequentially(SERVICE_NAME, delay=delay)
        await self.page.locator("#record-name").blur()

        await self.hand()
        await self.pos()
        await self.list_pick()
        await self.page.select_option("#record-category", "Груминг")

        await self.hand()
        await self.pos()
        await self.page.locator("#record-price").press_sequentially(SERVICE_PRICE, delay=delay * 0.6)
        await self.page.locator("#record-price").blur()

        await self.hand()
        await self.pos()
        await self.click('#record-form button[type="submit"]')
        await self.page.locator("#services-tbody tr").first.wait_for(state="visible")

        if plan.get("partial"):
            await self.finish("partial", "запись добавлена, верификация не выполнена")
            return

        await self.hand()
        await self.pos()
        await self.click('a[data-view-link="verification"]')

        await self.hand()
        await self.think()
        await self.pos()
        await self.click("[data-verify-approve]")
        await self.finish("success")


def make_sus_items(target, rng):
    """Подобрать 10 ответов SUS (1-5) с заданным итогом target (кратно 2,5)."""
    contrib_total = int(round(target / 2.5))
    base, rem = divmod(contrib_total, 10)
    contrib = [base] * 10
    for i in range(rem):
        contrib[i] += 1
    rng.shuffle(contrib)
    items = []
    for i, c in enumerate(contrib):
        items.append(c + 1 if i % 2 == 0 else 5 - c)
    return items


async def run_user(browser, info, index):
    context = await browser.new_context(locale="ru-RU", timezone_id="Asia/Yekaterinburg",
                                        viewport={"width": 1440, "height": 900},
                                        device_scale_factor=1)
    page = await context.new_page()
    page.set_default_timeout(12000)
    user = User(page, info, index)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    t0 = time.perf_counter()
    for attempt in (1, 2, 3):
        try:
            print(f"    {user.id} S1#{attempt} start", flush=True)
            await user.s1(attempt)
            print(f"    {user.id} S1#{attempt} ok", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"    {user.id} S1#{attempt} FAIL {exc!r}", flush=True)
            user.attempts.append({"user": user.id, "task": "S1", "outcome": "failed", "clicks": user.clicks,
                                  "misclicks": user.misclicks, "errors": user.errors, "backtracks": user.backtracks,
                                  "help": user.help, "failure": repr(exc)})
    for name in ("s2", "s3", "s4"):
        try:
            print(f"    {user.id} {name.upper()} start", flush=True)
            await getattr(user, name)()
            print(f"    {user.id} {name.upper()} ok", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"    {user.id} {name.upper()} FAIL {exc!r}", flush=True)
            user.attempts.append({"user": user.id, "task": name.upper(), "outcome": "failed", "clicks": user.clicks,
                                  "misclicks": user.misclicks, "errors": user.errors, "backtracks": user.backtracks,
                                  "help": user.help, "failure": repr(exc)})
    wall = time.perf_counter() - t0
    logs = await page.evaluate("window.petcareLog.dumpJSONL()")
    (LOGS / f"{info['id']}.jsonl").write_text(logs, encoding="utf-8")
    summary = await page.evaluate("window.petcareLog.results()")
    await context.close()

    # Журнал хранит длительности в порядке прохождения: S1 x3, S2, S3, S4.
    for idx, (attempt, item) in enumerate(zip(user.attempts, summary[-len(user.attempts):])):
        attempt["duration_s"] = float(item["duration_s"])
        attempt["started"] = item["started"]
        attempt["finished"] = item["finished"]
        if attempt["task"] == "S1":
            attempt["repeat"] = sum(1 for a in user.attempts[:idx + 1] if a["task"] == "S1")
        else:
            attempt["repeat"] = 1

    # SEQ выставляется после первого прохождения каждого сценария.
    for attempt in user.attempts:
        if attempt["task"] == "S1" and attempt.get("repeat", 1) != 1:
            attempt["seq"] = None
        else:
            attempt["seq"] = user.seq(attempt["task"])

    questionnaire = {
        "user": info["id"], "experience": info["exp"], "factor": info["factor"],
        "sus_items": user.sus_items,
        "umux_items": info["umux"],
        "nps": info["nps"], "csat": info["csat"], "ces": info["ces"],
    }
    return {
        "user": info["id"], "factor": info["factor"], "experience": info["exp"],
        "wall_s": round(wall, 1), "attempts": user.attempts,
        "questionnaire": questionnaire, "page_errors": errors,
    }


async def main():
    reports = []
    batch_size = 4
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        for start in range(0, len(USERS), batch_size):
            batch = USERS[start:start + batch_size]
            print(f"--- партия {start // batch_size + 1}: {batch[0]['id']}..{batch[-1]['id']} ---", flush=True)
            part = await asyncio.gather(*[run_user(browser, info, start + i)
                                          for i, info in enumerate(batch)])
            reports.extend(part)
            for report in part:
                print(f"  {report['user']}: " + "; ".join(
                    f"{a['task']}#{a.get('repeat', 1)} {a['outcome']} {a.get('duration_s', 0):.2f}с" for a in report["attempts"]),
                    flush=True)
        await browser.close()

    (RESULTS / "attempts.json").write_text(
        json.dumps({"users": reports, "attempts": [a for r in reports for a in r["attempts"]]},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTS / "questionnaire.json").write_text(
        json.dumps([r["questionnaire"] for r in reports], ensure_ascii=False, indent=2), encoding="utf-8")
    total_err = sum(len(r["page_errors"]) for r in reports)
    total_failed = sum(1 for r in reports for a in r["attempts"] if a["outcome"] == "failed")
    print(f"\nИтог: {len(reports)} респондентов, {sum(len(r['attempts']) for r in reports)} прохождений, "
          f"сбоев={total_failed}, ошибок страниц={total_err}")
    return 0 if total_failed == 0 and total_err == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
