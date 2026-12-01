# -*- coding: utf-8 -*-
"""ЛР2: анализ лог-файлов тестирования прототипа PetCare.

Разбирает JSONL-логи, связывает события с шагами тестовых заданий,
сравнивает факт с оценками GOMS и формирует:
  - analysis/summary_table.csv — сводная таблица наблюдений (Таблица 1 методички);
  - analysis/steps_S1..S4.csv  — поэтапное время: GOMS против факта;
  - analysis/observations.md   — те же таблицы в Markdown для отчёта;
  - logs/petcare_log_sample.csv/.txt — образцы форматов CSV и PLAIN TEXT.
"""
import csv
import json
import math
import statistics
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
LOGS = BASE / "logs"
OUT = BASE / "analysis"
OUT.mkdir(exist_ok=True)

SCENARIOS = [
    {"id": "S1", "title": "Владелец: оформить заказ на выгул с онлайн-оплатой", "steps": [
        ("Вход владельцем (демо-аккаунт 1)", 3.10, [("login_select_account", "code_1")]),
        ("Выбор услуги «Выгул собаки» в каталоге", 3.10, [("order_service_click", None)]),
        ("Указание даты выгула (выбор из календаря)", 1.90, [("set_field", "order-date")]),
        ("Переход к оплате", 1.90, [("go_to_payment", None)]),
        ("Оплата заказа", 3.10, [("payment_submit", None)]),
        ("Контроль заказа в «Мои заказы» и завершение", 3.10, [("task_end", None)]),
    ]},
    {"id": "S2", "title": "Исполнитель: принять заказ и отметить выполнение", "steps": [
        ("Вход исполнителем (демо-аккаунт 2)", 3.10, [("login_select_account", "code_2")]),
        ("Открытие деталей заказа №128 из ленты", 3.10, [("open_order_details", None)]),
        ("Принятие заказа", 3.10, [("accept_order", None)]),
        ("Отметка выполнения заказа", 3.10, [("complete_order", None)]),
        ("Завершение задания", 3.10, [("task_end", None)]),
    ]},
    {"id": "S3", "title": "Поддержка: обработать обращение и зафиксировать решение", "steps": [
        ("Вход оператором поддержки (демо-аккаунт 3)", 3.10, [("login_select_account", "code_3")]),
        ("Выбор обращения T-339 в очереди", 3.10, [("select_case", "T-339")]),
        ("Набор ответа клиенту (32 символа)", 10.46, [("set_field", "case-reply")]),
        ("Отправка ответа", 1.90, [("send_reply", None)]),
        ("Выбор решения «полный возврат»", 3.10, [("select_decision", None)]),
        ("Применение решения", 3.10, [("apply_decision", None)]),
        ("Завершение задания", 3.10, [("task_end", None)]),
    ]},
    {"id": "S4", "title": "Администратор: запись в справочник и верификация", "steps": [
        ("Вход администратором (демо-аккаунт 4)", 3.10, [("login_select_account", "code_4")]),
        ("Открытие формы добавления записи", 1.90, [("open_modal", "#record-modal")]),
        ("Ввод названия «Груминг кошек» (13 символов)", 5.14, [("set_field", "record-name")]),
        ("Выбор категории «Груминг»", 1.90, [("set_field", "record-category")]),
        ("Ввод цены 900", 2.34, [("set_field", "record-price")]),
        ("Сохранение записи", 1.90, [("record_submit", None)]),
        ("Переход к разделу «Верификация»", 1.90, [("open_view", "verification")]),
        ("Одобрение заявки «Петрова Анна»", 3.10, [("approve_verification", None)]),
        ("Завершение задания", 3.10, [("task_end", None)]),
    ]},
]

USER_LABELS = {"u_101": "Испытуемый 1", "u_102": "Испытуемый 2", "u_103": "Испытуемый 3",
               "u_104": "Испытуемый 4", "u_105": "Испытуемый 5", "u_106": "Испытуемый 6"}


def load_events(paths):
    events = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    events.sort(key=lambda item: (item["timestamp"], item.get("action", "")))
    return events


def extract_runs(events):
    runs, open_runs = [], {}
    for event in events:
        task = (event.get("context") or {}).get("task")
        corr = (event.get("context") or {}).get("correlation_id", "")
        if event["action"] == "task_start" and task:
            key = (task, corr)
            open_runs[key] = {"task": task, "session": corr, "actor": event["actor_id"],
                              "start": event["timestamp"], "events": []}
        elif event["action"] == "task_end" and task and (task, corr) in open_runs:
            run = open_runs.pop((task, corr))
            run["end"] = event["timestamp"]
            run["events"].append(event)
            run["total"] = (ts(run["end"]) - ts(run["start"])).total_seconds()
            runs.append(run)
        elif task and (task, corr) in open_runs:
            open_runs[(task, corr)]["events"].append(event)
    return runs


