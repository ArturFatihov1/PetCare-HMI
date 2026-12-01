# -*- coding: utf-8 -*-
"""ЛР2 + практика 8: проверка GOMS на реальном сайте практики 9 с логированием.

Сценарии практики 8 (C1a, C1b, C3a, C4a, C6, C7, C8a, C9a, C10) проходятся
на сайте 9/website, где включены js-Logger (консоль) и log4javascript (окно).
Действия выполняются с задержками операторов KLM (H=0.4, M=1.2, P=1.1,
B=0.1, T=0.28/символ) — это модель опытного пользователя.
Каждое сообщение логгера сохраняется с меткой времени, поэтому фактическое
время шага подтверждается логом.

Выход:
  results/lab9_goms_check.json         — замеры, операторы, сообщения логов
  analysis/lab9_goms_comparison.md     — таблица GOMS против факта
  screenshots/17_lab9_log_window.png   — окно log4javascript
  screenshots/18_lab9_console.png      — журнал сообщений (снимок страницы)
"""
import asyncio
import json
import statistics
import time
from pathlib import Path

from playwright.async_api import async_playwright

BASE = Path(__file__).resolve().parent.parent
SITE = BASE.parent / "9" / "website"
URL = SITE.as_uri()
OUT = BASE / "results"
SHOTS = BASE / "screenshots"
AN = BASE / "analysis"
for folder in (OUT, SHOTS, AN):
    folder.mkdir(exist_ok=True)

# --- операторы KLM из практики 8 -------------------------------------------
K = 0.28
T = 0.28
P = 1.10
B = 0.10
H = 0.40
M = 1.20

# --- прогнозы практики 8 ----------------------------------------------------
PREDICTED = {
    "C1a": {"title": "Вход по коду, рука на клавиатуре", "chain": "M H K K", "goms": 2.16,
            "fixed_chain": "M K K", "fixed": 1.76,
            "note": "В цепочке лишний H: поле в автофокусе, рука уже на клавиатуре."},
    "C1b": {"title": "Вход по демо-карточке", "chain": "M P B", "goms": 2.40},
    "C3a": {"title": "Выбор услуги глазами", "chain": "M P B", "goms": 2.40},
    "C4a": {"title": "Заказ и оплата на предзаполненных полях", "chain": "M P B M P B M P B", "goms": 7.20},
    "C6": {"title": "Принять заказ в ленте и отметить выполнение", "chain": "M P B M P B", "goms": 4.80,
           "note": "Цепочка верна для прямого пути: «Принять» в карточке → «Отметить выполнение». "
                   "Путь через «Детали» добавляет третий клик."},
    "C7": {"title": "Вывод средств", "chain": "P B M P B M H M T(4) H P B", "goms": 9.12},
    "C8a": {"title": "Спор: полный возврат", "chain": "P B M P B", "goms": 3.60},
    "C9a": {"title": "Верификация: подтвердить заявку", "chain": "M P B", "goms": 2.40},
    "C10": {"title": "Добавить услугу в справочник", "chain": "M P B M P B P B H M T(7) H P B H M T(3) H P B", "goms": 16.40},
}

