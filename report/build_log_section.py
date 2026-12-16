# -*- coding: utf-8 -*-
"""Добавляет в готовый docx раздел 7.1 с проверкой GOMS по журналам.

Скрипт не пересобирает документ с нуля, а вставляет новые абзацы, таблицы и
рисунки перед разделом «8. Рекомендации», поэтому существующее оформление и
восемь исходных рисунков сохраняются. Повторный запуск удаляет предыдущую
вставку и добавляет её заново.
"""
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

sys.stdout.reconfigure(encoding="utf-8")
BASE = Path(__file__).resolve().parent.parent
DOCX = next(BASE.joinpath("report").glob("*.docx"))
SHOTS = BASE / "screenshots"

doc = Document(str(DOCX))
body = doc.element.body


def p_text(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


def find_para(prefix):
    for par in doc.paragraphs:
        if p_text(par._p).lstrip().startswith(prefix):
            return par
    raise SystemExit(f"не найден абзац: {prefix}")


# --- идемпотентность: удалить прошлую вставку ------------------------------
start = None
end = None
for child in list(body.iterchildren()):
    if child.tag == qn("w:p"):
        text = "".join(t.text or "" for t in child.iter(qn("w:t"))).lstrip()
        if text.startswith("7.1."):
            start = child
        elif start is not None and text.startswith("8. Рекомендации"):
            end = child
            break
if start is not None and end is not None:
    cur = start
    while cur is not end:
        nxt = cur.getnext()
        body.remove(cur)
        cur = nxt
    print("удалена прошлая вставка 7.1")

ref = find_para("8. Рекомендации")._p


def add_body(text, space_before=None, space_after=None):
    par = doc.add_paragraph(style="ReportBody")
    par.paragraph_format.first_line_indent = Cm(1.25)
    if space_before is not None:
        par.paragraph_format.space_before = Pt(space_before)
    if space_after is not None:
        par.paragraph_format.space_after = Pt(space_after)
    par.add_run(text)
    ref.addprevious(par._p)
    return par


def add_heading(text):
    par = doc.add_paragraph(style="ReportH2")
    par.paragraph_format.space_before = Pt(12)
    par.paragraph_format.space_after = Pt(12)
    par.paragraph_format.keep_with_next = True
    run = par.add_run(text)
    run.bold = True
    ref.addprevious(par._p)
    return par


def add_caption(text):
    par = doc.add_paragraph(style="ReportBody")
    par.paragraph_format.first_line_indent = Cm(1.25)
    par.paragraph_format.keep_with_next = True
    par.add_run(text)
    ref.addprevious(par._p)
    return par


def add_bullet(text):
    par = doc.add_paragraph(style="ReportList")
    par.paragraph_format.left_indent = Cm(1.25)
    par.paragraph_format.first_line_indent = Cm(-0.5)
    par.add_run("• " + text)
    ref.addprevious(par._p)
    return par


def add_image(name, width_cm):
    path = SHOTS / name
    par = doc.add_paragraph(style="ReportTitle")
    par.paragraph_format.space_before = Pt(6)
    par.paragraph_format.space_after = Pt(0)
    par.add_run().add_picture(str(path), width=Cm(width_cm))
    ref.addprevious(par._p)
    return par


def add_figure(name, caption, width_cm):
    add_image(name, width_cm)
    cap = doc.add_paragraph(style="ReportTitle")
    cap.paragraph_format.space_before = Pt(0)
    cap.paragraph_format.space_after = Pt(8)
    cap.paragraph_format.keep_with_next = False
    cap.add_run(caption)
    ref.addprevious(cap._p)


def add_table(rows, widths, font_size=11, chain_col=None):
    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.style = doc.styles["aff0"]
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    for i, width in enumerate(widths):
        tbl.columns[i].width = Cm(width)
        for cell in tbl.columns[i].cells:
            cell.width = Cm(width)
    for r, values in enumerate(rows):
        tr_pr = tbl.rows[r]._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
        if r == 0:
            tr_pr.append(OxmlElement("w:tblHeader"))
        for c, value in enumerate(values):
            cell = tbl.cell(r, c)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            par = cell.paragraphs[0]
            par.style = doc.styles["ReportTable"]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.first_line_indent = Cm(0)
            run = par.add_run(str(value))
            run.font.name = "Times New Roman"
            run.font.size = Pt(font_size - (1 if chain_col == c else 0))
            run.bold = r == 0
    ref.addprevious(tbl._tbl)
    return tbl


# ------------------------------ текст раздела ------------------------------
add_heading("7.1. Проверка прогноза GOMS по журналу событий")

add_body(
    "Проверка выполнена по журналам двух прототипов. В журнале ЛР2 для задания 1 "
    "испытуемого 3 (logs/u_103.jsonl) времена шагов взяты как разности соседних меток "
    "timestamp: момент каждого события журнал фиксирует сам, отдельный секундомер не "
    "нужен. Второй источник — сайт практики 9 с включёнными js-Logger и log4javascript: "
    "на нём повторно пройдены девять атомарных сценариев практики 8, и каждое действие "
    "подтверждено сообщением журнала с меткой времени. Задержки между действиями "
    "задавались значениями операторов KLM (H = 0,4 с, M = 1,2 с, P = 1,1 с, B = 0,1 с, "
    "T = 0,28 с/символ), что соответствует темпу опытного пользователя."
)

add_caption("Таблица 6. Шаги задания 1 по журналу испытуемого 3, с")
add_table([
    ["Событие журнала", "Время (UTC)", "Δt по журналу", "GOMS шага", "Отклонение"],
    ["task_start S1", "11:22:40.067", "—", "—", "—"],
    ["login_select_account", "11:22:42.948", "2,881", "3,10", "−0,219"],
    ["order_service_click", "11:22:45.812", "2,864", "3,10", "−0,236"],
    ["set_field order-date", "11:22:47.994", "2,182", "1,90", "+0,282"],
    ["go_to_payment", "11:22:49.940", "1,946", "1,90", "+0,046"],
    ["payment_click", "11:22:53.354", "3,414", "3,10", "+0,314"],
    ["task_end S1", "11:22:56.569", "3,215", "3,10", "+0,115"],
    ["Итого", "", "16,502", "16,20", "+0,302"],
], widths=[4.2, 3.0, 2.9, 2.8, 2.9])

add_body(
    "Сумма интервалов 16,50 с совпадает со значением испытуемого 3 в таблице 4. "
    "Панель журнала с выбранным заданием S4 показана на рисунке 9, выгрузки того же "
    "журнала в JSONL, CSV и PLAIN TEXT — на рисунках 10–12."
)

add_figure("20_lab2_widget_active.png",
           "Рисунок 9. Панель журнала с выбранным заданием S4 и 11 событиями", 16)
add_figure("21_lab2_log_jsonl.png",
           "Рисунок 10. Фрагмент журнала logs/u_103.jsonl с метками времени", 16)
add_figure("22_lab2_log_csv.png",
           "Рисунок 11. Выгрузка журнала в формате CSV", 16)
add_figure("23_lab2_log_txt.png",
           "Рисунок 12. Выгрузка журнала в формате PLAIN TEXT", 16)

add_body(
    "Интервалы шагов в этом прогоне задаются параметрами стенда: 3,1 и 1,9 с — это "
    "шаблоны H + M + P + C и M + P + C из testing/run_tests.py. Поэтому для "
    "сопоставления с прогнозом дополнительно использован сайт практики 9, где время "
    "шага определяется работой интерфейса и метками журнала."
)
add_body(
    "Сайт практики 9 фиксирует не только факт действия, но и его момент, поэтому "
    "прогноз практики 8 сопоставляется с метками журнала напрямую. Окно log4javascript "
    "показано на рисунке 13, сводный журнал сообщений — на рисунке 14."
)

add_figure("17_lab9_log_window.png",
           "Рисунок 13. Окно log4javascript с сообщениями повторного прогона", 12)
add_figure("18_lab9_console.png",
           "Рисунок 14. Сводный журнал сообщений девяти сценариев с метками времени", 15)

add_caption("Таблица 7. Прогноз практики 8 и время по журналу сайта практики 9, с")
add_table([
    ["Сценарий", "Цепочка практики 8", "GOMS", "Скорр. прогноз", "Журнал", "Δ"],
    ["C1a · вход по коду", "M H K K", "2,16", "1,76", "2,54", "+0,78"],
    ["C1b · вход по демо-карточке", "M P B", "2,40", "2,40", "3,03", "+0,63"],
    ["C3a · выбор услуги", "M P B", "2,40", "2,40", "2,95", "+0,55"],
    ["C4a · заказ и оплата", "M P B M P B M P B", "7,20", "7,20", "7,96", "+0,76"],
    ["C6 · принять и выполнить", "M P B M P B", "4,80", "4,80", "5,39", "+0,59"],
    ["C7 · вывод средств", "P B M P B M H M T(4) H P B", "9,12", "9,12", "9,95", "+0,83"],
    ["C8a · полный возврат", "P B M P B", "3,60", "3,60", "4,18", "+0,58"],
    ["C9a · подтвердить заявку", "M P B", "2,40", "2,40", "2,92", "+0,52"],
    ["C10 · добавить услугу", "M P B M P B P B H M T(7) H P B H M T(3) H P B",
     "16,40", "16,40", "17,46", "+1,06"],
    ["Итого", "", "50,48", "50,08", "56,38", "+6,30"],
], widths=[3.3, 4.9, 1.7, 2.2, 2.2, 1.7], font_size=10, chain_col=1)

add_body(
    "Последняя метка журнала совпала с остановкой секундомера perf_counter не хуже "
    "0,035 с во всех девяти сценариях, поэтому в таблице 7 приведено время из журнала. "
    "После правки C1a структура цепочек совпала во всех девяти сценариях."
)

add_caption("Таблица 8. Ход сценария C6 по журналу, с")
add_table([
    ["№", "Действие", "Сообщение журнала", "t", "Δt", "Операторы", "Накладные"],
    ["1", "Загрузка executor.html", "Загружена страница executor.html", "0,055", "0,055", "—", "—"],
    ["2", "Открытие ленты заказов", "Открыт раздел: feed", "0,260", "0,205", "—", "—"],
    ["3", "M P B — «Принять» в карточке", "Заказ №128 принят исполнителем",
     "2,909", "2,649", "2,40", "+0,249"],
    ["4", "M P B — «Отметить выполнение»", "Заказ №128 отмечен как выполненный",
     "5,393", "2,484", "2,40", "+0,084"],
    ["", "Итого", "", "5,393", "", "4,80", "+0,593"],
], widths=[0.8, 4.0, 3.7, 1.3, 1.3, 2.45, 2.45], font_size=10)

add_body(
    "Цепочка C6 соответствует оптимальному пути: кнопка «Принять» стоит прямо в "
    "карточке ленты, второй клик — «Отметить выполнение», всего два клика. Путь через "
    "окно «Детали» добавляет третий клик: по операторам 7,20 с, по журналу 8,04 с, "
    "то есть на 2,65 с дороже прямого пути (5,39 с). Дубль кнопки «Принять» в карточке "
    "и в окне деталей оставляет в интерфейсе этот более дорогой путь."
)

add_body(
    "Проверка подтвердила структуру цепочек: после правки C1a все девять сценариев "
    "совпадают с прогнозом по составу операторов. Журнал даёт на 0,52–1,06 с больше "
    "прогноза в каждом сценарии, суммарно 56,38 с против 50,08 с (+12,6%); разница "
    "приходится на загрузку страницы, перерисовку и отклик DOM, которые KLM не "
    "учитывает, поскольку практика 8 принимает W = 0. На сайте практики 9 отклик "
    "интерфейса без операторов занимает 0,46–0,77 с, поэтому накладные распределены "
    "по всем шагам, а не сосредоточены в одном месте."
)

# --- правка рекомендации 3 и выводов --------------------------------------
rec = None
for par in doc.paragraphs:
    if p_text(par._p).lstrip().startswith("3.") and "дубль кнопки" in p_text(par._p):
        rec = par
        break
if rec is not None:
    for run in list(rec.runs):
        run._r.getparent().remove(run._r)
    rec.add_run(
        "3.\tУбрать дубль кнопки «Принять» (карточка ленты и окно деталей): путь через "
        "«Детали» требует третьего клика и стоит 8,04 с против 5,39 с у прямого пути."
    )

conclusion = (
    "Журнал ЛР2 подтверждает шаги задания 1: сумма интервалов 16,50 с совпадает с "
    "таблицей 4, последовательность событий соответствует сценарию. Повторный прогон "
    "девяти сценариев практики 8 на сайте с логированием дал 56,38 с против 50,08 с "
    "после правки C1a (+12,6%); расхождение объясняется накладными интерфейса, которые "
    "KLM не учитывает. Проверка выявила лишний H в C1a и уточнила описание C6: цепочка "
    "соответствует двум кликам, а путь через «Детали» добавляет третий и 2,65 с."
)
old_conclusion = None
for par in doc.paragraphs:
    if p_text(par._p).lstrip().startswith("Журнал ЛР2 подтверждает шаги задания 1"):
        old_conclusion = par
        break
if old_conclusion is not None:
    for run in list(old_conclusion.runs):
        run._r.getparent().remove(run._r)
    old_conclusion.add_run(conclusion)
else:
    last = doc.paragraphs[-1]
    par = doc.add_paragraph(style="ReportBody")
    par.paragraph_format.first_line_indent = Cm(1.25)
    par.add_run(conclusion)
    last._p.addnext(par._p)

doc.save(str(DOCX))
print("сохранено:", DOCX)