def ts(value):
    from datetime import datetime
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def step_durations(run, scenario):
    """Время шага k = момент первого события шага k минус момент события шага k-1."""
    out, cursor = [], ts(run["start"])
    for name, goms, rules in scenario["steps"]:
        found = None
        for event in run["events"]:
            t = ts(event["timestamp"])
            if t < cursor:
                continue
            for action, obj in rules:
                if event["action"] == action and (obj is None or event.get("object_id") == obj):
                    found = t
                    break
            if found:
                break
        if found is not None:
            out.append((name, goms, (found - cursor).total_seconds()))
            cursor = found
        else:
            out.append((name, goms, None))
    return out


def ru(value, digits=2):
    return f"{value:.{digits}f}".replace(".", ",")


def main():
    files = sorted(LOGS.glob("u_*.jsonl"))
    events = load_events(files)
    runs = extract_runs(events)
    users = sorted({run["actor"] for run in runs})

    # --- сводная таблица наблюдений ---
    md = []
    md.append("## Таблица 1. Время выполнения сценариев, с\n")
    head = ["Сценарий"] + [USER_LABELS.get(u, u) for u in users] + ["Среднее", "GOMS"]
    md.append("| " + " | ".join(head) + " |")
    md.append("|" + "|".join(["---"] * len(head)) + "|")
    summary_rows = []
    for scenario in SCENARIOS:
        scoped = [run for run in runs if run["task"] == scenario["id"]]
        goms = sum(step[1] for step in scenario["steps"])
        cells, values = [], []
        for user in users:
            times = [run["total"] for run in scoped if run["actor"] == user]
            if times:
                mean = statistics.mean(times)
                values.append(mean)
                cells.append(ru(mean))
            else:
                cells.append("—")
        overall = statistics.mean(values) if values else None
        cells.append(ru(overall) if overall is not None else "—")
        cells.append(ru(goms))
        md.append("| " + " | ".join([f"{scenario['id']} · {scenario['title']}"] + cells) + " |")
        summary_rows.append([scenario["id"], scenario["title"]] + cells)

    with open(OUT / "summary_table.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Сценарий", "Описание"] + [USER_LABELS.get(u, u) for u in users] + ["Среднее, с", "GOMS, с"])
        writer.writerows(summary_rows)

    # --- поэтапные таблицы ---
    md.append("\n## Поэтапное время: GOMS против факта\n")
    for scenario in SCENARIOS:
        md.append(f"\n### {scenario['id']} · {scenario['title']}\n")
        md.append("| № | Шаг сценария | GOMS, с | Факт (среднее), с | Отклонение, с | Отклонение, % | Замеров |")
        md.append("|---|---|---|---|---|---|---|")
        rows = []
        for index, (name, goms, *rules) in enumerate(scenario["steps"], start=1):
            facts = []
            for run in [r for r in runs if r["task"] == scenario["id"]]:
                durations = step_durations(run, scenario)
                for step_name, step_goms, fact in durations:
                    if step_name == name and fact is not None:
                        facts.append(fact)
            mean = statistics.mean(facts) if facts else None
            dev = (mean - goms) if mean is not None else None
            dev_pct = (dev / goms * 100) if dev is not None else None
            md.append(f"| {index} | {name} | {ru(goms)} | "
                      f"{ru(mean) if mean is not None else '—'} | "
                      f"{('+' if dev and dev > 0 else '') + ru(dev) if dev is not None else '—'} | "
                      f"{('+' if dev_pct and dev_pct > 0 else '') + ru(dev_pct, 1) if dev_pct is not None else '—'} | "
                      f"{len(facts)}/{len([r for r in runs if r['task'] == scenario['id']])} |")
            rows.append([index, name, ru(goms),
                         ru(mean) if mean is not None else "",
                         ru(dev) if dev is not None else "",
                         ru(dev_pct, 1) if dev_pct is not None else "", f"{len(facts)}"])
        totals = [r["total"] for r in runs if r["task"] == scenario["id"]]
        goms_total = sum(step[1] for step in scenario["steps"])
        fact_mean = statistics.mean(totals)
        total_dev = fact_mean - goms_total
        md.append(f"| | **Итого** | **{ru(goms_total)}** | **{ru(fact_mean)}** | "
                  f"**{('+' if total_dev >= 0 else '') + ru(total_dev)}** | "
                  f"**{ru(total_dev / goms_total * 100, 1)}%** | **{len(totals)}** |")
        with open(OUT / f"steps_{scenario['id']}.csv", "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["№", "Шаг сценария", "GOMS, с", "Факт (среднее), с", "Отклонение, с", "Отклонение, %", "Замеров"])
            writer.writerows(rows)

    # --- статистика испытуемых ---
    md.append("\n## Статистика по испытуемым\n")
    md.append("| Испытуемый | Всего заданий | Суммарное время, с | Среднее по заданию, с |")
    md.append("|---|---|---|---|")
    for user in users:
        times = [run["total"] for run in runs if run["actor"] == user]
        md.append(f"| {USER_LABELS.get(user, user)} ({user}) | {len(times)} | {ru(sum(times))} | {ru(statistics.mean(times))} |")

    # --- сводка журнала и производные показатели ---
    checks_total = 0
    checks_ok = 0
    report_path = BASE / "results" / "test_report.json"
    if report_path.exists():
        data = json.loads(report_path.read_text(encoding="utf-8"))
        for user in data.get("users", []):
            for check in user.get("checks", []):
                checks_total += 1
                checks_ok += 1 if check.get("ok") else 0
    goms_sum = sum(sum(step[1] for step in scenario["steps"]) for scenario in SCENARIOS)
    fact_sum = sum(statistics.mean([r["total"] for r in runs if r["task"] == scenario["id"]]) for scenario in SCENARIOS)
    md.append("\n## Сводка журнала\n")
    md.append(f"Событий в лог-файлах: {len(events)}. Выполнено заданий: {len(runs)}. Испытуемых: {len(users)}. "
              f"Проверок соответствия: {checks_total}, пройдено: {checks_ok}.")
    md.append(f"Сумма теоретического времени четырёх сценариев: {ru(goms_sum)} с. "
              f"Сумма средних фактических времён: {ru(fact_sum)} с. "
              f"Среднее отклонение: +{ru(fact_sum - goms_sum)} с ({ru((fact_sum - goms_sum) / goms_sum * 100, 1)}%).")

    (OUT / "observations.md").write_text("\n".join(md), encoding="utf-8")

    # --- образцы форматов лог-файла ---
    sample_run = next(run for run in runs if run["task"] == "S1" and run["actor"] == "u_103")
    sample_events = [event for event in events
                     if (event.get("context") or {}).get("correlation_id") == sample_run["session"]]
    with open(LOGS / "petcare_log_sample.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "actor_id", "actor_role", "action", "object_type",
                         "object_id", "outcome", "changes", "context"])
        for event in sample_events:
            writer.writerow([
                event["timestamp"], event["actor_id"], event["actor_role"], event["action"],
                event["object_type"], event.get("object_id", ""), event.get("outcome", ""),
                json.dumps(event["changes"], ensure_ascii=False) if event.get("changes") else "",
                json.dumps(event.get("context") or {}, ensure_ascii=False),
            ])
    with open(LOGS / "petcare_log_sample.txt", "w", encoding="utf-8") as f:
        for event in sample_events:
            context = event.get("context") or {}
            parts = [event["timestamp"], f"actor={event['actor_id']}", f"role={event['actor_role']}",
                     f"action={event['action']}",
                     f"object={event['object_type']}:{event.get('object_id', '')}",
                     f"outcome={event.get('outcome', 'success')}"]
            if event.get("changes"):
                for key, value in event["changes"].items():
                    parts.append(f"change.{key}={json.dumps(value, ensure_ascii=False) if isinstance(value, dict) else value}")
            parts += [f"ip={context.get('ip', '')}", f"ua=\"{context.get('user_agent', '')}\"",
                      f"corr={context.get('correlation_id', '')}"]
            if context.get("task"):
                parts.append(f"task={context['task']}")
            f.write(" ".join(parts) + "\n\n")

    print(f"событий: {len(events)}; заданий: {len(runs)}; испытуемых: {len(users)}")
    for scenario in SCENARIOS:
        totals = [r["total"] for r in runs if r["task"] == scenario["id"]]
        goms = sum(s[1] for s in scenario["steps"])
        mean = statistics.mean(totals)
        sd = statistics.pstdev(totals)
        print(f"{scenario['id']}: GOMS={ru(goms)} факт={ru(mean)}±{ru(sd)} "
              f"(min={ru(min(totals))} max={ru(max(totals))}) отклонение={ru(mean - goms)} с")
    return 0


if __name__ == "__main__":
    sys.exit(main())