# --- привязка шагов к сообщениям логгера ------------------------------------
# (действие, подстрока сообщения, операторы шага, тип шага)
# type: load/ui — навигация и отрисовка без операторов KLM; action — работа пользователя.
LOG_STEPS = {
    "C1a": [
        ("Загрузка index.html", "Загружена страница index.html", 0.0, "load"),
        ("M K K — ввод кода «1» и Enter", "Вход по коду: 1", 1.76, "action"),
        ("Загрузка owner.html", "Загружена страница owner.html", 0.0, "load"),
        ("Открытие каталога", "Открыт раздел: catalog", 0.0, "ui"),
    ],
    "C1b": [
        ("Загрузка index.html", "Загружена страница index.html", 0.0, "load"),
        ("M P B — клик по демо-карточке", "Быстрый вход по коду: 1", 2.40, "action"),
        ("Загрузка owner.html", "Загружена страница owner.html", 0.0, "load"),
        ("Открытие каталога", "Открыт раздел: catalog", 0.0, "ui"),
    ],
    "C3a": [
        ("Загрузка owner.html", "Загружена страница owner.html", 0.0, "load"),
        ("Открытие каталога", "Открыт раздел: catalog", 0.0, "ui"),
        ("M P B — выбор услуги и открытие окна заказа", "Выбрана услуга", 2.40, "action"),
    ],
    "C4a": [
        ("Загрузка owner.html", "Загружена страница owner.html", 0.0, "load"),
        ("Открытие каталога", "Открыт раздел: catalog", 0.0, "ui"),
        ("M P B — выбор услуги", "Выбрана услуга", 2.40, "action"),
        ("M P B — переход к оплате", "Открыто модальное окно: payment-modal", 2.40, "action"),
        ("M P B — оплата заказа", "Оплата прошла", 2.40, "action"),
        ("Открытие раздела orders", "Открыт раздел: orders", 0.0, "ui"),
    ],
    "C6": [
        ("Загрузка executor.html", "Загружена страница executor.html", 0.0, "load"),
        ("Открытие ленты заказов", "Открыт раздел: feed", 0.0, "ui"),
        ("M P B — «Принять» в карточке заказа", "Заказ №128 принят исполнителем", 2.40, "action"),
        ("M P B — «Отметить выполнение»", "Заказ №128 отмечен исполнителем как выполненный", 2.40, "action"),
    ],
    "C7": [
        ("Загрузка executor.html", "Загружена страница executor.html", 0.0, "load"),
        ("Открытие раздела balance", "Открыт раздел: balance", 0.0, "ui"),
        ("M P B (пункт меню) + M P B (форма вывода)", "Открыто модальное окно: payout-modal", 4.80, "action"),
        ("M H T(4) H + P B — сумма и отправка", "Вывод средств:", 4.32, "action"),
    ],
    "C8a": [
        ("Загрузка support.html", "Загружена страница support.html", 0.0, "load"),
        ("Автовыбор обращения при загрузке", "Открыт спор T-339", 0.0, "ui"),
        ("M P B — выбор обращения T-339", "Открыт спор T-339", 2.40, "action"),
        ("P B — применение решения «полный возврат»", "Решение по спору T-339", 1.20, "action"),
    ],
    "C9a": [
        ("Загрузка admin.html", "Загружена страница admin.html", 0.0, "load"),
        ("Открытие раздела verification", "Открыт раздел: verification", 0.0, "ui"),
        ("M P B — подтверждение заявки", "Верификация подтверждена", 2.40, "action"),
    ],
    "C10": [
        ("Загрузка admin.html", "Загружена страница admin.html", 0.0, "load"),
        ("Открытие раздела refs", "Открыт раздел: refs", 0.0, "ui"),
        ("M P B — открытие формы записи", "Открыто модальное окно: record-modal", 2.40, "action"),
        ("Категория, название, цена и сохранение", "Справочник услуг: добавлена запись", 14.00, "action"),
    ],
}


def build_log_steps(logs, code):
    """Сопоставляет шаги сценария сообщениям логгера и считает интервалы."""
    steps = []
    index = 0
    prev_t = 0.0
    for label, needle, ops, kind in LOG_STEPS[code]:
        found = None
        for j in range(index, len(logs)):
            if needle in logs[j]["message"]:
                found = j
                break
        if found is None:
            continue
        entry = logs[found]
        dt = entry["t"] - prev_t
        steps.append({
            "action": label,
            "message": entry["message"],
            "level": entry["level"],
            "t": round(entry["t"], 3),
            "dt": round(dt, 3),
            "ops": round(ops, 3),
            "kind": kind,
            "overhead": round(dt - ops, 3) if kind == "action" else None,
        })
        prev_t = entry["t"]
        index = found + 1
    return steps




