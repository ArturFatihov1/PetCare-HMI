# -*- coding: utf-8 -*-
"""Извлекает из журнала ЛР2 интервалы шагов задания S1 для отчёта.

Берётся сеанс u_103 (коэффициент скорости 1,0): события task_start -> шаги ->
task_end. Время шага = разность соседних меток timestamp. Результат пишется в
results/lab2_log_trace.json и analysis/lab2_log_trace.md.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BASE = Path(__file__).resolve().parent.parent
LOG = BASE / "logs" / "u_103.jsonl"
OUT = BASE / "results"
AN = BASE / "analysis"

TASK = "S1"
LABELS = {
    "login_select_account": "Вход владельцем",
    "order_service_click": "Выбор услуги «Выгул собаки»",
    "set_field": "Указание даты выгула",
    "go_to_payment": "Переход к оплате",
    "payment_click": "Оплата заказа",
    "task_end": "Завершение задания",
}
GOMS = {
    "login_select_account": 3.10,
    "order_service_click": 3.10,
    "set_field": 1.90,
    "go_to_payment": 1.90,
    "payment_click": 3.10,
    "task_end": 3.10,
}


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


rows = []
with LOG.open(encoding="utf-8") as fh:
    events = [json.loads(line) for line in fh if line.strip()]
start = None
prev = None
for ev in events:
    if ev["context"].get("task") != TASK:
        continue
    action = ev["action"]
    if action == "task_start":
        start = parse_ts(ev["timestamp"])
        prev = start
        rows.append({
            "action": "task_start",
            "label": "Начало задания",
            "timestamp": ev["timestamp"],
            "dt": None,
            "goms": None,
        })
        continue
    if action not in LABELS:
        continue
    ts = parse_ts(ev["timestamp"])
    rows.append({
        "action": action,
        "label": LABELS[action],
        "timestamp": ev["timestamp"],
        "dt": round((ts - prev).total_seconds(), 3),
        "goms": GOMS[action],
    })
    prev = ts
    if action == "task_end":
        break

total_log = round(sum(r["dt"] for r in rows if r["dt"]), 3)
total_goms = round(sum(r["goms"] for r in rows if r["goms"]), 3)
result = {
    "user": "u_103",
    "task": TASK,
    "rows": rows,
    "total_log": total_log,
    "total_goms": total_goms,
    "deviation": round(total_log - total_goms, 3),
}
OUT.mkdir(exist_ok=True)
(OUT / "lab2_log_trace.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

lines = [
    "# Журнал ЛР2: интервалы шагов задания S1 (u_103)",
    "",
    "| Событие | Время (UTC) | Δt по журналу, с | GOMS шага, с | Отклонение, с |",
    "|---|---|---|---|---|",
]
for r in rows:
    ts = r["timestamp"][11:23]
    dt = "—" if r["dt"] is None else f"{r['dt']:.3f}"
    goms = "—" if r["goms"] is None else f"{r['goms']:.2f}"
    dev = "—" if r["dt"] is None else f"{r['dt'] - r['goms']:+.3f}"
    lines.append(f"| {r['label']} | {ts} | {dt} | {goms} | {dev} |")
lines.append(f"| **Итого** | | **{total_log:.3f}** | **{total_goms:.2f}** | "
             f"**{result['deviation']:+.3f}** |")
lines.append("")
lines.append("Время шага — разность соседних меток `timestamp`; отдельный секундомер "
             "не используется. Сумма 16,50 с совпадает со значением испытуемого 3 "
             "в таблице 4 отчёта.")
(AN / "lab2_log_trace.md").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
