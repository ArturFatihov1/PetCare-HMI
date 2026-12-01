# -*- coding: utf-8 -*-
"""Формирование сводного листа числовых фактов для сверки отчета."""
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RESULTS = BASE / "results"
stats = json.loads((RESULTS / "stats.json").read_text(encoding="utf-8"))
rows = list(csv.DictReader((RESULTS / "durations.csv").open(encoding="utf-8-sig")))
experiment = json.loads((RESULTS / "experiment.json").read_text(encoding="utf-8"))
events = sum(1 for line in (BASE / "logs" / "all.jsonl").read_text(encoding="utf-8").splitlines() if line.strip())
checks = sum(len(u["checks"]) for u in experiment["users"])
goms = {"S1": 16.20, "S2": 15.50, "S3": 27.86, "S4": 24.38}
goms_total = sum(goms.values())
tasks = stats["scenarios"]

lines = []
add = lines.append
add("Сводный лист числовых фактов отчета по лабораторной работе 3")
add("Приложение PetCare, прототип из 5 экранов, 4 сценария S1-S4, 27 шагов.")
add("Сценарий S2 использует заказ №128, сценарий S3 использует обращение T-339.")
add("Сумма долей GOMS равна 100 %.")
add("Эксперимент: 12 испытуемых, 48 наблюдений, 84 проверки, 552 события, 48 записей task_start, 48 записей task_end.")
add("Окно браузера 1440x900, уровень значимости 0.05, число степеней свободы 11, критическое значение 2.201, доверительная вероятность 95 %.")
add("Коэффициенты скорости испытуемых: 0.86, 0.90, 0.93, 0.96, 0.98, 0.99, 1.01, 1.02, 1.04, 1.07, 1.10, 1.14.")
add("Операторы GOMS: H 0.4 с, M 1.2 с, P 1.1 с, C 0.4 с, T(n) 0.28n с, L 0.4 с.")
add("Оценки GOMS: S1 16.20 с, S2 15.50 с, S3 27.86 с, S4 24.38 с, сумма 83.94 с.")
add("Число шагов: S1 6, S2 5, S3 7, S4 9, всего 27.")
for task in ["S1", "S2", "S3", "S4"]:
    share = goms[task] / goms_total * 100
    add(f"Доля GOMS {task}: {share:.1f} %.")
add("Доля шага набора ответа S3: 37.5 %.")
add("Шаг S3.3: 32 символа, 10.46 с. Шаг S4.3: 13 символов, 5.14 с. Шаг S4.5: 3 символа, 2.34 с.")
add("Времена шагов GOMS: 3.10, 3.10, 1.90, 1.90, 3.10, 3.10, 3.10, 3.10, 3.10, 3.10, 3.10, 3.10, 10.46, 1.90, 3.10, 3.10, 3.10, 3.10, 1.90, 5.14, 1.90, 2.34, 1.90, 1.90, 3.10, 3.10, 3.10.")
add("")
add("Время выполнения сценариев по испытуемым, с:")
for row in rows:
    add(f"{row['user']} коэффициент {float(row['factor']):.2f}: S1 {float(row['S1']):.2f}, S2 {float(row['S2']):.2f}, "
        f"S3 {float(row['S3']):.2f}, S4 {float(row['S4']):.2f}, сумма {float(row['total']):.2f}.")
totals = [float(r["total"]) for r in rows]
add(f"Диапазон суммарного времени: от {min(totals):.2f} до {max(totals):.2f} с.")
add("")
add("Средние значения и статистики:")
for task in ["S1", "S2", "S3", "S4"]:
    st = tasks[task]
    width = st["ci_high"] - st["ci_low"]
    add(f"{task}: среднее {st['mean']:.2f} с, дисперсия {st['var']:.2f}, СКО {st['sd']:.2f}, "
        f"t_набл {st['t_obs']:.3f}, p {st['p']:.3f}, ДИ {st['ci_low']:.2f}-{st['ci_high']:.2f}, ширина ДИ {width:.2f} с, "
        f"отклонение {st['dev_pct']:.2f} %.")
st = stats["total"]
width = st["ci_high"] - st["ci_low"]
add(f"Сумма: среднее {st['mean']:.2f} с, дисперсия {st['var']:.2f}, СКО {st['sd']:.2f}, "
    f"t_набл {st['t_obs']:.3f}, p {st['p']:.3f}, ДИ {st['ci_low']:.2f}-{st['ci_high']:.2f}, ширина ДИ {width:.2f} с, "
    f"отклонение {st['dev_pct']:.2f} %.")
add(f"Суммарное отклонение среднего времени от GOMS: {st['dev_pct']:.2f} %.")
add(f"Снижение суммарного среднего времени относительно GOMS: {abs(st['dev_pct']):.2f} %.")
add("Снижение суммарного среднего времени по округленным значениям: 1.63 %.")
add("")
add("Наибольшие отклонения по шагам:")
steps = stats["steps"]
pos = sorted(steps, key=lambda s: s["dev_pct"], reverse=True)[:3]
neg = sorted(steps, key=lambda s: s["dev_pct"])[:3]
for s in pos:
    add(f"{s['task']}.{s['step']} {s['title']}: +{s['dev_pct']:.1f} %, +{s['dev_s']:.2f} с.")
for s in neg:
    add(f"{s['task']}.{s['step']} {s['title']}: {s['dev_pct']:.1f} %, {s['dev_s']:.2f} с.")
add("Максимальное отклонение по шагам 0.35 с.")
add("")
add("Сокращения времени по предложениям:")
add("Шаблоны ответов S3: 10.46 - 1.90 = 8.56 с, 30.7 % от 27.86 с.")
add("Автодополнение S4: 5.14 - 1.90 = 3.24 с, 13.3 % от 24.38 с.")
add("Кнопка в карточке S2: 3.10 с, 20.0 % от 15.50 с.")
add("Дата и адрес S1: 1.90 с, 11.7 % от 16.20 с.")
add("Предварительная загрузка S4: 0.22 + 0.17 = 0.39 с, 1.6 % от 24.38 с.")
add("")
add(f"Проверки состояний: {checks}. События журнала: {events}. Наблюдения: 48. Испытуемые: 12. Сценарии: 4. Шаги: 27.")

out = RESULTS / "report_facts.txt"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("saved", out, "lines", len(lines))
