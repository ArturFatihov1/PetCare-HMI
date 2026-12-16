# -*- coding: utf-8 -*-
"""Практика 9: скриншоты логирования в headless Chrome (в фоне).

Подключается к headless-Chrome по CDP (порт 9777), открывает экран
владельца прототипа PetCare и прогоняет один сценарий со всеми
четырьмя уровнями js-Logger. Вес сценария выполняется в одном
документе, поэтому всплывающее окно log4javascript постоянно
аккумулирует события. В screenshots/ сохраняются:

  01-log4js-window.png  - отдельное окно логов log4javascript (PopUpAppender);
  02-console-all.png    - консоль DevTools со всеми уровнями сообщений;
  03-console-filter.png - консоль после снятия Info/Verbose
                          (остаются только Warnings и Errors).
"""
import json
import re
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

CDP = "http://127.0.0.1:9777"
OUT = Path(__file__).resolve().parent / "screenshots"
OUT.mkdir(exist_ok=True)

SKIP_02 = (OUT / "02-console-all.png").exists()
PHASE = "filter-only" if SKIP_02 else "all-then-filter"

owner_uri = (Path(__file__).resolve().parent / "website" / "owner.html").as_uri()


def list_targets():
    with urllib.request.urlopen(CDP + "/json/list", timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


def shot(page, name):
    path = OUT / name
    page.screenshot(path=str(path), full_page=False)
    print("saved:", path.name)


def devtools_url(target_id):
    host = "127.0.0.1:9777"
    return f"http://{host}/devtools/inspector.html?ws={host}/devtools/page/{target_id}"


def console_open(dev):
    tab = dev.locator('[role="tab"][aria-selected="true"]')
    if tab.count():
        text = tab.first.inner_text().strip()
        if "Console" in text or "Консоль" in text:
            return True
    return dev.locator(".console-view").count() > 0


def open_console(dev):
    for attempt in range(3):
        tab = dev.get_by_role("tab", name="Console")
        if tab.count() == 0:
            tab = dev.get_by_role("tab", name="Консоль")
        if tab.count():
            try:
                tab.first.click(timeout=2500)
                dev.wait_for_timeout(1000)
                if console_open(dev):
                    return True
            except Exception:
                pass
        try:
            dev.get_by_text("Console", exact=True).first.click(timeout=2500)
            dev.wait_for_timeout(1000)
            if console_open(dev):
                return True
        except Exception:
            pass
        try:
            dev.keyboard.press("Control+]")
            dev.wait_for_timeout(800)
            if console_open(dev):
                return True
        except Exception:
            pass
    return False


def keep_log(dev):
    """Включает «Keep log» и закрывает панель настроек консоли."""
    try:
        dsa = dev.get_by_text("Don't show again", exact=False)
        if dsa.count():
            dsa.first.click(timeout=2000)
            dev.wait_for_timeout(300)
            print("banner dismissed")

        gear = dev.locator('[aria-label="Console settings"], [aria-label="Настройки консоли"]')
        if gear.count() == 0:
            gear = dev.locator('button[title*="Console"], button[title*="консол"]')
        gear.first.click(timeout=4000)
        dev.wait_for_timeout(600)
        cb = dev.get_by_role("checkbox", name="Keep log")
        if cb.count() == 0:
            cb = dev.get_by_text("Keep log", exact=True)
        if cb.count():
            cb.first.click(timeout=3000)
            dev.wait_for_timeout(300)
            print("keep log clicked")
        dev.keyboard.press("Escape")
        dev.wait_for_timeout(400)
        pane = dev.locator(".console-settings-pane:not(.hidden), .console-settings-pane.visible")
        if pane.count():
            gear.first.click(timeout=3000)
            dev.wait_for_timeout(400)
            print("settings pane closed by gear toggle")
        print("settings pane hidden:", dev.locator(".console-settings-pane.hidden").count())
    except Exception as exc:
        print("keep log failed:", exc.__class__.__name__)
        try:
            dev.keyboard.press("Escape")
        except Exception:
            pass


def open_levels_menu(dev):
    btn = dev.get_by_text("All levels", exact=False)
    if btn.count() == 0:
        btn = dev.get_by_text("Default levels", exact=False)
    if btn.count() == 0:
        btn = dev.locator('button:has-text("levels")')
    btn.first.click(timeout=4000)
    dev.wait_for_timeout(700)


LEVELS_RE = re.compile(r"(All|Default|\d+) levels?", re.I)


def levels_button(dev):
    """Кнопка уровней консоли: «All levels» / «Default levels» / «N levels».
    Отличается от кнопки JavaScript-контекста («top»), у которой тоже есть
    класс .toolbar-has-dropdown."""
    btn = dev.get_by_role("button", name=LEVELS_RE)
    if btn.count() == 0:
        btn = dev.get_by_text("All levels", exact=False)
    if btn.count() == 0:
        btn = dev.get_by_text("Default levels", exact=False)
    return btn.first if btn.count() else None


def ensure_all_levels(dev):
    """Возвращает консоль к стандартному набору уровней (пункт Default)."""
    btn = levels_button(dev)
    if not btn:
        print("levels button не найдена")
        return
    label = btn.inner_text()
    if label.strip() in ("All levels", "Default levels"):
        print("levels: уже все включены (%s)" % label)
        return
    btn.click(timeout=4000)
    dev.wait_for_timeout(700)
    item = dev.get_by_text("Default", exact=True)
    if item.count():
        item.first.click(timeout=3000)
        dev.wait_for_timeout(600)
    dev.keyboard.press("Escape")
    dev.wait_for_timeout(300)
    btn = levels_button(dev)
    label = btn.inner_text() if btn else "?"
    print("levels after reset:", label)


def levels_off(dev, names):
    """Снимает галочки перечисленных уровней; меню открывается заново,
    так как выбор пункта в DevTools 156 закрывает меню."""
    for name in names:
        ok = False
        for _ in range(2):
            btn = levels_button(dev)
            if not btn:
                break
            btn.click(timeout=4000)
            dev.wait_for_timeout(700)
            item = dev.get_by_text(name, exact=True)
            if item.count():
                item.first.click(timeout=3000)
                dev.wait_for_timeout(600)
                ok = True
                break
        print("level %-8s: %s" % (name, "done" if ok else "FAIL"))
    dev.keyboard.press("Escape")
    dev.wait_for_timeout(400)
    btn = levels_button(dev)
    print("levels button now:", (btn.inner_text() if btn else "?"))


def main():
    print("targets:", [t.get("url", "")[:70] for t in list_targets()][:6])

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(CDP)
        ctx = browser.contexts[0]

        page = ctx.new_page()
        page.set_viewport_size({"width": 1500, "height": 900})

        for pg in list(ctx.pages):
            if pg is not page and pg.url == "about:blank":
                pg.close()
        with ctx.expect_page(timeout=8000) as watcher:
            page.goto(owner_uri)
        log_window = watcher.value
        page.wait_for_timeout(1000)
        print("popup:", log_window.url, "| url now:", page.url)

        site_target = None
        for t in list_targets():
            if t.get("type") == "page" and t.get("url", "").startswith("file://"):
                site_target = t["id"]
                break
        print("site target:", site_target)

        try:
            log_window.set_viewport_size({"width": 780, "height": 540})
        except Exception as exc:
            print("popup viewport:", exc.__class__.__name__)

        # ---- DevTools-консоль приаттачиваем ДО сценария ----
        dev = ctx.new_page()
        dev.set_viewport_size({"width": 1500, "height": 900})
        dev.goto(devtools_url(site_target))
        dev.wait_for_timeout(6000)
        opened = open_console(dev)
        print("console opened:", opened)
        if not opened:
            shot(dev, "error-devtools.png")
            raise SystemExit("не открыли консоль DevTools")
        keep_log(dev)

        # вернуть консоль к стандартному набору уровней перед сценарием
        ensure_all_levels(dev)

        # ---- контрольные сообщения четырёх уровней из методички ----
        demo = (
            'logEvent("debug","Это обычное сообщение о каком-то событии, например для отладки");'
            'logEvent("info","Информационное сообщение, его можно привязать к разовому событию");'
            'logEvent("warn","А вот это уже серьёзно, тут логгер нас о чём-то предупреждает. '
            'Ничего критичного, но присмотреться стоит");'
            'logEvent("error","Ошибка — что-то в программе пошло не так");'
        )
        page.evaluate(demo)
        page.wait_for_timeout(600)

        # ---- сценарий владельца в одном документе ----
        page.keyboard.press("Home")
        page.locator("button[data-order-service]").first.click()
        page.wait_for_timeout(600)
        page.locator("#to-payment").click()
        page.wait_for_timeout(600)
        page.locator("#simulate-payment-error").check()
        page.wait_for_timeout(300)
        page.locator("#pay-submit").click()
        page.wait_for_timeout(800)
        page.locator("#simulate-payment-error").uncheck()
        page.wait_for_timeout(300)
        page.locator("#pay-submit").click()
        page.wait_for_timeout(1000)

        # ---- скриншот 2: консоль со всеми уровнями ----
        ensure_all_levels(dev)
        if SKIP_02:
            print("02 задан, пропускаю (filter-only)")
        else:
            page.keyboard.press("Home")
            dev.wait_for_timeout(600)
            shot(dev, "02-console-all.png")

        # ---- скриншот 3: только предупреждения и ошибки ----
        levels_off(dev, ("Verbose", "Info"))
        page.keyboard.press("Home")
        dev.wait_for_timeout(600)
        shot(dev, "03-console-filter.png")

        # ---- скриншот 1: окно log4javascript после сценария ----
        log_window.bring_to_front()
        log_window.wait_for_timeout(600)
        shot(log_window, "01-log4js-window.png")

        browser.close()


if __name__ == "__main__":
    main()