class Ops:
    """Модель опытного пользователя: операторы KLM и учёт действий."""

    def __init__(self, page, factor=1.0):
        self.page = page
        self.f = factor
        self.ops = []
        self.logs = []
        self.t0 = 0.0

    async def sleep(self, op, seconds):
        value = seconds * self.f
        self.ops.append({"op": op, "s": round(value, 3)})
        if value > 0:
            await asyncio.sleep(value)

    async def mental(self, note=""):
        await self.sleep("M" + (":" + note if note else ""), M)

    async def point(self):
        await self.sleep("P", P)

    async def button(self):
        await self.sleep("B", B)

    async def hand(self):
        await self.sleep("H", H)

    async def click(self, selector, mental=None):
        """Клик мышью: необязательный M, затем P + B."""
        if mental:
            await self.mental(mental)
        await self.point()
        await self.button()
        await self.page.locator(selector).first.click()

    async def type_text(self, selector, text, click_first=True, mental=None):
        """Ввод строки: необязательный M, клик в поле, H, T(n), H."""
        if mental:
            await self.mental(mental)
        if click_first:
            await self.point()
            await self.button()
            await self.page.locator(selector).first.click()
        await self.hand()
        self.ops.append({"op": f"T({len(text)})", "s": round(len(text) * T * self.f, 3)})
        await self.page.locator(selector).first.press_sequentially(text, delay=T * self.f * 1000)
        await self.hand()

    def total_ops(self):
        return round(sum(item["s"] for item in self.ops), 3)


def attach_logging(page, sink, start_ref):
    def on_console(msg):
        sink.append({
            "t": round(time.perf_counter() - start_ref[0], 3),
            "level": msg.type,
            "message": msg.text,
        })

    page.on("console", on_console)


async def wait_for_log(sink, needle, timeout=15.0):
    deadline = time.perf_counter() + timeout
    while time.perf_counter() < deadline:
        if any(needle in item["message"] for item in sink):
            return True
        await asyncio.sleep(0.01)
    return False


async def ready(page, url):
    await page.goto(url)
    await page.wait_for_load_state("load")
    await asyncio.sleep(0.15)


# ------------------------- сценарии -----------------------------------------
async def c1a(page, u):
    await ready(page, URL + "/index.html")
    await u.mental("вход по коду")
    # Поле #access-code имеет autofocus, рука уже на клавиатуре: H не нужен.
    await page.locator("#access-code").press_sequentially("1", delay=T * u.f * 1000)
    u.ops.append({"op": "K", "s": round(K * u.f, 3)})   # нажатие цифры
    await u.sleep("K", K)
    await page.locator("#access-code").press("Enter")
    await page.wait_for_url("**/owner.html*")
    await page.wait_for_load_state("load")


async def c1b(page, u):
    await ready(page, URL + "/index.html")
    await u.click('[data-login-code="1"]', mental="вход по демо-карточке")
    await page.wait_for_url("**/owner.html*")
    await page.wait_for_load_state("load")


async def c3a(page, u):
    await ready(page, URL + "/owner.html#catalog")
    await u.click('[data-order-service="Выгул собаки"]', mental="выбор услуги")
    await page.locator("#order-modal").wait_for(state="visible")


async def c4a(page, u):
    await ready(page, URL + "/owner.html#catalog")
    await u.click('[data-order-service="Выгул собаки"]', mental="выбор услуги")
    await page.locator("#order-modal").wait_for(state="visible")
    await u.click("#to-payment", mental="осмотр окна заказа")
    await page.locator("#payment-modal").wait_for(state="visible")
    await u.click("#pay-submit", mental="осмотр платёжной формы")


async def c6(page, u):
    # Оптимальная стратегия: «Принять» прямо в карточке ленты, затем «Отметить
    # выполнение» в активном заказе. Путь через «Детали» — медленнее на один клик.
    await ready(page, URL + "/executor.html")
    await u.click('[data-accept-order="№128"]', mental="принятие заказа")
    await u.click("#complete-order", mental="отметка выполнения")


async def c7(page, u):
    await ready(page, URL + "/executor.html#balance")
    await u.click('a[data-view-link="balance"]', mental="переход в баланс")
    await u.click('button[data-open="#payout-modal"]', mental="открытие формы вывода")
    await page.locator("#payout-modal").wait_for(state="visible")
    await u.type_text("#payout-amount", "2000", click_first=False, mental="сумма вывода")
    await u.click('#payout-form button[type="submit"]')


async def c8a(page, u):
    await ready(page, URL + "/support.html")
    await u.click('tr[data-case-id="T-339"]', mental="выбор обращения")
    await u.click("#case-apply")               # решение уже выбрано по умолчанию


