# -*- coding: utf-8 -*-
"""ЛР3: расчет статистических оценок по результатам эксперимента.

Читает results/experiment.json и logs/u_*.jsonl, считает по каждому сценарию
среднее, дисперсию, СКО, t-критерий Стьюдента и доверительный интервал,
строит сводные таблицы и график.
"""
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

BASE = Path(__file__).resolve().parent.parent
RESULTS = BASE / "results"
LOGS = BASE / "logs"
SHOTS = BASE / "screenshots"
SHOTS.mkdir(exist_ok=True)

TASKS = {
    "S1": {"title": "Оформление и оплата заказа", "goms": 16.20},
    "S2": {"title": "Приём и выполнение заказа", "goms": 15.50},
    "S3": {"title": "Обработка обращения в поддержку", "goms": 27.86},
    "S4": {"title": "Справочник и верификация исполнителя", "goms": 24.38},
}

# (номер, действие-начало, object_id начала, действие-конец, object_id конца, GOMS, описание)
STEPS = {
    "S1": [
        (1, "task_start", None, "login_select_account", None, 3.10, "Вход по демо-аккаунту"),
        (2, "login_select_account", None, "order_service_click", None, 3.10, "Выбор услуги «Выгул собаки»"),
        (3, "order_service_click", None, "set_field", "order-date", 1.90, "Указание даты выгула"),
        (4, "set_field", "order-date", "go_to_payment", None, 1.90, "Переход к оплате"),
        (5, "go_to_payment", None, "payment_click", None, 3.10, "Оплата заказа"),
        (6, "payment_click", None, "task_end", None, 3.10, "Контроль заказа и завершение"),
    ],
    "S2": [
        (1, "task_start", None, "login_select_account", None, 3.10, "Вход по демо-аккаунту"),
        (2, "login_select_account", None, "open_order_details", None, 3.10, "Открытие деталей заказа №128"),
        (3, "open_order_details", None, "accept_order", None, 3.10, "Принятие заказа"),
        (4, "accept_order", None, "complete_order", None, 3.10, "Отметка выполнения"),
        (5, "complete_order", None, "task_end", None, 3.10, "Завершение задания"),
    ],
    "S3": [
        (1, "task_start", None, "login_select_account", None, 3.10, "Вход оператором поддержки"),
        (2, "login_select_account", None, "select_case", None, 3.10, "Выбор обращения T-339"),
        (3, "select_case", None, "set_field", "case-reply", 10.46, "Набор ответа клиенту (32 символа)"),
        (4, "set_field", "case-reply", "send_reply", None, 1.90, "Отправка ответа"),
        (5, "send_reply", None, "select_decision", None, 3.10, "Выбор решения «полный возврат»"),
        (6, "select_decision", None, "apply_decision", None, 3.10, "Применение решения"),
        (7, "apply_decision", None, "task_end", None, 3.10, "Завершение задания"),
    ],
    "S4": [
        (1, "task_start", None, "login_select_account", None, 3.10, "Вход администратором"),
        (2, "login_select_account", None, "open_modal", None, 1.90, "Открытие формы добавления записи"),
        (3, "open_modal", None, "set_field", "record-name", 5.14, "Ввод названия «Груминг кошек» (13 символов)"),
        (4, "set_field", "record-name", "set_field", "record-category", 1.90, "Выбор категории «Груминг»"),
        (5, "set_field", "record-category", "set_field", "record-price", 2.34, "Ввод цены 900"),
        (6, "set_field", "record-price", "record_submit", None, 1.90, "Сохранение записи"),
        (7, "record_submit", None, "open_view", "verification", 1.90, "Переход к разделу «Верификация»"),
        (8, "open_view", "verification", "approve_verification", None, 3.10, "Одобрение заявки «Петрова Анна»"),
        (9, "approve_verification", None, "task_end", None, 3.10, "Завершение задания"),
    ],
}


def load_events(user):
    path = LOGS / f"{user}.jsonl"
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def event_time(rows, action, obj=None):
    for row in rows:
        if row.get("action") != action:
            continue
        if obj and str(row.get("object_id")) != obj:
            continue
        return np.datetime64(row["timestamp"].replace("Z", ""))
    raise KeyError(f"{action}/{obj}")


def step_times(rows, scenario):
    scoped = [r for r in rows if (r.get("context") or {}).get("task") == scenario]
    result = []
    for num, start, start_obj, end, end_obj, goms, title in STEPS[scenario]:
        t0 = event_time(scoped, start, start_obj)
        t1 = event_time(scoped, end, end_obj)
        result.append((num, title, goms, float((t1 - t0) / np.timedelta64(1, "s"))))
    return result


def describe(values, mu0):
    x = np.asarray(values, dtype=float)
    n = len(x)
    mean = float(x.mean())
    var = float(x.var(ddof=1))
    sd = math.sqrt(var)
    se = sd / math.sqrt(n)
    t_obs = (mean - mu0) / se if se else 0.0
    df = n - 1
    t_crit = float(stats.t.ppf(0.975, df))
    p_value = float(2 * stats.t.sf(abs(t_obs), df))
    ci_low = mean - t_crit * se
    ci_high = mean + t_crit * se
    accepted = abs(t_obs) < t_crit
    return {
        "n": n, "mean": mean, "var": var, "sd": sd, "se": se,
        "t_obs": t_obs, "df": df, "t_crit": t_crit, "p": p_value,
        "ci_low": ci_low, "ci_high": ci_high, "accepted": accepted,
        "dev_s": mean - mu0, "dev_pct": (mean - mu0) / mu0 * 100,
    }


