# -*- coding: utf-8 -*-
"""Сборка файла данных и папки на отправку для ЛР4."""
import csv
import json
import shutil
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE = Path(__file__).resolve().parent.parent
RESULTS = BASE / "results"
REPORT = BASE / "report"
OUT = BASE / "Отправка_ЛР4"
OUT.mkdir(exist_ok=True)

HEAD_FILL = PatternFill("solid", fgColor="2F4F6F")
HEAD_FONT = Font(name="Times New Roman", size=12, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Times New Roman", size=12)
THIN = Side(style="thin", color="B0B0B0")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
GREEN = PatternFill("solid", fgColor="E2EFDA")
RED = PatternFill("solid", fgColor="FCE4E4")


def read_csv(name):
    with (RESULTS / name).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter=";"))


def style_sheet(ws, widths, freeze="A2", status_col=None):
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    for cell in ws[1]:
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.alignment = CENTER
        cell.border = BORDER
    ws.row_dimensions[1].height = 34
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = BODY_FONT
            cell.border = BORDER
            cell.alignment = WRAP
    if freeze:
        ws.freeze_panes = freeze
    ws.auto_filter.ref = ws.dimensions
    if status_col:
        for cell in ws[get_column_letter(status_col)][1:]:
            text = str(cell.value or "")
            if text == "соответствует":
                cell.fill = GREEN
            elif text == "не соответствует":
                cell.fill = RED
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def add_table(ws, headers, rows, widths, status_col=None, freeze="A2"):
    ws.append(headers)
    for row in rows:
        ws.append(row)
    style_sheet(ws, widths, freeze=freeze, status_col=status_col)


