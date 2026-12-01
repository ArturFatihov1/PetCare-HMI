# -*- coding: utf-8 -*-
"""Практика 10: реализация сценариев GOMS действиями с компонентами интерфейса.

Основа: 18 цепочек операторов (C1a-C10) из отчёта практики 8 (методика KLM)
и прототип PetCare из практики 9 (каталог website/). Скрипт работает в два
этапа и всё выполняет в headless Chrome (Playwright), без экрана пользователя:

  1. Статическая проверка покрытия: каждый элемент, на который опирается
     цепочка, ищется в HTML соответствующей страницы.
  2. Прогоны сценариев: операторы цепочки выполняются как действия с
     элементами (клики, набор текста, Tab, Ctrl+A, Enter), конечное
     состояние каждой цепочки проверяется; снимаются 11 скриншотов.

Протокол пишется в _scenarios_run.txt, скриншоты в screenshots/.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
SITE = BASE / "website"
OUT = BASE / "screenshots"
OUT.mkdir(exist_ok=True)
PROTOCOL = BASE / "_scenarios_run.txt"

URI = {
    name: (SITE / name).as_uri()
    for name in ("index.html", "owner.html", "executor.html", "support.html", "admin.html")
}

# Расчётные времена цепочек из отчёта практики 8 (KLM/GOMS), с
GOMS_TIME = {
    "C1a": 2.16, "C1b": 2.40, "C1c": 3.36, "C2": 27.52,
    "C3a": 2.40, "C3b": 7.00, "C3c": 4.80,
    "C4a": 7.20, "C4b": 16.28, "C5": 11.08,
    "C6": 4.80, "C7": 9.12,
    "C8a": 3.60, "C8b": 9.40, "C8c": 15.92,
    "C9a": 2.40, "C9b": 7.20, "C10": 16.40,
}

# Покрытие: (страница, цепочка, фрагмент HTML, роль элемента в цепочке)
COVERAGE = [
    ("index.html", "C1a", 'id="access-code"', "поле кода с автофокусом (K)"),
    ("index.html", "C1a", 'id="login-form"', "форма входа, отправка по Enter (K)"),
    ("index.html", "C1b", 'data-login-code="1"', "демо-карточка владельца (P B)"),
    ("index.html", "C1c", 'id="access-code"', "поле кода, клик мышью (P B H K K)"),
    ("index.html", "C1c", 'id="login-form"', "форма входа, отправка по Enter (K)"),
    ("index.html", "C2", 'data-auth-tab="register"', "вкладка «Регистрация» (P B)"),
    ("index.html", "C2", 'id="reg-role"', "select роли (P B)"),
    ("index.html", "C2", 'id="reg-name"', "поле «Имя и фамилия» (P B H, T(13))"),
    ("index.html", "C2", 'id="reg-email"', "поле Email (T(12), переход Tab)"),
    ("index.html", "C2", 'id="reg-password"', "поле Пароль (T(8), переход Tab)"),
    ("index.html", "C2", 'id="reg-city"', "поле Город (T(3), переход Tab)"),
    ("index.html", "C2", 'type="checkbox"', "чекбокс согласия (H P B)"),
    ("index.html", "C2", 'class="code-boxes"', "четыре поля кода с автовводом (T(4))"),
    ("index.html", "C2", 'id="confirm-form"', "форма подтверждения email (K)"),
    ("owner.html", "C3a", 'data-order-service="Выгул собаки"', "карточка и кнопка «Заказать» (P B)"),
    ("owner.html", "C3b", 'id="service-search"', "поиск услуг текстом (P B H, T(5))"),
    ("owner.html", "C3c", 'id="service-category"', "фильтр категории (P B P B)"),
    ("owner.html", "C4a", 'id="order-modal"', "модальное окно заказа (M)"),
    ("owner.html", "C4a", 'id="to-payment"', "кнопка «Перейти к оплате» (P B)"),
    ("owner.html", "C4a", 'id="payment-modal"', "модальное окно оплаты (M)"),
    ("owner.html", "C4a", 'id="pay-submit"', "кнопка «Оплатить 1 050 ₽» (P B)"),
    ("owner.html", "C4a", 'id="orders-list"', "лента заказов, заказ №132 (проверка)"),
    ("owner.html", "C4b", 'id="order-address"', "поле «Адрес» для правки (P B, T(21))"),
    ("owner.html", "C5", "data-open-review", "кнопка «Оставить отзыв» (P B)"),
    ("owner.html", "C5", 'id="review-modal"', "окно отзыва (M)"),
    ("owner.html", "C5", 'id="review-text"', "поле комментария (P B H, T(11))"),
    ("owner.html", "C5", 'id="review-form"', "отправка отзыва (P B)"),
    ("executor.html", "C6", 'data-accept-order="№128"', "кнопка «Принять» в ленте (P B)"),
    ("executor.html", "C6", 'id="complete-order"', "кнопка «Отметить выполнение» (P B)"),
    ("executor.html", "C6", 'id="active-order-status"', "статус активного заказа (проверка)"),
    ("executor.html", "C7", 'data-view-link="balance"', "пункт меню «Баланс» (P B)"),
    ("executor.html", "C7", 'id="balance-available"', "доступный баланс (проверка)"),
    ("executor.html", "C7", 'data-open="#payout-modal"', "кнопка «Вывести средства» (P B)"),
    ("executor.html", "C7", 'id="payout-amount"', "поле суммы в автофокусе (T(4))"),
    ("executor.html", "C7", 'id="payout-form"', "кнопка «Вывести» (P B)"),
    ("executor.html", "C7", 'id="payout-history"', "история выплат, «В обработке» (проверка)"),
    ("support.html", "C8a", 'data-case-id="T-339"', "строка спора T-339 (P B)"),
    ("support.html", "C8a", 'id="case-apply"', "кнопка «Применить решение» (P B)"),
    ("support.html", "C8b", 'name="decision"', "радиокнопки решения (P B)"),
    ("support.html", "C8b", 'id="case-amount"', "поле суммы, замена Ctrl+A (K K T(3))"),
    ("support.html", "C8c", 'id="case-comment"', "поле комментария (P B, T(24))"),
    ("admin.html", "C9a", "data-verify-approve", "кнопка «Подтвердить» (P B)"),
    ("admin.html", "C9a", "data-verify-status", "статус заявки (проверка)"),
    ("admin.html", "C9b", "data-verify-reject", "кнопка «Отклонить» (P B)"),
    ("admin.html", "C9b", 'id="reject-reason"', "select причины (P B)"),
    ("admin.html", "C9b", 'id="reject-form"', "кнопка «Отклонить заявку» (P B)"),
    ("admin.html", "C10", 'data-open="#record-modal"', "кнопка «Добавить запись» (P B)"),
    ("admin.html", "C10", 'id="record-category"', "select категории (P B P B)"),
    ("admin.html", "C10", 'id="record-name"', "поле «Название услуги» (T(7))"),
    ("admin.html", "C10", 'id="record-price"', "поле «Цена, ₽» (P B H, T(3))"),
    ("admin.html", "C10", 'id="record-form"', "кнопка «Добавить» (P B)"),
    ("admin.html", "C10", 'id="services-tbody"', "таблица справочника (проверка)"),
]

RUN_ORDER = [
    "C1a", "C1b", "C1c", "C2",
    "C3a", "C3b", "C3c",
    "C4a", "C4b", "C5",
    "C6", "C7",
    "C8a", "C8b", "C8c",
    "C9a", "C9b", "C10",
]

LINES = []

STATS = {"steps": 0, "checks": 0, "checks_ok": 0}


def w(text=""):
    LINES.append(text)
    print(text)


def step(code, n, op, label, fn=None):
    if fn:
        fn()
    STATS["steps"] += 1
    w(f"  {code}.{n:02d} [{op}] {label}")


def prep(code, label):
    STATS["steps"] += 1
    w(f"  {code}.-- [подг.] {label}")


def verify(code, checks):
    ok_all = True
    for label, cond in checks:
        mark = "OK  " if cond else "FAIL"
        STATS["checks"] += 1
        STATS["checks_ok"] += 1 if cond else 0
        w(f"  {code} проверка {mark}: {label}")
        ok_all = ok_all and cond
    return ok_all


def norm(text):
    """Нормализует неразрывные пробелы денежного формата (ru-RU)."""
    return (text or "").replace("\u00a0", " ")


def shot(page, name):
    page.screenshot(path=str(OUT / name))
    w(f"  скриншот: screenshots/{name}")


def is_visible(page, sel):
    return page.locator(sel).first.is_visible()


def run_C1a(page):
    page.goto(URI["index.html"])
    # PopUpAppender практики 9 при первом сообщении открывает окно логов и
    # на мгновение перехватывает фокус; после его открытия автофокус поля
    # кода восстанавливается, поэтому даём загрузке отстояться.
    page.wait_for_timeout(1200)
    focus_id = page.evaluate("document.activeElement ? document.activeElement.id : ''")
    w(f"  автофокус при загрузке index.html: #{focus_id}")
    step("C1a", 1, "M", "решение войти по коду с клавиатуры")
    step("C1a", 2, "H", "рука на клавиатуре, поле уже в фокусе")
    step("C1a", 3, "K", "клавиша «1»", lambda: page.keyboard.type("1"))
    shot(page, "01-login-code.png")
    step("C1a", 4, "K", "Enter: отправка формы входа", lambda: page.keyboard.press("Enter"))
    page.wait_for_url("**/owner.html", timeout=5000)
    return verify("C1a", [
        ("поле кода в автофокусе (#access-code)", focus_id == "access-code"),
        ("открылся экран владельца (owner.html)", page.url.endswith("owner.html")),
    ])


def run_C1b(page):
    page.goto(URI["index.html"])
    page.wait_for_timeout(300)
    step("C1b", 1, "M", "решение войти по демо-карточке")
    step("C1b", 2, "P", "указатель на карточку «Владелец питомца»")
    step("C1b", 3, "B", "клик по демо-карточке", lambda: page.locator('[data-login-code="1"]').click())
    page.wait_for_url("**/owner.html", timeout=5000)
    return verify("C1b", [("открылся экран владельца (owner.html)", page.url.endswith("owner.html"))])


def run_C1c(page):
    page.goto(URI["index.html"])
    page.wait_for_timeout(300)
    step("C1c", 1, "M", "решение войти по коду с помощью мыши")
    step("C1c", 2, "P", "указатель на поле кода")
    step("C1c", 3, "B", "клик в поле «Код доступа»", lambda: page.locator("#access-code").click())
    step("C1c", 4, "H", "рука на клавиатуре")
    step("C1c", 5, "K", "клавиша «1»", lambda: page.keyboard.type("1"))
    step("C1c", 6, "K", "Enter: отправка формы", lambda: page.keyboard.press("Enter"))
    page.wait_for_url("**/owner.html", timeout=5000)
    return verify("C1c", [("открылся экран владельца (owner.html)", page.url.endswith("owner.html"))])


def run_C2(page):
    page.goto(URI["index.html"])
    page.wait_for_timeout(300)
    step("C2", 1, "P", "указатель на вкладку «Регистрация»")
    step("C2", 2, "B", "открыть вкладку «Регистрация»",
         lambda: page.locator('[data-auth-tab="register"]').click())
    step("C2", 3, "M", "осмотр формы: роль, имя, email, пароль, город, согласие")
    step("C2", 4, "P", "указатель на список «Роль»")
    step("C2", 5, "B", "открыть список ролей", lambda: page.locator("#reg-role").click())
    step("C2", 6, "P", "указатель на пункт «Владелец питомца»")
    step("C2", 7, "B", "выбрать роль «Владелец питомца»",
         lambda: page.select_option("#reg-role", "owner"))
    step("C2", 8, "P", "указатель на поле «Имя и фамилия»")
    step("C2", 9, "B", "клик в поле «Имя и фамилия»", lambda: page.locator("#reg-name").click())
    step("C2", 10, "H", "рука на клавиатуре")
    step("C2", 11, "M", "формулировка имени")
    step("C2", 12, "T13", "имя «Анна Фатихова» (13 символов)", lambda: page.keyboard.type("Анна Фатихова"))
    step("C2", 13, "K", "Tab к полю Email", lambda: page.keyboard.press("Tab"))
    step("C2", 14, "M", "формулировка адреса почты")
    step("C2", 15, "T12", "email «user@mail.ru» (12 символов)", lambda: page.keyboard.type("user@mail.ru"))
    step("C2", 16, "K", "Tab к полю «Пароль»", lambda: page.keyboard.press("Tab"))
    step("C2", 17, "M", "выбор пароля")
    step("C2", 18, "T8", "пароль из 8 символов", lambda: page.keyboard.type("demo2026"))
    step("C2", 19, "K", "Tab к полю «Город»", lambda: page.keyboard.press("Tab"))
    step("C2", 20, "M", "формулировка города")
    step("C2", 21, "T3", "город «Уфа» (3 символа)", lambda: page.keyboard.type("Уфа"))
    step("C2", 22, "H", "рука на мышь")
    step("C2", 23, "P", "указатель на чекбокс согласия")
    checked = [False]

    def agree():
        box = page.locator('#register-form input[type="checkbox"]')
        try:
            box.check(timeout=2000)
        except Exception:
            page.locator('#register-form label.check').click()
        checked[0] = box.is_checked()

    step("C2", 24, "B", "отметить чекбокс согласия", agree)
    shot(page, "02-register-form.png")
    step("C2", 25, "P", "указатель на кнопку «Создать аккаунт»")
    step("C2", 26, "B", "отправить форму регистрации",
         lambda: page.locator('#register-form button[type="submit"]').click())
    page.wait_for_timeout(400)
    confirm_email = page.locator("#confirm-email").inner_text()
    step("C2", 27, "M", f"осмотр панели подтверждения (код отправлен на {confirm_email})")
    step("C2", 28, "T4", "код 1234 по четырём полям с автовводом", lambda: page.keyboard.type("1234"))
    shot(page, "03-confirm-panel.png")
    step("C2", 29, "K", "Enter: подтвердить email", lambda: page.keyboard.press("Enter"))
    page.wait_for_url("**/owner.html", timeout=5000)
    return verify("C2", [
        ("email на панели подтверждения: user@mail.ru", confirm_email == "user@mail.ru"),
        ("чекбокс согласия отмечен", checked[0]),
        ("email подтверждён, открыт экран владельца", page.url.endswith("owner.html")),
    ])


def run_C3a(page):
    page.goto(URI["owner.html"])
    page.wait_for_timeout(300)
    step("C3a", 1, "M", "осмотр каталога: цель «Выгул собаки» видна на первом экране")
    step("C3a", 2, "P", "указатель на карточку «Выгул собаки»")
    step("C3a", 3, "B", "клик «Заказать»",
         lambda: page.locator('#service-grid [data-order-service]').first.click())
    page.wait_for_timeout(400)
    return verify("C3a", [
        ("открылось окно заказа «Выгул собаки», 1 050 ₽", is_visible(page, "#order-modal")),
    ])


def run_C3b(page):
    page.goto(URI["owner.html"])
    page.wait_for_timeout(300)
    step("C3b", 1, "M", "цель не просматривается сразу: выбран поиск текстом")
    step("C3b", 2, "P", "указатель на поле поиска")
    step("C3b", 3, "B", "клик в поле «Поиск услуги»", lambda: page.locator("#service-search").click())
    step("C3b", 4, "H", "рука на клавиатуре")
    step("C3b", 5, "M", "формулировка запроса")
    step("C3b", 6, "T5", "запрос «выгул» (5 символов)", lambda: page.keyboard.type("выгул"))
    page.wait_for_timeout(400)
    counter = page.locator("#service-count").inner_text()
    step("C3b", 7, "H", "рука на мышь")
    step("C3b", 8, "P", "указатель на найденную карточку")
    step("C3b", 9, "B", "клик «Заказать» на найденной карточке",
         lambda: page.locator('#service-grid .service-card:not([hidden]) [data-order-service]').first.click())
    page.wait_for_timeout(400)
    return verify("C3b", [
        (f"фильтр сработал ({counter})", counter == "Показано 1 из 24 услуг"),
        ("открылось окно заказа", is_visible(page, "#order-modal")),
    ])


def run_C3c(page):
    page.goto(URI["owner.html"])
    page.wait_for_timeout(300)
    step("C3c", 1, "M", "выбран путь через фильтр категории")
    step("C3c", 2, "P", "указатель на список «Категория»")
    step("C3c", 3, "B", "открыть список категорий", lambda: page.locator("#service-category").click())
    step("C3c", 4, "P", "указатель на пункт «Выгул»")
    step("C3c", 5, "B", "выбрать категорию «Выгул»",
         lambda: page.select_option("#service-category", "walk"))
    page.wait_for_timeout(400)
    counter = page.locator("#service-count").inner_text()
    step("C3c", 6, "P", "указатель на карточку категории")
    step("C3c", 7, "B", "клик «Заказать» на карточке «Выгул собаки»",
         lambda: page.locator('#service-grid .service-card:not([hidden]) [data-order-service]').first.click())
    page.wait_for_timeout(400)
    return verify("C3c", [
        (f"фильтр сработал ({counter})", counter == "Показано 1 из 24 услуг"),
        ("открылось окно заказа", is_visible(page, "#order-modal")),
    ])


def run_C4a(page):
    page.goto(URI["owner.html"])
    page.wait_for_timeout(300)
    step("C4a", 1, "M", "осмотр каталога")
    step("C4a", 2, "P", "указатель на карточку «Выгул собаки»")
    step("C4a", 3, "B", "клик «Заказать»",
         lambda: page.locator('#service-grid [data-order-service]').first.click())
    page.wait_for_timeout(400)
    step("C4a", 4, "M", "осмотр окна: слот свободен, форма предзаполнена, итог 1 050 ₽")
    step("C4a", 5, "P", "указатель на «Перейти к оплате»")
    step("C4a", 6, "B", "клик «Перейти к оплате»", lambda: page.locator("#to-payment").click())
    page.wait_for_timeout(400)
    step("C4a", 7, "M", "осмотр платёжной формы: карта, сумма 1 050 ₽")
    step("C4a", 8, "P", "указатель на кнопку оплаты")
    step("C4a", 9, "B", "клик «Оплатить 1 050 ₽»", lambda: page.locator("#pay-submit").click())
    page.wait_for_timeout(600)
    card_text = page.locator("#orders-list .order-card").first.inner_text()
    status_text = page.locator("#status-message").inner_text()
    shot(page, "05-orders-paid.png")
    return verify("C4a", [
        ("раздел «Мои заказы» открыт (hash #orders)", "#orders" in page.url),
        ("в ленте появился заказ №132", "№132" in card_text),
        (f"статусная строка: {status_text[:60]}", "Оплата прошла" in status_text and "№132" in status_text),
    ])


def run_C4b(page):
    page.goto(URI["owner.html"])
    page.wait_for_timeout(300)
    step("C4b", 1, "M", "осмотр каталога")
    step("C4b", 2, "P", "указатель на карточку «Выгул собаки»")
    step("C4b", 3, "B", "клик «Заказать»",
         lambda: page.locator('#service-grid [data-order-service]').first.click())
    page.wait_for_timeout(400)
    step("C4b", 4, "M", "осмотр окна: адрес-плейсхолдер требует правки")
    step("C4b", 5, "P", "указатель на поле «Адрес»")
    step("C4b", 6, "B", "клик в поле «Адрес»", lambda: page.locator("#order-address").click())
    prep("C4b", "очистка поля: Ctrl+A, Delete (замена значения, вне цепочки)")
    page.keyboard.press("Control+a")
    page.keyboard.press("Delete")
    step("C4b", 7, "H", "рука на клавиатуре")
    step("C4b", 8, "M", "формулировка нового адреса")
    step("C4b", 9, "T21", "адрес «ул. Ленина, 15, кв. 5» (21 символ)",
         lambda: page.keyboard.type("ул. Ленина, 15, кв. 5"))
    page.wait_for_timeout(300)
    address = page.locator("#order-address").input_value()
    shot(page, "04-order-address.png")
    step("C4b", 10, "H", "рука на мышь")
    step("C4b", 11, "P", "указатель на «Перейти к оплате»")
    step("C4b", 12, "B", "клик «Перейти к оплате»", lambda: page.locator("#to-payment").click())
    page.wait_for_timeout(400)
    step("C4b", 13, "M", "осмотр платёжной формы")
    step("C4b", 14, "P", "указатель на кнопку оплаты")
    step("C4b", 15, "B", "клик «Оплатить 1 050 ₽»", lambda: page.locator("#pay-submit").click())
    page.wait_for_timeout(600)
    card_text = page.locator("#orders-list .order-card").first.inner_text()
    return verify("C4b", [
        ("в поле адреса записан «ул. Ленина, 15, кв. 5»", address == "ул. Ленина, 15, кв. 5"),
        ("раздел «Мои заказы» открыт", "#orders" in page.url),
        ("заказ №132 создан с новым адресом", "№132" in card_text and "кв. 5" in card_text),
    ])


def run_C5(page):
    page.goto(URI["owner.html"] + "#orders")
    page.wait_for_timeout(400)
    step("C5", 1, "M", "осмотр раздела «Мои заказы»: завершённый заказ №121")
    step("C5", 2, "P", "указатель на кнопку «Оставить отзыв»")
    step("C5", 3, "B", "клик «Оставить отзыв»",
         lambda: page.locator("[data-open-review]").first.click())
    page.wait_for_timeout(400)
    label = page.locator("#review-order-label").inner_text()
    step("C5", 4, "M", f"осмотр окна отзыва ({label})")
    step("C5", 5, "P", "указатель на поле «Комментарий»")
    step("C5", 6, "B", "клик в поле комментария", lambda: page.locator("#review-text").click())
    step("C5", 7, "H", "рука на клавиатуре")
    step("C5", 8, "M", "формулировка отзыва")
    step("C5", 9, "T11", "текст «Всё отлично» (11 символов)", lambda: page.keyboard.type("Всё отлично"))
    step("C5", 10, "H", "рука на мышь")
    step("C5", 11, "P", "указатель на «Отправить отзыв»")
    step("C5", 12, "B", "клик «Отправить отзыв»",
         lambda: page.locator('#review-form button[type="submit"]').click())
    page.wait_for_timeout(500)
    done = page.locator(".review-done").first.inner_text()
    shot(page, "06-review-sent.png")
    return verify("C5", [
        ("окно отзыва закрылось", not is_visible(page, "#review-modal")),
        (f"кнопка заменена меткой «{done.strip()}»", "Отзыв отправлен" in done),
    ])


def run_C6(page):
    page.goto(URI["executor.html"])
    page.wait_for_timeout(400)
    step("C6", 1, "M", "осмотр ленты: заказ №128 от Анны Ф., 1 000 ₽")
    step("C6", 2, "P", "указатель на кнопку «Принять» в карточке №128")
    step("C6", 3, "B", "клик «Принять»",
         lambda: page.locator('[data-accept-order="№128"]').first.click())
    page.wait_for_timeout(400)
    active_id = page.locator("[data-active-order-id]").first.inner_text()
    step("C6", 4, "M", f"осмотр блока «Активный заказ» (заказ {active_id})")
    step("C6", 5, "P", "указатель на «Отметить выполнение»")
    step("C6", 6, "B", "клик «Отметить выполнение»", lambda: page.locator("#complete-order").click())
    page.wait_for_timeout(400)
    badge = page.locator("#active-order-status").inner_text()
    button = page.locator("#complete-order").inner_text()
    shot(page, "07-executor-complete.png")
    return verify("C6", [
        ("кнопка «Принять» погасла, текст «Принят»",
         page.locator('[data-accept-order="№128"]').first.is_disabled()),
        (f"активный заказ: {active_id}", active_id.strip() == "№128"),
        (f"статус активного заказа: {badge}", badge == "Выполнен"),
        (f"кнопка выполнения: {button.strip()}", "Заказ выполнен" in button),
    ])


def run_C7(page):
    page.goto(URI["executor.html"])
    page.wait_for_timeout(400)
    step("C7", 1, "P", "указатель на пункт меню «Баланс»")
    step("C7", 2, "B", "клик пункта меню «Баланс»",
         lambda: page.locator('.side-nav a[data-view-link="balance"]').click())
    page.wait_for_timeout(400)
    balance_before = norm(page.locator("#balance-available").inner_text())
    step("C7", 3, "M", f"осмотр баланса ({balance_before}, минимум 500 ₽)")
    step("C7", 4, "P", "указатель на кнопку «Вывести средства»")
    step("C7", 5, "B", "клик «Вывести средства»",
         lambda: page.locator('[data-open="#payout-modal"]').first.click())
    page.wait_for_timeout(400)
    focus_id = page.evaluate("document.activeElement ? document.activeElement.id : ''")
    w(f"  фокус в модальном окне: #{focus_id}")
    step("C7", 6, "M", "осмотр окна: поле суммы в фокусе, правила выплат")
    focus_ok = focus_id == "payout-amount"
    if not focus_ok:
        w("  C7 проверка FAIL: фокус должен стоять в поле суммы, фактически: "
          + (f"#{focus_id}" if focus_id else "нет фокуса"))
    step("C7", 7, "H", "рука на клавиатуре")
    step("C7", 8, "M", "сумма на вывод")
    step("C7", 9, "T4", "сумма 1000 (4 цифры)", lambda: page.keyboard.type("1000"))
    step("C7", 10, "H", "рука на мышь")
    step("C7", 11, "P", "указатель на кнопку «Вывести»")
    step("C7", 12, "B", "клик «Вывести»",
         lambda: page.locator('#payout-form button[type="submit"]').click())
    page.wait_for_timeout(500)
    balance_after = norm(page.locator("#balance-available").inner_text())
    newest_row = norm(page.locator("#payout-history tr").first.inner_text())
    side_note = norm(page.locator("[data-side-balance]").inner_text())
    shot(page, "08-balance-payout.png")
    return verify("C7", [
        ("поле суммы получило фокус при открытии окна", focus_ok),
        (f"баланс после вывода: {balance_after}", "11 400" in balance_after),
        (f"новая строка в истории выплат: {newest_row.strip()[:50]}",
         "1 000" in newest_row and "В обработке" in newest_row),
        (f"боковая панель согласована: {side_note}", "11 400" in side_note),
    ])


def run_C8a(page):
    page.goto(URI["support.html"])
    page.wait_for_timeout(400)
    step("C8a", 1, "P", "указатель на строку спора T-339")
    step("C8a", 2, "B", "клик по строке T-339",
         lambda: page.locator('[data-case-id="T-339"]').click())
    page.wait_for_timeout(400)
    full_checked = page.locator('input[name="decision"][value="full"]').is_checked()
    step("C8a", 3, "M", f"осмотр карточки: радио «Полный возврат 1 050 ₽» отмечен ({full_checked})")
    step("C8a", 4, "P", "указатель на «Применить решение»")
    step("C8a", 5, "B", "клик «Применить решение»", lambda: page.locator("#case-apply").click())
    page.wait_for_timeout(400)
    case_status = page.locator("#case-status").inner_text()
    status_text = page.locator("#status-message").inner_text()
    return verify("C8a", [
        ("радио «Полный возврат» отмечено по умолчанию", full_checked),
        (f"статус обращения: {case_status}", case_status == "Закрыт"),
        (f"статусная строка: {status_text[:60]}", "полный возврат" in status_text),
    ])


def run_C8b(page):
    page.goto(URI["support.html"])
    page.wait_for_timeout(400)
    step("C8b", 1, "P", "указатель на строку спора T-339")
    step("C8b", 2, "B", "клик по строке T-339",
         lambda: page.locator('[data-case-id="T-339"]').click())
    page.wait_for_timeout(400)
    step("C8b", 3, "M", "осмотр карточки спора")
    step("C8b", 4, "P", "указатель на радио «Частичный возврат»")
    step("C8b", 5, "B", "выбрать «Частичный возврат»",
         lambda: page.locator(".decision-option").filter(has_text="Частичный возврат").first.click())
    page.wait_for_timeout(400)
    amount_enabled = page.locator("#case-amount").is_enabled()
    step("C8b", 6, "M", f"осмотр: поле суммы активно ({amount_enabled}), значение 1 050 ₽")
    step("C8b", 7, "P", "указатель на поле суммы")
    step("C8b", 8, "B", "клик в поле суммы", lambda: page.locator("#case-amount").click())
    step("C8b", 9, "H", "рука на клавиатуре")
    step("C8b", 10, "KK", "выделение значения: Ctrl+A (два нажатия клавиш)",
         lambda: page.keyboard.press("Control+a"))
    step("C8b", 11, "T3", "замена на 500 (3 цифры)", lambda: page.keyboard.type("500"))
    amount = page.locator("#case-amount").input_value()
    step("C8b", 12, "H", "рука на мышь")
    step("C8b", 13, "P", "указатель на «Применить решение»")
    step("C8b", 14, "B", "клик «Применить решение»", lambda: page.locator("#case-apply").click())
    page.wait_for_timeout(400)
    case_status = page.locator("#case-status").inner_text()
    status_text = page.locator("#status-message").inner_text()
    shot(page, "09-support-partial.png")
    return verify("C8b", [
        ("поле суммы активно после выбора «Частичный возврат»", amount_enabled),
        ("в поле суммы записано 500", amount == "500"),
        (f"статус обращения: {case_status}", case_status == "Закрыт"),
        (f"статусная строка: {status_text[:60]}", "частичный возврат" in status_text),
    ])


def run_C8c(page):
    page.goto(URI["support.html"])
    page.wait_for_timeout(400)
    step("C8c", 1, "P", "указатель на строку спора T-339")
    step("C8c", 2, "B", "клик по строке T-339",
         lambda: page.locator('[data-case-id="T-339"]').click())
    page.wait_for_timeout(400)
    step("C8c", 3, "M", "осмотр карточки спора")
    step("C8c", 4, "P", "указатель на радио «Отказ по обращению»")
    step("C8c", 5, "B", "выбрать «Отказ по обращению»",
         lambda: page.locator(".decision-option").filter(has_text="Отказ по обращению").first.click())
    page.wait_for_timeout(400)
    step("C8c", 6, "M", "осмотр: отказ требует обязательного комментария для сторон")
    step("C8c", 7, "P", "указатель на поле «Комментарий к решению»")
    step("C8c", 8, "B", "клик в поле комментария", lambda: page.locator("#case-comment").click())
    step("C8c", 9, "H", "рука на клавиатуре")
    step("C8c", 10, "M", "формулировка комментария")
    comment = "Отказ: нарушение условий"
    step("C8c", 11, "T24", f"комментарий «{comment}» ({len(comment)} символа)",
         lambda: page.keyboard.type(comment))
    step("C8c", 12, "H", "рука на мышь")
    step("C8c", 13, "P", "указатель на «Применить решение»")
    step("C8c", 14, "B", "клик «Применить решение»", lambda: page.locator("#case-apply").click())
    page.wait_for_timeout(400)
    case_status = page.locator("#case-status").inner_text()
    status_text = page.locator("#status-message").inner_text()
    return verify("C8c", [
        (f"длина комментария {len(comment)} символа (T(24))", len(comment) == 24),
        (f"статус обращения: {case_status}", case_status == "Закрыт"),
        (f"статусная строка: {status_text[:60]}", "отказ по обращению" in status_text),
    ])


def run_C9a(page):
    page.goto(URI["admin.html"] + "#verification")
    page.wait_for_timeout(400)
    name = page.locator("[data-verify-name]").first.inner_text()
    step("C9a", 1, "M", f"осмотр раздела «Верификация», заявка: {name}")
    step("C9a", 2, "P", "указатель на кнопку «Подтвердить»")
    step("C9a", 3, "B", "клик «Подтвердить»",
         lambda: page.locator("[data-verify-approve]").first.click())
    page.wait_for_timeout(400)
    status_text = page.locator(".verification-item [data-verify-status]").first.inner_text()
    shot(page, "10-admin-verify.png")
    return verify("C9a", [
        (f"заявка {name.strip()} получила статус «{status_text}»", status_text == "Верифицирован"),
    ])


def run_C9b(page):
    page.goto(URI["admin.html"] + "#verification")
    page.wait_for_timeout(400)
    step("C9b", 1, "M", "осмотр раздела «Верификация» и заявки")
    step("C9b", 2, "P", "указатель на кнопку «Отклонить»")
    step("C9b", 3, "B", "клик «Отклонить»",
         lambda: page.locator("[data-verify-reject]").first.click())
    page.wait_for_timeout(400)
    reject_name = page.locator("#reject-name").inner_text()
    focus_id = page.evaluate("document.activeElement ? document.activeElement.id : ''")
    step("C9b", 4, "M", f"осмотр окна причины ({reject_name}, фокус: #{focus_id})")
    step("C9b", 5, "P", "указатель на список причин")
    step("C9b", 6, "B", "выбрать причину «Неполный комплект документов»",
         lambda: page.select_option("#reject-reason", index=1))
    step("C9b", 7, "P", "указатель на кнопку окна")
    step("C9b", 8, "B", "клик «Отклонить заявку»",
         lambda: page.locator('#reject-form button[type="submit"]').click())
    page.wait_for_timeout(400)
    status_text = page.locator(".verification-item [data-verify-status]").first.inner_text()
    return verify("C9b", [
        ("окно причины оставило фокус на списке", focus_id == "reject-reason"),
        ("окно причины закрылось", not is_visible(page, "#reject-modal")),
        (f"заявка {reject_name} получила статус «{status_text}»", status_text == "Отклонён"),
    ])


def run_C10(page):
    page.goto(URI["admin.html"])
    page.wait_for_timeout(400)
    step("C10", 1, "M", "осмотр раздела справочников")
    step("C10", 2, "P", "указатель на «Добавить запись»")
    step("C10", 3, "B", "клик «Добавить запись»",
         lambda: page.locator('[data-open="#record-modal"]').click())
    page.wait_for_timeout(400)
    focus_id = page.evaluate("document.activeElement ? document.activeElement.id : ''")
    step("C10", 4, "M", f"осмотр окна записи (фокус: #{focus_id})")
    step("C10", 5, "P", "указатель на список «Категория»")
    step("C10", 6, "B", "открыть список категорий", lambda: page.locator("#record-category").click())
    step("C10", 7, "P", "указатель на пункт «Груминг»")
    step("C10", 8, "B", "выбрать категорию «Груминг»",
         lambda: page.select_option("#record-category", label="Груминг"))
    step("C10", 9, "H", "рука на клавиатуре")
    step("C10", 10, "M", "формулировка названия")
    prep("C10", "фокус в поле «Название услуги» кликом (вне цепочки)")
    page.locator("#record-name").click()
    step("C10", 11, "T7", "название «Шампунь» (7 символов)", lambda: page.keyboard.type("Шампунь"))
    step("C10", 12, "H", "рука на мышь")
    step("C10", 13, "P", "указатель на поле «Цена, ₽»")
    step("C10", 14, "B", "клик в поле цены", lambda: page.locator("#record-price").click())
    step("C10", 15, "H", "рука на клавиатуре")
    step("C10", 16, "M", "цена записи")
    step("C10", 17, "T3", "цена 700 (3 цифры)", lambda: page.keyboard.type("700"))
    step("C10", 18, "H", "рука на мышь")
    step("C10", 19, "P", "указатель на кнопку «Добавить»")
    step("C10", 20, "B", "клик «Добавить»",
         lambda: page.locator('#record-form button[type="submit"]').click())
    page.wait_for_timeout(400)
    row = page.locator("#services-tbody tr").first.inner_text()
    shot(page, "11-admin-catalog.png")
    return verify("C10", [
        ("модальное окно записи закрылось", not is_visible(page, "#record-modal")),
        ("фокус при открытии окна стоял в списке «Категория»", focus_id == "record-category"),
        (f"новая строка справочника: {row.strip()[:70]}",
         "Шампунь" in row and "700" in row),
    ])


RUNNERS = {
    "C1a": (URI["index.html"], run_C1a),
    "C1b": (URI["index.html"], run_C1b),
    "C1c": (URI["index.html"], run_C1c),
    "C2": (URI["index.html"], run_C2),
    "C3a": (URI["owner.html"], run_C3a),
    "C3b": (URI["owner.html"], run_C3b),
    "C3c": (URI["owner.html"], run_C3c),
    "C4a": (URI["owner.html"], run_C4a),
    "C4b": (URI["owner.html"], run_C4b),
    "C5": (URI["owner.html"] + "#orders", run_C5),
    "C6": (URI["executor.html"], run_C6),
    "C7": (URI["executor.html"], run_C7),
    "C8a": (URI["support.html"], run_C8a),
    "C8b": (URI["support.html"], run_C8b),
    "C8c": (URI["support.html"], run_C8c),
    "C9a": (URI["admin.html"] + "#verification", run_C9a),
    "C9b": (URI["admin.html"] + "#verification", run_C9b),
    "C10": (URI["admin.html"], run_C10),
}


def coverage_phase():
    w("Этап 1. Покрытие цепочек элементами интерфейса (статическая проверка HTML)")
    per_page = {}
    per_chain = {}
    for page_name, chain, needle, label in COVERAGE:
        html = (SITE / page_name).read_text(encoding="utf-8")
        found = needle in html
        per_page[page_name] = per_page.get(page_name, [0, 0])
        per_page[page_name][1] += 1
        per_chain.setdefault(chain, [0, 0])
        per_chain[chain][1] += 1
        if found:
            per_page[page_name][0] += 1
            per_chain[chain][0] += 1
        else:
            w(f"  НЕ НАЙДЕНО: {page_name}: {needle} ({label}, цепочка {chain})")
    w()
    w("  страница       элементов  найдено")
    for page_name in ("index.html", "owner.html", "executor.html", "support.html", "admin.html"):
        ok, total = per_page[page_name]
        w(f"  {page_name:<14} {total:>9}  {ok:>7}")
    ok_total = sum(v[0] for v in per_page.values())
    total_all = sum(v[1] for v in per_page.values())
    w(f"  {'итого':<14} {total_all:>9}  {ok_total:>7}")
    w()
    w("  по цепочкам:")
    for chain in RUN_ORDER:
        ok, total = per_chain.get(chain, [0, 0])
        state = "OK" if ok == total else "ПРОПУСК"
        w(f"  {chain:<4} элементов: {total:>2}, найдено: {ok:>2} [{state}]")
    return ok_total == total_all, per_page, per_chain


def main():
    w("Протокол реализации сценариев практики 10 (components -> actions)")
    w("Основа: цепочки GOMS/KLM практики 8 (C1a-C10, 18 цепочек), прототип PetCare практики 9 (website/).")
    w("Прогоны в headless Chrome (Playwright), экран пользователя не используется.")
    w()
    w("Доработки компонентов интерфейса, внесённые по итогам пробных прогонов")
    w("(копия прототипа в каталоге website/ практики 10):")
    w("  1. js/core.js, openModal: фокус модального окна ставится в первое поле формы")
    w("     (input/select/textarea); кнопка закрытия фокус больше не перехватывает.")
    w("     До доработки премиса практики 8 «окно оставляет фокус в поле» не выполнялась")
    w("     (C7: поле суммы; C9b: список причин; C10: список категорий).")
    w("  2. js/pages.js, оплата: номер заказа в статусной строке фиксируется до")
    w("     инкремента счётчика; прогон C4a выявил в строке №133 при созданном заказе №132.")
    w("  3. executor.html + js/pages.js: сумма в боковой панели «Доступно к выводу»")
    w("     обновляется вместе с карточкой баланса после вывода средств (прогон C7).")
    w()
    coverage_ok, per_page, per_chain = coverage_phase()
    w()
    w("Этап 2. Прогоны сценариев: оператор цепочки -> действие с элементом интерфейса")

    results = []
    console_errors = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for code in RUN_ORDER:
            url, fn = RUNNERS[code]
            w()
            w(f"[{code}] старт ({url.rsplit('/', 1)[-1]}); расчёт практики 8: {GOMS_TIME[code]:.2f} с")
            page = browser.new_page(viewport={"width": 1500, "height": 900})
            page_errors = []

            def on_pageerror(exc):
                page_errors.append(f"{exc.__class__.__name__}: {exc}")

            def on_console(msg):
                if msg.type == "error":
                    page_errors.append(f"console.error: {msg.text}")

            page.on("pageerror", on_pageerror)
            page.on("console", on_console)
            ok = False
            try:
                ok = fn(page)
            except Exception as exc:  # noqa: BLE001
                w(f"  {code} ИСКЛЮЧЕНИЕ: {exc.__class__.__name__}: {exc}")
            console_errors += len(page_errors)
            for err in page_errors:
                w(f"  {code} ошибка страницы: {err}")
            page.close()
            results.append((code, ok))
            w(f"[{code}] {'ВЫПОЛНЕНО' if ok else 'НЕ ВЫПОЛНЕНО'}"
              + (f" (расчёт практики 8: {GOMS_TIME[code]:.2f} с)" if ok else ""))
        browser.close()

    passed = sum(1 for _, ok in results if ok)
    w()
    w("Итоги")
    w(f"  цепочек выполнено: {passed} из {len(results)}")
    ok_total = sum(v[0] for v in per_page.values())
    total_all = sum(v[1] for v in per_page.values())
    w(f"  покрытие: {ok_total} из {total_all} элементов найдено в HTML")
    w(f"  строк шагов в протоколе (с подготовительными): {STATS['steps']}")
    w(f"  проверок конечных состояний пройдено: {STATS['checks_ok']} из {STATS['checks']}")
    w(f"  ошибок консоли и страниц: {console_errors}")
    shots = sorted(f.name for f in OUT.glob("*.png"))
    w(f"  скриншотов: {len(shots)} ({', '.join(shots)})")
    PROTOCOL.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    print(f"\nПротокол: {PROTOCOL}")
    return 0 if (passed == len(results) and coverage_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