def main():
    payload = json.loads((RESULTS / "experiment.json").read_text(encoding="utf-8"))
    reports = payload["users"]

    durations = {task: [] for task in TASKS}
    totals = []
    rows_csv = []
    for report in reports:
        by_task = {item["task"]: float(item["duration_s"]) for item in report["summary"]}
        row = {"user": report["user"], "factor": report["factor"], "group": report["group"]}
        for task in TASKS:
            durations[task].append(by_task[task])
            row[task] = by_task[task]
        total = sum(by_task[t] for t in TASKS)
        totals.append(total)
        row["total"] = total
        rows_csv.append(row)

    summary = {task: describe(durations[task], TASKS[task]["goms"]) for task in TASKS}
    total_stats = describe(totals, sum(TASKS[t]["goms"] for t in TASKS))

    # Поэтапные средние по всем испытуемым.
    steps_out = []
    for task in TASKS:
        per_user = []
        for report in reports:
            rows = load_events(report["user"])
            per_user.append(step_times(rows, task))
        for idx, (num, title, goms, _) in enumerate(per_user[0]):
            values = [u[idx][3] for u in per_user]
            st = describe(values, goms)
            steps_out.append({
                "task": task, "step": num, "title": title, "goms": goms,
                "mean": st["mean"], "sd": st["sd"], "dev_s": st["dev_s"],
                "dev_pct": st["dev_pct"],
            })

    (RESULTS / "stats.json").write_text(json.dumps(
        {"scenarios": summary, "total": total_stats, "steps": steps_out},
        ensure_ascii=False, indent=2), encoding="utf-8")

    with (RESULTS / "durations.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=["user", "factor", "group", "S1", "S2", "S3", "S4", "total"])
        writer.writeheader()
        for row in rows_csv:
            writer.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()})

    with (RESULTS / "stats.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(["scenario", "n", "mean", "var", "sd", "t_obs", "t_crit", "p", "ci_low", "ci_high", "accepted"])
        for task, st in summary.items():
            writer.writerow([task, st["n"], f"{st['mean']:.3f}", f"{st['var']:.3f}", f"{st['sd']:.3f}",
                             f"{st['t_obs']:.4f}", f"{st['t_crit']:.3f}", f"{st['p']:.4f}",
                             f"{st['ci_low']:.3f}", f"{st['ci_high']:.3f}", st["accepted"]])
        st = total_stats
        writer.writerow(["Total", st["n"], f"{st['mean']:.3f}", f"{st['var']:.3f}", f"{st['sd']:.3f}",
                         f"{st['t_obs']:.4f}", f"{st['t_crit']:.3f}", f"{st['p']:.4f}",
                         f"{st['ci_low']:.3f}", f"{st['ci_high']:.3f}", st["accepted"]])

    # График: среднее с доверительным интервалом и оценка GOMS.
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman"],
        "font.size": 13,
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.8,
    })
    fig, ax = plt.subplots(figsize=(7.6, 4.1), dpi=300)
    labels = list(TASKS)
    x = np.arange(len(labels))
    means = [summary[t]["mean"] for t in labels]
    errs = np.array([(summary[t]["mean"] - summary[t]["ci_low"], summary[t]["ci_high"] - summary[t]["mean"])
                     for t in labels]).T
    bars = ax.bar(x - 0.18, means, width=0.34, color="#7ba7d7", edgecolor="#2f4f6f",
                  label="Среднее по эксперименту, 95 % доверительный интервал")
    ax.errorbar(x - 0.18, means, yerr=errs, fmt="none", ecolor="#1f3550", capsize=5, linewidth=1.2)
    ax.bar(x + 0.18, [TASKS[t]["goms"] for t in labels], width=0.34, color="#d9c27a",
           edgecolor="#6b5a20", label="Оценка GOMS")
    for xi, value, task in zip(x, means, labels):
        ax.text(xi - 0.21, value + 0.45, f"{value:.2f}", ha="right", va="bottom", fontsize=11)
        ax.text(xi + 0.21, TASKS[task]["goms"] + 0.45, f"{TASKS[task]['goms']:.2f}", ha="left", va="bottom", fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=12)
    ax.set_ylabel("Время выполнения, с", fontsize=13)
    ax.set_ylim(0, 35)
    ax.grid(axis="y", color="#dddddd", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", frameon=False, fontsize=11)
    fig.tight_layout()
    fig.savefig(SHOTS / "ci_chart.png")
    plt.close(fig)

    print("scenario      mean      s^2       s     t_obs   t_crit      p       95% CI          H0")
    for task, st in summary.items():
        print(f"{task:<9} {st['mean']:8.3f} {st['var']:8.3f} {st['sd']:7.3f} {st['t_obs']:8.4f} "
              f"{st['t_crit']:7.3f} {st['p']:7.4f}  [{st['ci_low']:6.2f}; {st['ci_high']:6.2f}]  "
              f"{'принята' if st['accepted'] else 'отвергнута'}")
    st = total_stats
    print(f"{'Total':<9} {st['mean']:8.3f} {st['var']:8.3f} {st['sd']:7.3f} {st['t_obs']:8.4f} "
          f"{st['t_crit']:7.3f} {st['p']:7.4f}  [{st['ci_low']:6.2f}; {st['ci_high']:6.2f}]  "
          f"{'принята' if st['accepted'] else 'отвергнута'}")
    print("steps:", len(steps_out), "saved")


if __name__ == "__main__":
    main()