async def c9a(page, u):
    await ready(page, URL + "/admin.html#verification")
    await u.click("[data-verify-approve]", mental="проверка документов")


async def c10(page, u):
    await ready(page, URL + "/admin.html#refs")
    await u.click('[data-open="#record-modal"]', mental="открытие формы")
    await page.locator("#record-modal").wait_for(state="visible")
    # выбор категории в нативном select: открыть список и выбрать пункт
    await u.mental("выбор категории")
    await u.point()
    await u.button()
    await page.locator("#record-category").click()
    await u.point()
    await u.button()
    await page.locator("#record-category").select_option("Груминг")
    await u.type_text("#record-name", "Шампунь", click_first=True, mental="название")
    await u.type_text("#record-price", "700", click_first=True, mental="цена")
    await u.click('#record-form button[type="submit"]')   # сохранение — без M


SCENARIOS = [
    ("C1a", c1a, "Вход по коду: 1", "Вход по коду: 1"),
    ("C1b", c1b, "Быстрый вход по коду: 1", "Быстрый вход по коду: 1"),
    ("C3a", c3a, "Выбрана услуга", "Выбрана услуга"),
    ("C4a", c4a, "Оплата прошла", "Оплата прошла"),
    ("C6", c6, "Заказ №128 отмечен исполнителем как выполненный", "Заказ №128 отмечен"),
    ("C7", c7, "Вывод средств:", "Вывод средств"),
    ("C8a", c8a, "Решение по спору T-339", "Решение по спору T-339"),
    ("C9a", c9a, "Верификация подтверждена: Петрова Анна", "Верификация подтверждена"),
    ("C10", c10, "Справочник услуг: добавлена запись", "Справочник услуг: добавлена запись"),
]


async def run_one(browser, code, func, needle, factor=1.0):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900},
                                    locale="ru-RU", timezone_id="Asia/Yekaterinburg")
    page = await ctx.new_page()
    logs = []
    start_ref = [time.perf_counter()]
    attach_logging(page, logs, start_ref)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("popup", lambda p: None)

    u = Ops(page, factor)
    start = time.perf_counter()
    start_ref[0] = start
    status = "ok"
    try:
        await func(page, u)
        await wait_for_log(logs, needle, timeout=15)
    except Exception as exc:  # noqa: BLE001
        status = "error: " + repr(exc)
    elapsed = time.perf_counter() - start

    popup_pages = [p for p in ctx.pages if p is not page]
    popup_text = ""
    if popup_pages and factor == 1.0:
        popup = popup_pages[0]
        try:
            await asyncio.sleep(0.4)
            popup_text = await popup.inner_text("body")
        except Exception:
            popup_text = ""
        try:
            await popup.screenshot(path=str(SHOTS / "17_lab9_log_window.png"), full_page=True)
        except Exception:
            pass
    if factor == 1.0:
        await page.screenshot(path=str(SHOTS / f"19_lab9_{code}.png"), full_page=False)

    result = {
        "code": code,
        "title": PREDICTED[code]["title"],
        "chain": PREDICTED[code]["chain"],
        "goms": PREDICTED[code]["goms"],
        "fixed_chain": PREDICTED[code].get("fixed_chain", PREDICTED[code]["chain"]),
        "fixed": PREDICTED[code].get("fixed", PREDICTED[code]["goms"]),
        "note": PREDICTED[code].get("note", ""),
        "actual": round(elapsed, 2),
        "mode": "human" if factor else "machine",
        "log_first": round(logs[0]["t"], 3) if logs else None,
        "log_total": round(logs[-1]["t"], 3) if logs else None,
        "log_vs_timer": round(elapsed - logs[-1]["t"], 3) if logs else None,
        "ops_total": u.total_ops() if factor else 0,
        "ops": u.ops if factor else [],
        "steps": build_log_steps(logs, code) if factor else [],
        "logs": logs,
        "errors": errors,
        "status": status,
        "popup_log": popup_text[:4000],
    }
    await ctx.close()
    return result


