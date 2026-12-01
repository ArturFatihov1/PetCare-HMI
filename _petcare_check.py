# -*- coding: utf-8 -*-
"""Практика 9: проверка данных прототипа PetCare и подключение логгера Python.

Строится по методичке ПЗ9: встроенный модуль logging, уровни отладки,
basicConfig(level=logging.DEBUG), вывод в файл и объединение потоков
(file_log + console_out). Режимы запуска задаются аргументом --mode:

  default  - без basicConfig: консоль показывает только warning и error;
  debug    - basicConfig(level=logging.DEBUG): консоль показывает все уровни;
  file     - basicConfig(level=logging.DEBUG, filename="petcare.log"): весь
             вывод уходит в файл, консоль остаётся пустой;
  both     - FileHandler + StreamHandler: вывод идёт и в файл, и в консоль.
"""
import argparse
import logging
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
SITE = BASE / "website"
LOG_FILE = "petcare.log"

# Демо-сообщения первых четырёх уровней из методички.
DEMO = [
    ("debug", "Это сообщение для отладки программы"),
    ("info", "Информационное сообщение"),
    ("warning", "Предупреждение — нужно проверить, всё ли в порядке"),
    ("error", "Ошибка! Что-то пошло не так"),
]

data = {
    "debug": lambda msg: logging.debug(msg),
    "info": lambda msg: logging.info(msg),
    "warning": lambda msg: logging.warning(msg),
    "error": lambda msg: logging.error(msg),
}


def setup_logs(mode):
    """Конфигурация логгера по одному из четырёх режимов методички."""
    fmt = logging.Formatter("%(levelname)s: %(message)s")
    if mode == "default":
        # Как в методичке: логгер по умолчанию выводит только уровни
        # warning и error, debug и info остаются за кадром.
        handler = logging.StreamHandler()
        handler.setFormatter(fmt)
        logging.basicConfig(handlers=(handler,))
    elif mode == "debug":
        logging.basicConfig(level=logging.DEBUG, format="%(levelname)s: %(message)s")
    elif mode == "file":
        logging.basicConfig(
            level=logging.DEBUG, format="%(levelname)s: %(message)s", filename=LOG_FILE
        )
    else:  # both
        file_log = logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8")
        file_log.setFormatter(fmt)
        console_out = logging.StreamHandler()
        console_out.setFormatter(fmt)
        logging.basicConfig(handlers=(file_log, console_out), level=logging.DEBUG)


def norm(text):
    """Неразрывные пробелы в разметке заменяются обычными для поиска."""
    return text.replace("\u00a0", " ")



def read(name):
    return (SITE / name).read_text(encoding="utf-8")


def check(name, text, *fragments, level="info"):
    """Поиск разметки по фрагментам; отсутствие фрагмента повышает уровень."""
    missing = [f for f in fragments if f not in text]
    if missing:
        data["error"]("Страница %s: не найдено %s" % (name, ", ".join(repr(x) for x in missing)))
        return 0
    data["info"]("Страница %s: найдено %s" % (name, ", ".join(repr(x) for x in fragments)))
    return 1


def count_calls(name, text):
    pattern = re.compile(r'logEvent\("(\w+)"')
    levels = {}
    for m in pattern.finditer(text):
        levels[m.group(1)] = levels.get(m.group(1), 0) + 1
    total = sum(levels.values())
    data["info"](
        "%s: точек логирования %d (debug=%d, info=%d, warn=%d, error=%d)"
        % (name, total, levels.get("debug", 0), levels.get("info", 0),
           levels.get("warn", 0), levels.get("error", 0))
    )
    return total


def mode_argument():
    parser = argparse.ArgumentParser(description="Проверка прототипа PetCare с логированием")
    parser.add_argument(
        "--mode", choices=("default", "debug", "file", "both"), default="debug",
        help="конфигурация логгера по методичке ПЗ9"
    )
    return parser.parse_args()


def main():
    mode = mode_argument().mode
    setup_logs(mode)

    for level, message in DEMO:
        data[level](message)

    index = read("index.html")
    owner = read("owner.html")
    executor = read("executor.html")
    support = read("support.html")
    admin = read("admin.html")
    js = SITE / "js"
    core = (js / "core.js").read_text(encoding="utf-8")
    pages = (js / "pages.js").read_text(encoding="utf-8")
    integration = (js / "logging.js").read_text(encoding="utf-8")

    ok = 0
    ok += check("index.html", norm(index), "js/logger.js", "js/log4javascript.js", "js/logging.js")
    ok += check("owner.html", norm(owner), "выгул", "груминг", "дрессировка", "ветпомощь")
    ok += check("executor.html", norm(executor), "12 400", "500")
    ok += check("support.html", norm(support), "T-339", "Полный возврат", "1 050")
    ok += check("admin.html", norm(admin), "журнал", "Подтвердить")
    ok += check(
        "js/logging.js", integration,
        "Logger.useDefaults()", "log4javascript.getLogger", "PopUpAppender",
    )

    total = count_calls("js/core.js", core) + count_calls("js/pages.js", pages)

    # Реальные предупреждения: статические счётчики в разметке прототипа.
    if "Показано 4 из 24" in norm(owner):
        data["warning"](
            "owner.html: счётчик каталога задан строкой «Показано 4 из 24», "
            "число карточек в разметке фиксировано (4), серверные услуги не подгружаются"
        )
    if "128" in admin and "журнал" in admin:
        data["warning"](
            "admin.html: журнал содержит 128 демо-событий из отчёта практики 7, "
            "на экране отображаются последние шесть строк таблицы"
        )
    if "Смоделировать отказ шлюза" in owner:
        data["warning"](
            "owner.html: платёжный сценарий зависит от чекбокса «Смоделировать отказ "
            "шлюза»; при его включении pages.js логирует ошибку уровня error"
        )

    data["info"]("Проверка завершена: %d из 6 групп успешно." % ok)

    return 0 if ok == 6 else 1


if __name__ == "__main__":
    sys.exit(main())