def main():
    metrics = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))
    attempts_payload = json.loads((RESULTS / "attempts.json").read_text(encoding="utf-8"))
    analytics = json.loads((RESULTS / "analytics_summary.json").read_text(encoding="utf-8"))

    wb = Workbook()

    # Титульный лист файла данных.
    ws = wb.active
    ws.title = "Титул"
    ws.sheet_view.showGridLines = False
    ws["A1"] = "Данные измерений UX-метрик интерфейса сервиса PetCare"
    ws["A1"].font = Font(name="Times New Roman", size=16, bold=True)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.merge_cells("A1:D1")
    ws.row_dimensions[1].height = 56
    info = [
        ("Лабораторная работа", "№4 «Измерение количественно измеримых UX-метрик»"),
        ("Дисциплина", "Проектирование человеко-машинного интерфейса"),
        ("Выполнил", "Фатихов А. Д., ст. гр. ИВТ-ПО-401Б"),
        ("Проверил", "к.т.н., к.ф.н. Насыров Р. В."),
        ("Период аналитики", "01.12.2026–07.12.2026"),
        ("Респонденты", "8 человек, 48 прохождений (32 первых, 24 повторных S1)"),
        ("Листы", "Сводка метрик, Прохождения, Анкеты, Профили, Аналитика 7 дней, Сводка аналитики"),
    ]
    row = 3
    for label, value in info:
        ws.cell(row=row, column=1, value=label).font = Font(name="Times New Roman", size=12, bold=True)
        cell = ws.cell(row=row, column=2, value=value)
        cell.font = BODY_FONT
        cell.alignment = WRAP
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=4)
        row += 2
    ws.column_dimensions["A"].width = 26
    for col in ("B", "C", "D"):
        ws.column_dimensions[col].width = 32

    # Сводная таблица метрик.
    ws = wb.create_sheet("Сводка метрик")
    rows = [[r["group"], r["metric"], r["formula"], r["data"], r["value"],
             r["benchmark"], r["status"], r["conclusion"]] for r in metrics["summary_rows"]]
    add_table(ws, ["Группа", "Метрика", "Формула", "Исходные данные", "Значение",
                   "Эталон", "Статус", "Вывод"], rows,
              [22, 24, 40, 20, 16, 18, 18, 42], status_col=7)

    # Сырые прохождения.
    ws = wb.create_sheet("Прохождения")
    rows = read_csv("raw_attempts.csv")
    add_table(ws, ["Респондент", "Сценарий", "Попытка", "Результат", "Время, с",
                   "Клики", "Ошибки", "Ложные клики", "Возвраты", "Помощь", "SEQ"],
              [[r["user"], r["scenario"], r["repeat"], r["outcome"], float(r["duration_s"]),
                r["clicks"], r["errors"], r["misclicks"], r["backtracks"], r["help"], r["seq"]]
               for r in rows],
              [12, 10, 9, 12, 10, 8, 8, 12, 10, 9, 7], freeze="A2")
    for row in ws.iter_rows(min_row=2, min_col=5, max_col=5):
        for cell in row:
            cell.number_format = "0.00"

    # Анкеты.
    ws = wb.create_sheet("Анкеты")
    rows = read_csv("questionnaire.csv")
    headers = list(rows[0].keys())
    numeric = {"SUS", "UMUX-LITE"}
    add_table(ws, headers, [[float(r[h]) if h in numeric else r[h] for h in headers] for r in rows],
              [11, 12] + [8] * 10 + [9, 8, 9, 11, 7, 7, 7], freeze="A2")
    for row in ws.iter_rows(min_row=2):
        for cell in row[12:]:
            if isinstance(cell.value, float):
                cell.number_format = "0.00"

    # Профили.
    ws = wb.create_sheet("Профили")
    rows = []
    for user in attempts_payload["users"]:
        first = [a for a in attempts_payload["attempts"]
                 if a["user"] == user["user"] and (a["task"] != "S1" or a.get("repeat") == 1)]
        rows.append([user["user"], user["experience"], user["factor"],
                     sum(a["errors"] for a in first), sum(a["misclicks"] for a in first),
                     sum(a["backtracks"] for a in first), sum(a["help"] for a in first),
                     round(user.get("wall_s", 0), 1)])
    add_table(ws, ["Респондент", "Опыт", "Коэффициент темпа", "Ошибки", "Ложные клики",
                   "Возвраты", "Помощь", "Длительность серии, с"], rows,
              [12, 14, 18, 10, 12, 10, 9, 20])

    # Аналитика по дням.
    ws = wb.create_sheet("Аналитика 7 дней")
    rows = read_csv("analytics_daily.csv")
    headers = list(rows[0].keys())
    add_table(ws, ["Дата", "Визиты", "Пользователи", "Новые", "Отказы", "Оплаты",
                   "Поиски", "Успешные поиски", "Без результатов", "Повторные заказы"],
              [[r[h] for h in headers] for r in rows],
              [12, 10, 14, 9, 9, 9, 9, 14, 15, 16])

    # Сводка аналитики.
    ws = wb.create_sheet("Сводка аналитики")
    behavior = [r for r in metrics["summary_rows"] if r["group"] == "Поведенческие"]
    add_table(ws, ["Метрика", "Исходные данные", "Значение", "Эталон", "Статус", "Вывод"],
              [[r["metric"], r["data"], r["value"], r["benchmark"], r["status"], r["conclusion"]]
               for r in behavior],
              [24, 20, 16, 20, 18, 40], status_col=5)
    ws.append([])
    ws.append(["Показатель", "Значение"])
    start = ws.max_row
    extra = [
        ("Период", f"{analytics['period']['start']}–{analytics['period']['end']}"),
        ("Визиты", analytics["visits"]),
        ("Пользователи без повторов", analytics["unique_users"]),
        ("Новые пользователи", analytics["new_users"]),
        ("Оплаченные заказы", analytics["paid_orders"]),
        ("Отказы", analytics["bounces"]),
        ("Поиски", analytics["searches"]),
        ("Когорта 01.12.2026, новых", analytics["retention_cohort"]["new_users"]),
        ("Вернулись на D1", analytics["retention_cohort"]["returned_d1"]),
        ("Вернулись на D7", analytics["retention_cohort"]["returned_d7"]),
    ]
    for label, value in extra:
        ws.append([label, value])
    for cell in ws[start]:
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.alignment = CENTER
        cell.border = BORDER
    for row in ws.iter_rows(min_row=start + 1, max_row=ws.max_row, max_col=2):
        for cell in row:
            cell.font = BODY_FONT
            cell.border = BORDER
            cell.alignment = WRAP
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 26

    xlsx = OUT / "Данные_ЛР4_Фатихов.xlsx"
    wb.save(xlsx)

    shutil.copy2(REPORT / "Отчёт_ЛР4_Фатихов.pdf", OUT / "Отчёт_ЛР4_Фатихов.pdf")
    shutil.copy2(REPORT / "Отчёт_ЛР4_Фатихов.docx", OUT / "Отчёт_ЛР4_Фатихов.docx")
    print("saved", xlsx)
    for item in sorted(OUT.iterdir()):
        print(item.name, item.stat().st_size)


if __name__ == "__main__":
    main()