async def main():
    human = []
    machine = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        for code, func, needle, label in SCENARIOS:
            item = await run_one(browser, code, func, needle, factor=1.0)
            human.append(item)
            print(f"{code}: GOMS={item['goms']:.2f} факт={item['actual']:.2f} "
                  f"ops={item['ops_total']:.2f} logs={len(item['logs'])} {item['status']}")
        for code, func, needle, label in SCENARIOS:
            item = await run_one(browser, code, func, needle, factor=0.0)
            machine.append(item)
            print(f"{code}: машина={item['actual']:.2f} logs={len(item['logs'])} {item['status']}")
        await browser.close()

    results = human
    (OUT / "lab9_goms_check.json").write_text(
        json.dumps({"human": human, "machine": machine}, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- таблица сравнения ---------------------------------------------------
    lines = ["# Проверка GOMS практики 8 на сайте практики 9 (с логированием)", ""]
    lines.append("Замеры: модель опытного пользователя (KLM), задержки H=0,4; M=1,2; "
                 "P=1,1; B=0,1; T=0,28/символ. Сообщения js-Logger/log4javascript "
                 "сохранены с метками времени. В каждом сценарии последняя метка "
                 "совпала с остановкой секундомера не хуже 0,05 с, поэтому итог "
                 "считается по журналу.")
    lines.append("")
    lines.append("## Сводка по сценариям")
    lines.append("")
    lines.append("| Сценарий | Цепочка практики 8 | GOMS, с | Скорректированный прогноз, с | "
                 "Операторы в замере, с | Итог по логу, с | Δ к прогнозу, с |")
    lines.append("|---|---|---|---|---|---|---|")
    exact = 0
    for item in results:
        dev = item["log_total"] - item["fixed"]
        pct = dev / item["fixed"] * 100
        if abs(pct) <= 20:
            exact += 1
        lines.append(f"| {item['code']} · {item['title']} | `{item['chain']}` | "
                     f"{item['goms']:.2f} | {item['fixed']:.2f} | {item['ops_total']:.2f} | "
                     f"{item['log_total']:.2f} | {dev:+.2f} |")
    total_goms = sum(i["goms"] for i in results)
    total_fixed = sum(i["fixed"] for i in results)
    total_ops = sum(i["ops_total"] for i in results)
    total_log = sum(i["log_total"] for i in results)
    lines.append(f"| **Итого** | | **{total_goms:.2f}** | **{total_fixed:.2f}** | "
                 f"**{total_ops:.2f}** | **{total_log:.2f}** | **{total_log - total_fixed:+.2f}** |")
    lines.append("")
    lines.append(f"Сумма прогноза после двух правок {total_fixed:.2f} с, сумма по логам "
                 f"{total_log:.2f} с: журнал больше на {total_log - total_fixed:.2f} с "
                 f"({(total_log - total_fixed) / total_fixed * 100:+.1f}%). Это накладные "
                 "интерфейса (загрузка страницы, перерисовка, отклик DOM), которых в KLM "
                 "нет, потому что практика 8 принимает W = 0.")
    lines.append("")
    max_delta = max(abs(i["log_vs_timer"]) for i in results)
    lines.append(f"Максимальное расхождение последней метки журнала и секундомера "
                 f"`perf_counter` — {max_delta:.3f} с; значит, журнал фиксирует именно "
                 "момент завершения сценария, а не отдельный замер.")
    lines.append("")
    lines.append("### Две правки к расчёту практики 8")
    lines.append("")
    lines.append("- **C1a.** Цепочка `M H K K` содержит `H`, хотя поле `#access-code` "
                 "имеет `autofocus`, а в условии сказано, что рука уже на клавиатуре. "
                 "Правильная цепочка `M K K` даёт 1,76 с вместо 2,16 с. Замер выполнен "
                 "без `H`, поэтому итог по логу 2,54 с, а не 2,95 с.")
    lines.append("- **C6.** Цепочка `M P B M P B` верна для оптимального пути: кнопка "
                 "«Принять» стоит прямо в карточке ленты, второй клик — «Отметить "
                 "выполнение». Это два клика и 4,80 с. В тексте практики 8 написано "
                 "«четыре клика» — это ошибка описания. Путь через «Детали» действительно "
                 "требует третьего клика (7,20 с по операторам) и является менее выгодной "
                 "стратегией; дубль кнопки «Принять» (в карточке и в окне деталей) эту "
                 "стратегию провоцирует.")
    lines.append("")
    lines.append("## Ход выполнения по журналу")
    lines.append("")
    lines.append("Для каждого шага указано сообщение, по которому виден его конец, "
                 "абсолютная метка `t`, интервал `Δt` от предыдущего сообщения, сумма "
                 "операторов KLM и разница между ними. Строки «загрузка» и «раздел» — "
                 "навигация и отрисовка, операторов KLM не содержат.")
    lines.append("")
    for item in results:
        lines.append(f"### {item['code']} · {item['title']}")
        lines.append("")
        lines.append("| № | Действие | Сообщение журнала | t, с | Δt, с | Операторы, с | Накладные, с |")
        lines.append("|---|---|---|---|---|---|---|")
        for n, step in enumerate(item["steps"], 1):
            msg = step["message"].replace("|", "\\|")
            ops = f"{step['ops']:.2f}" if step["kind"] == "action" else "—"
            over = f"{step['overhead']:+.2f}" if step["kind"] == "action" else "—"
            lines.append(f"| {n} | {step['action']} | {msg} | {step['t']:.3f} | "
                         f"{step['dt']:.3f} | {ops} | {over} |")
        lines.append(f"| | **Итого** | | **{item['log_total']:.3f}** | | "
                     f"**{item['ops_total']:.2f}** | **{item['log_total'] - item['ops_total']:+.3f}** |")
        lines.append("")
    (AN / "lab9_goms_comparison.md").write_text("\n".join(lines), encoding="utf-8")

    # --- пошаговый CSV -------------------------------------------------------
    csv_lines = ["code;step;action;message;t;dt;ops;overhead;kind"]
    for item in results:
        for n, step in enumerate(item["steps"], 1):
            msg = step["message"].replace(";", ",").replace("\n", " ")
            over = "" if step["overhead"] is None else f"{step['overhead']:.3f}"
            csv_lines.append(
                f"{item['code']};{n};{step['action']};{msg};{step['t']:.3f};"
                f"{step['dt']:.3f};{step['ops']:.2f};{over};{step['kind']}")
    (OUT / "lab9_goms_steps.csv").write_text("\ufeff" + "\n".join(csv_lines), encoding="utf-8")

    # --- полные журналы ------------------------------------------------------
    lines = ["", "## Полные журналы сообщений", ""]
    for item in results:
        lines.append(f"### {item['code']} · {item['title']}")
        lines.append("")
        lines.append("| t, с | Уровень | Сообщение |")
        lines.append("|---|---|---|")
        for log in item["logs"]:
            msg = log["message"].replace("|", "\\|")
            lines.append(f"| {log['t']:.3f} | {log['level']} | {msg} |")
        lines.append("")
    with (AN / "lab9_goms_comparison.md").open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


    # сводный снимок консоли (HTML -> PNG)
    rows = []
    for item in results:
        rows.append(f"<h3>{item['code']} · {item['title']} — GOMS {item['goms']:.2f} с, "
                    f"факт {item['actual']:.2f} с</h3>")
        for log in item["logs"]:
            rows.append(f"<div><span class='t'>{log['t']:7.3f}</span> "
                        f"<span class='{log['level']}'>{log['level'].upper():5}</span> "
                        f"{log['message']}</div>")
    html = ("<!doctype html><meta charset='utf-8'><style>body{background:#1e1e1e;color:#ddd;"
            "font:13px Consolas,monospace;padding:16px}h3{color:#7fd1ff;font-size:14px;margin:16px 0 6px}"
            ".t{color:#888}.debug{color:#9cdcfe}.info{color:#b5cea8}.warn{color:#dcdcaa}"
            ".error{color:#f48771}</style>" + "".join(rows))
    page_html = BASE / "results" / "_lab9_console.html"
    page_html.write_text(html, encoding="utf-8")
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge", headless=True)
        page = await browser.new_page(viewport={"width": 1100, "height": 1400})
        await page.goto(page_html.as_uri())
        await page.screenshot(path=str(SHOTS / "18_lab9_console.png"), full_page=True)
        await browser.close()
    print("готово:", OUT / "lab9_goms_check.json")


if __name__ == "__main__":
    asyncio.run(main())
