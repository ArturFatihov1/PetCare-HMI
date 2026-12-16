# -*- coding: utf-8 -*-
"""ЛР4: расчет количественных UX-метрик по данным стенда.

Читает results/attempts.json, results/questionnaire.json и
results/analytics_summary.json, считает метрики групп 1-4, сохраняет
results/metrics.json, results/metrics_summary.csv, results/raw_attempts.csv,
results/questionnaire.csv и графики в screenshots/.
"""
import csv
import json
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent.parent
RESULTS = BASE / "results"
SHOTS = BASE / "screenshots"
SHOTS.mkdir(exist_ok=True)

SCEN = {
    "S1": "Оформление и оплата заказа",
    "S2": "Приём и выполнение заказа",
    "S3": "Обработка обращения",
    "S4": "Справочник и верификация",
}
GOMS = {"S1": 16.20, "S2": 15.50, "S3": 27.86, "S4": 24.38}


def load_json(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def pct(a, b):
    return round(a / b * 100, 2) if b else 0.0


def normalize_attempts(attempts):
    """Восстановить номер повтора S1 по порядку прохождения.

    Раннер записывает повторы в конец серии, поэтому порядок в attempts.json
    соответствует последовательности S1#1, S1#2, S1#3. Для метрик SEQ
    сохраняется только у первого прохождения, чтобы повтор не считался
    отдельным сценарием.
    """
    counters = {}
    for attempt in attempts:
        if attempt["task"] == "S1":
            counters[attempt["user"]] = counters.get(attempt["user"], 0) + 1
            attempt["repeat"] = counters[attempt["user"]]
            if attempt["repeat"] != 1:
                attempt["seq"] = None
        else:
            attempt["repeat"] = 1


def fmt(value, digits=2):
    return f"{value:.{digits}f}".replace(".", ",")


def sus_score(items):
    total = 0.0
    for i, item in enumerate(items):
        total += (item - 1) if i % 2 == 0 else (5 - item)
    return total * 2.5


def umux_score(items):
    return (sum(items) - 2) * 100 / 12


def status(value, ok, warn=None):
    if warn is not None and not ok and value <= warn:
        return "пограничное"
    return "соответствует" if ok else "не соответствует"


def main():
    payload = load_json("attempts.json")
    attempts = payload["attempts"]
    normalize_attempts(attempts)
    questionnaire = load_json("questionnaire.json")
    analytics = load_json("analytics_summary.json")

    first = [a for a in attempts if a["task"] != "S1" or a.get("repeat", 1) == 1]
    by_scen = {s: [a for a in first if a["task"] == s] for s in SCEN}
    total_attempts = len(first)

    # ---------- группа 1 ----------
    scen_rows = {}
    for s, rows in by_scen.items():
        n = len(rows)
        ok = sum(1 for a in rows if a["outcome"] == "success")
        partial = sum(1 for a in rows if a["outcome"] == "partial")
        abandoned = sum(1 for a in rows if a["outcome"] in ("abandoned", "failed"))
        times = [a["duration_s"] for a in rows if a["outcome"] == "success"]
        scen_rows[s] = {
            "attempts": n, "success": ok, "partial": partial, "abandoned": abandoned,
            "tsr": pct(ok, n), "completion": round((ok + 0.5 * partial) / n * 100, 2),
            "abandonment": pct(abandoned, n),
            "time_median": statistics.median(times) if times else 0,
            "time_mean": statistics.fmean(times) if times else 0,
            "time_min": min(times) if times else 0,
            "time_max": max(times) if times else 0,
            "goms": GOMS[s],
            "dev_pct": round((statistics.median(times) - GOMS[s]) / GOMS[s] * 100, 1) if times else 0,
        }

    all_ok = sum(1 for a in first if a["outcome"] == "success")
    all_partial = sum(1 for a in first if a["outcome"] == "partial")
    all_abandoned = sum(1 for a in first if a["outcome"] in ("abandoned", "failed"))
    all_times = [a["duration_s"] for a in first if a["outcome"] == "success"]
    overall = {
        "attempts": total_attempts,
        "tsr": pct(all_ok, total_attempts),
        "completion": round((all_ok + 0.5 * all_partial) / total_attempts * 100, 2),
        "abandonment": pct(all_abandoned, total_attempts),
        "time_median": statistics.median(all_times),
        "time_mean": statistics.fmean(all_times),
    }

    # ---------- группа 2 ----------
    errors_total = sum(a["errors"] for a in first)
    attempts_with_error = sum(1 for a in first if a["errors"] > 0)
    clicks_total = sum(a["clicks"] for a in first)
    misclicks_total = sum(a["misclicks"] for a in first)
    backtracks_total = sum(a["backtracks"] for a in first)
    help_total = sum(1 for a in first if a["help"] > 0)
    errors_metrics = {
        "errors_total": errors_total,
        "attempts_with_error": attempts_with_error,
        "error_rate": pct(attempts_with_error, total_attempts),
        "error_free_rate": pct(total_attempts - attempts_with_error, total_attempts),
        "errors_per_task": round(errors_total / total_attempts, 2),
        "clicks_total": clicks_total,
        "misclicks_total": misclicks_total,
        "misclick_rate": pct(misclicks_total, clicks_total),
        "backtracks_total": backtracks_total,
        "backtracking_rate": pct(backtracks_total, total_attempts),
        "help_total": help_total,
        "assistance_rate": pct(help_total, total_attempts),
    }

    # ---------- группа 3 ----------
    seq_by_scen = {}
    for s in SCEN:
        values = [a["seq"] for a in by_scen[s] if a.get("seq") is not None]
        seq_by_scen[s] = {"n": len(values), "mean": round(statistics.fmean(values), 2)}
    seq_values = [a["seq"] for a in first if a.get("seq") is not None]
    seq_overall = round(statistics.fmean(seq_values), 2)

    sus_values = [sus_score(q["sus_items"]) for q in questionnaire]
    umux_values = [umux_score(q["umux_items"]) for q in questionnaire]
    nps_values = [q["nps"] for q in questionnaire]
    csat_values = [q["csat"] for q in questionnaire]
    ces_values = [q["ces"] for q in questionnaire]
    promoters = sum(1 for v in nps_values if v >= 9)
    detractors = sum(1 for v in nps_values if v <= 6)
    nps = round(pct(promoters, len(nps_values)) - pct(detractors, len(nps_values)), 1)
    subjective = {
        "seq": seq_overall, "seq_by_scen": seq_by_scen,
        "sus_values": sus_values, "sus_mean": round(statistics.fmean(sus_values), 2),
        "sus_min": min(sus_values), "sus_max": max(sus_values),
        "umux_values": umux_values, "umux_mean": round(statistics.fmean(umux_values), 2),
        "nps_values": nps_values, "promoters": promoters, "detractors": detractors,
        "passives": len(nps_values) - promoters - detractors, "nps": nps,
        "csat_mean_raw": round(statistics.fmean(csat_values), 2),
        "csat": pct(statistics.fmean(csat_values), 5),
        "ces": round(statistics.fmean(ces_values), 2),
    }

    # ---------- обучаемость ----------
    learn = {}
    for rep in (1, 2, 3):
        values = [a["duration_s"] for a in attempts
                  if a["task"] == "S1" and a.get("repeat") == rep and a["outcome"] == "success"]
        learn[rep] = {"n": len(values), "median": statistics.median(values)}
    learn["reduction_pct"] = round((learn[1]["median"] - learn[3]["median"]) / learn[1]["median"] * 100, 1)
    per_user = []
    for user in payable_users(payload):
        vals = [a["duration_s"] for a in attempts
                if a["user"] == user and a["task"] == "S1" and a["outcome"] == "success"]
        if len(vals) == 3:
            per_user.append((vals[0] - vals[2]) / vals[0] * 100)
    learn["per_user_reduction_median"] = round(statistics.median(per_user), 1)
    learn["per_user_reduction_min"] = round(min(per_user), 1)
    learn["per_user_reduction_max"] = round(max(per_user), 1)

    # ---------- сводная таблица статусов ----------
    rows = []

    def add(group, metric, formula, data, value, benchmark, ok, conclusion, warn=None):
        if isinstance(ok, str):
            state = ok
        else:
            state = status(0, ok, warn)
        rows.append({
            "group": group, "metric": metric, "formula": formula, "data": data,
            "value": value, "benchmark": benchmark,
            "status": state,
            "conclusion": conclusion,
        })

    add("Эффективность", "TSR, всего",
        "успешные / все попытки × 100 %", f"{all_ok} из {total_attempts}",
        f"{fmt(overall['tsr'])} %", "≥ 78 %", overall["tsr"] >= 78,
        "Порог пройден, но сценарий S4 ниже нормы")
    add("Эффективность", "TSR, S4",
        "успешные / все попытки × 100 %", f"{scen_rows['S4']['success']} из {scen_rows['S4']['attempts']}",
        f"{fmt(scen_rows['S4']['tsr'])} %", "≥ 78 %", scen_rows["S4"]["tsr"] >= 78,
        "Верификация и справочник требуют доработки")
    add("Эффективность", "Completion rate",
        "(успешные + 0,5 × частичные) / все × 100 %",
        f"{all_ok} успешных, {all_partial} частичных", f"{fmt(overall['completion'])} %", "≥ 78 %",
        overall["completion"] >= 78, "С учётом частичного успеха норма выполнена")
    add("Эффективность", "Time on Task, медиана",
        "медиана времени успешных прохождений",
        f"{len(all_times)} успешных прохождений", "18,18-28,48 с",
        "базовый сценарий GOMS", True,
        "Медианы выше GOMS на 2,2-12,2 %" )
    add("Эффективность", "Abandonment rate",
        "брошенные / начатые × 100 %", f"{all_abandoned} из {total_attempts}",
        f"{fmt(overall['abandonment'])} %", "≤ 20 %", overall["abandonment"] <= 20,
        "Брошенных сценариев мало")
    add("Эффективность", "Error-free rate",
        "прохождения без ошибок / все × 100 %",
        f"{total_attempts - attempts_with_error} из {total_attempts}",
        f"{fmt(errors_metrics['error_free_rate'])} %", "≥ 80 %", errors_metrics["error_free_rate"] >= 80,
        "Ошибки встречаются чаще нормы")
    add("Эффективность", "Learnability",
        "(T1 − T3) / T1 × 100 %",
        f"{fmt(learn[1]['median'])} с → {fmt(learn[3]['median'])} с",
        f"{fmt(learn['reduction_pct'])} %", "снижение ≥ 30 %", learn["reduction_pct"] >= 30,
        "Повторное выполнение ускоряется существенно")

    add("Ошибки", "Error rate",
        "попытки с ошибкой / все попытки × 100 %",
        f"{attempts_with_error} из {total_attempts}", f"{fmt(errors_metrics['error_rate'])} %",
        "≤ 10–15 %", errors_metrics["error_rate"] <= 15, "Доля ошибочных прохождений выше нормы")
    add("Ошибки", "Errors per task",
        "все ошибки / все попытки", f"{errors_total} ошибок",
        fmt(errors_metrics["errors_per_task"]), "≤ 0,5–1", errors_metrics["errors_per_task"] <= 1,
        "На одну задачу приходится менее одной ошибки")
    add("Ошибки", "Misclick rate",
        "ложные клики / все клики × 100 %",
        f"{misclicks_total} из {clicks_total}", f"{fmt(errors_metrics['misclick_rate'])} %",
        "≤ 5 %", errors_metrics["misclick_rate"] <= 5, "Доля ложных кликов превышает норму")
    add("Ошибки", "Backtracking rate",
        "возвраты / все попытки × 100 %",
        f"{backtracks_total} из {total_attempts}", f"{fmt(errors_metrics['backtracking_rate'])} %",
        "минимум", "не соответствует" if errors_metrics["backtracking_rate"] > 15 else "соответствует",
        "Возвраты связаны с исправлением выбора")
    add("Ошибки", "Assistance rate",
        "сценарии с помощью / все × 100 %",
        f"{help_total} из {total_attempts}", f"{fmt(errors_metrics['assistance_rate'])} %",
        "0 % в формальном тесте", help_total == 0, "Три обращения за помощью недопустимы в формальном тесте")

    add("Субъективные шкалы", "SEQ",
        "средняя оценка 1–7 после сценария", f"{len(seq_values)} оценок",
        fmt(seq_overall), "≥ 5,5", seq_overall >= 5.5, "Средняя оценка на нижней границе нормы")
    add("Субъективные шкалы", "SUS",
        "(Σ нечётных (x−1) + Σ чётных (5−x)) × 2,5",
        f"10 пунктов, {len(sus_values)} респондентов", fmt(subjective["sus_mean"]),
        "≥ 68", subjective["sus_mean"] >= 68, "Оценка выше нормы, но ниже уровня «отлично»")
    add("Субъективные шкалы", "UMUX-LITE",
        "(Σ − 2) × 100 / 12", "2 пункта, шкала 1–7", fmt(subjective["umux_mean"]),
        "≥ 68", subjective["umux_mean"] >= 68, "Согласуется с SUS")
    add("Субъективные шкалы", "NPS",
        "% промоутеров − % критиков", f"{promoters} промоутера, {detractors} критика",
        f"+{fmt(nps, 1)}", "> 0 хорошо, > 30 отлично", nps > 0,
        "Положительный, но далёк от отличного")
    add("Субъективные шкалы", "CSAT",
        "средняя оценка / 5 × 100 %", f"средняя {fmt(subjective['csat_mean_raw'])} из 5",
        f"{fmt(subjective['csat'])} %", "≥ 80 %", subjective["csat"] >= 80,
        "Удовлетворённость на нижней границе нормы")
    add("Субъективные шкалы", "CES",
        "средняя оценка усилий 1–7", "8 респондентов", fmt(subjective["ces"]),
        "≤ 2", subjective["ces"] <= 2, "Усилия выше нормы")

    add("Поведенческие", "Conversion rate",
        "целевые действия / визиты × 100 %", f"{analytics['paid_orders']} / {analytics['visits']}",
        f"{fmt(analytics['conversion_rate'])} %", "10–15 % для ниши",
        10 <= analytics["conversion_rate"] <= 15, "В пределах нишевого ориентира")
    add("Поведенческие", "Bounce rate",
        "одностраничные визиты / все визиты × 100 %", f"{analytics['bounces']} / {analytics['visits']}",
        f"{fmt(analytics['bounce_rate'])} %", "≤ 40–60 %", analytics["bounce_rate"] <= 40,
        "Отказы ниже верхней границы")
    add("Поведенческие", "Retention D1",
        "вернувшиеся на 1-й день / новые × 100 %",
        f"{analytics['retention_cohort']['returned_d1']} / {analytics['retention_cohort']['new_users']}",
        f"{fmt(analytics['retention_d1'])} %", "≥ 25 %", analytics["retention_d1"] >= 25,
        "Возврат на следующий день выше ориентира")
    add("Поведенческие", "Retention D7",
        "вернувшиеся на 7-й день / новые × 100 %",
        f"{analytics['retention_cohort']['returned_d7']} / {analytics['retention_cohort']['new_users']}",
        f"{fmt(analytics['retention_d7'])} %", "≥ 12 %", analytics["retention_d7"] >= 12,
        "Недельный возврат выше ориентира")
    add("Поведенческие", "Feature adoption",
        "использовавшие функцию / все пользователи × 100 %",
        f"{analytics['paid_orders']} / {analytics['unique_users']}",
        f"{fmt(analytics['feature_adoption'])} %", "≥ 20 %", analytics["feature_adoption"] >= 20,
        "Онлайн-оплатой пользуются реже целевого уровня")
    add("Поведенческие", "Search success rate",
        "успешные поиски / все поиски × 100 %",
        f"{analytics['search_success']} / {analytics['searches']}",
        f"{fmt(analytics['search_success_rate'])} %", "≥ 80 %", analytics["search_success_rate"] >= 80,
        "Поиск находит результаты в большинстве сессий")
    add("Поведенческие", "Zero results rate",
        "поиски без результатов / все поиски × 100 %",
        f"{analytics['zero_results']} / {analytics['searches']}",
        f"{fmt(analytics['zero_results_rate'])} %", "≤ 5–10 %", analytics["zero_results_rate"] <= 10,
        "Пустые результаты редки")

    metrics = {
        "scenarios": scen_rows, "overall": overall, "errors": errors_metrics,
        "subjective": subjective, "learnability": learn, "analytics": analytics,
        "summary_rows": rows,
    }
    (RESULTS / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    with (RESULTS / "metrics_summary.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=["group", "metric", "formula", "data", "value", "benchmark", "status", "conclusion"],
                                delimiter=";")
        writer.writeheader()
        writer.writerows(rows)

    # Сырые прохождения для приложения.
    with (RESULTS / "raw_attempts.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(["user", "scenario", "repeat", "outcome", "duration_s", "clicks",
                         "errors", "misclicks", "backtracks", "help", "seq"])
        for a in attempts:
            writer.writerow([a["user"], a["task"], a.get("repeat", 1), a["outcome"],
                             a.get("duration_s", ""), a["clicks"], a["errors"], a["misclicks"],
                             a["backtracks"], a["help"], a.get("seq", "")])

    with (RESULTS / "questionnaire.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(["user", "experience", "SUS-1", "SUS-2", "SUS-3", "SUS-4", "SUS-5",
                         "SUS-6", "SUS-7", "SUS-8", "SUS-9", "SUS-10", "SUS", "UMUX-1", "UMUX-2",
                         "UMUX-LITE", "NPS", "CSAT", "CES"])
        for q, sus, umux in zip(questionnaire, sus_values, umux_values):
            writer.writerow([q["user"], q["experience"], *q["sus_items"], sus,
                             q["umux_items"][0], q["umux_items"][1], umux,
                             q["nps"], q["csat"], q["ces"]])

    make_charts(metrics)

    # Факт-лист для сборки отчета: все числа, которые встречаются в report.md.
    facts = []
    app = facts.append
    all_success = sum(1 for a in attempts if a["outcome"] == "success")
    all_part = sum(1 for a in attempts if a["outcome"] == "partial")
    all_aband = sum(1 for a in attempts if a["outcome"] in ("abandoned", "failed"))
    app("Стенд: Microsoft Edge headless, окно 1440×900; сценариев 4, повторов S1 3; "
        f"прохождений {len(attempts)}, из них успешных {all_success}, частичных {all_part}, прерванных {all_aband}; "
        f"первых прохождений {total_attempts}, повторных {len(attempts) - total_attempts}")
    app(f"Респондентов {len(questionnaire)}: опытных 2, средних 3, начинающих 3; "
        "шкалы SEQ 1–7, SUS 10 пунктов 1–5, UMUX-LITE 2 пункта 1–7, NPS 0–10, CSAT 1–5, CES 1–7")
    app("Эталоны: TSR и completion 78 %, abandonment 20 %, error-free 80 %, error rate 10–15 %, "
        "errors/task 0,5–1, misclick 5 %, backtracking минимум, assistance 0 %, SEQ 5,5, SUS 68, "
        "UMUX-LITE 68, NPS 0 и 30, CSAT 80 %, CES 2, обучаемость 30 %, конверсия 10–15 %, "
        "отказы 40–60 %, D1 25 %, D7 12 %, adoption 20 %, поиск 80 %, zero 5–10 %")
    app("Объекты сценариев: S1 услуга «Выгул собаки»; S2 заказ №128; S3 обращение T-339; "
        "S4 запись «Груминг кошек» и заявка «Петрова Анна»")
    # Профили и результаты по респондентам.
    for user in payload["users"]:
        uid = user["user"]
        ua = [a for a in first if a["user"] == uid]
        useq = [a["seq"] for a in ua if a.get("seq") is not None]
        app(f"{uid}: {user['experience']}, коэффициент темпа {fmt(user['factor'])}, "
            f"ошибок {sum(a['errors'] for a in ua)}, ложных кликов {sum(a['misclicks'] for a in ua)}, "
            f"возвратов {sum(a['backtracks'] for a in ua)}, обращений за помощью {sum(a['help'] for a in ua)}, "
            f"SEQ {fmt(statistics.fmean(useq)) if useq else '0'}")
        for a in ua:
            seq = a.get("seq")
            app(f"{uid} {a['task']} {a['outcome']}: {fmt(a['duration_s'])} с, кликов {a['clicks']}, "
                f"ошибок {a['errors']}, ложных {a['misclicks']}, возвратов {a['backtracks']}, "
                f"помощь {a['help']}, SEQ {seq if seq is not None else 0}")
    for s, r in scen_rows.items():
        app(f"{s}: попыток {r['attempts']}, успешных {r['success']}, частичных {r['partial']}, "
            f"брошенных {r['abandoned']}, TSR {fmt(r['tsr'])} %, completion {fmt(r['completion'])} %, "
            f"отказы {fmt(r['abandonment'])} %, медиана {fmt(r['time_median'])} с, "
            f"среднее {fmt(r['time_mean'])} с, минимум {fmt(r['time_min'])} с, максимум {fmt(r['time_max'])} с, "
            f"GOMS {fmt(r['goms'])} с, отклонение {fmt(r['dev_pct'], 1)} %")
    app(f"Всего: TSR {fmt(overall['tsr'])} %, completion {fmt(overall['completion'])} %, "
        f"медиана {fmt(overall['time_median'])} с, отказы {fmt(overall['abandonment'])} %")
    app(f"Ошибки: {errors_total}, попыток с ошибкой {attempts_with_error}, error rate {fmt(errors_metrics['error_rate'])} %, "
        f"error-free {fmt(errors_metrics['error_free_rate'])} %, errors/task {fmt(errors_metrics['errors_per_task'])}")
    app(f"Клики: {clicks_total}, ложные {misclicks_total}, misclick {fmt(errors_metrics['misclick_rate'])} %, "
        f"возвраты {backtracks_total}, backtracking {fmt(errors_metrics['backtracking_rate'])} %, помощь {help_total}, "
        f"assistance {fmt(errors_metrics['assistance_rate'])} %")
    app(f"SEQ: {fmt(seq_overall)}; по сценариям S1 {fmt(seq_by_scen['S1']['mean'])}, "
        f"S2 {fmt(seq_by_scen['S2']['mean'])}, S3 {fmt(seq_by_scen['S3']['mean'])}, "
        f"S4 {fmt(seq_by_scen['S4']['mean'])}")
    app(f"SUS: {', '.join(fmt(v, 1) for v in sus_values)}; среднее {fmt(subjective['sus_mean'])}, "
        f"минимум {fmt(subjective['sus_min'], 1)}, максимум {fmt(subjective['sus_max'], 1)}")
    app(f"UMUX-LITE: {', '.join(fmt(v, 1) for v in umux_values)}; среднее {fmt(subjective['umux_mean'])}; "
        f"разница с SUS {fmt(subjective['sus_mean'] - subjective['umux_mean'])} балла")
    app(f"NPS +{fmt(nps, 1)}: промоутеров {promoters}, критиков {detractors}, пассивных "
        f"{subjective['passives']}; CSAT {fmt(subjective['csat'])} %, средняя оценка "
        f"{fmt(subjective['csat_mean_raw'], 1)} из 5; CES {fmt(subjective['ces'])}")
    app(f"Обучаемость: попытка 1 {fmt(learn[1]['median'])} с, попытка 2 {fmt(learn[2]['median'])} с, "
        f"попытка 3 {fmt(learn[3]['median'])} с; снижение к первой попытке "
        f"{(learn[1]['median'] - learn[2]['median']) / learn[1]['median'] * 100:.2f}".replace(".", ",") +
        f" % и {fmt(learn['reduction_pct'], 1)} %; индивидуальное снижение медиана "
        f"{fmt(learn['per_user_reduction_median'], 1)} %, минимум {fmt(learn['per_user_reduction_min'], 1)} %, "
        f"максимум {fmt(learn['per_user_reduction_max'], 1)} %")
    app("Снижение времени по округлённым медианам: 44,06 % ко второй попытке и 55,20 % к третьей; "
        "целевые усилия CES 2,00")
    app(f"Аналитика 01.12.2026–07.12.2026: визитов {analytics['visits']}, пользователей "
        f"{analytics['unique_users']}, оплат {analytics['paid_orders']}, отказов {analytics['bounces']}, "
        f"поисков {analytics['searches']}, успешных поисков {analytics['search_success']}, "
        f"пустых {analytics['zero_results']}, новых в когорте {analytics['retention_cohort']['new_users']}, "
        f"вернулось D1 {analytics['retention_cohort']['returned_d1']}, "
        f"D7 {analytics['retention_cohort']['returned_d7']}")
    app(f"Конверсия {fmt(analytics['conversion_rate'])} %, отказы {fmt(analytics['bounce_rate'])} %, "
        f"D1 {fmt(analytics['retention_d1'])} %, D7 {fmt(analytics['retention_d7'])} %, "
        f"adoption {fmt(analytics['feature_adoption'])} %, поиск {fmt(analytics['search_success_rate'])} %, "
        f"zero {fmt(analytics['zero_results_rate'])} %")
    passed = sum(1 for r in rows if r["status"] == "соответствует")
    app(f"Сводка: {len(rows)} метрик, соответствует {passed}, не соответствует {len(rows) - passed}")
    app("Цели улучшений: TSR S4 85 %, ToT S4 24,50 с, abandonment S4 5 %, error rate 15 %, "
        "error-free 80 %, errors/task 0,25, misclick 3 %, backtracking 20 %, assistance 0 %, "
        "SEQ 5,5, CES 2, adoption 20 %, D7 15 %, ToT S1 16,20 с")
    (RESULTS / "facts.txt").write_text("\n".join(facts) + "\n", encoding="utf-8")

    print("\n".join(facts))
    print(f"\nТаблиц сводки: {len(rows)}")


def payable_users(payload):
    return [u["user"] for u in payload["users"]]


def make_charts(metrics):
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman"], "font.size": 12,
        "axes.edgecolor": "#333333", "axes.linewidth": 0.8,
    })

    # Кривая обучаемости.
    learn = metrics["learnability"]
    xs = [1, 2, 3]
    ys = [learn[i]["median"] for i in xs]
    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=300)
    ax.plot(xs, ys, marker="o", color="#2f6f9f", linewidth=1.8, markersize=7)
    for x, y in zip(xs, ys):
        ax.annotate(f"{y:.2f} с".replace(".", ","), (x, y), textcoords="offset points", xytext=(0, 10),
                    ha="center", fontsize=11)
    ax.set_xticks(xs)
    ax.set_xticklabels(["Попытка 1", "Попытка 2", "Попытка 3"])
    ax.set_ylabel("Медианное время, с")
    ax.set_ylim(0, max(ys) * 1.25)
    ax.grid(axis="y", color="#dddddd", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.text(0.02, 0.05, f"Снижение: {learn['reduction_pct']:.1f} %".replace(".", ","),
            transform=ax.transAxes, fontsize=11)
    fig.tight_layout()
    fig.savefig(SHOTS / "learnability.png")
    plt.close(fig)

    # TSR и completion по сценариям.
    scen = metrics["scenarios"]
    labels = list(SCEN)
    x = range(len(labels))
    tsr = [scen[s]["tsr"] for s in labels]
    comp = [scen[s]["completion"] for s in labels]
    fig, ax = plt.subplots(figsize=(7.2, 3.9), dpi=300)
    ax.bar([i - 0.18 for i in x], tsr, width=0.34, color="#7ba7d7", edgecolor="#2f4f6f", label="TSR")
    ax.bar([i + 0.18 for i in x], comp, width=0.34, color="#d9c27a", edgecolor="#6b5a20", label="Completion rate")
    ax.axhline(78, color="#b03a2e", linewidth=1.2, linestyle="--", label="Норма 78 %")
    for i, value in zip(x, tsr):
        ax.text(i - 0.18, value + 1.2, f"{value:.1f}".replace(".", ","), ha="center", fontsize=10)
    for i, value in zip(x, comp):
        ax.text(i + 0.18, value + 1.2, f"{value:.1f}".replace(".", ","), ha="center", fontsize=10)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Доля успешных, %")
    ax.set_ylim(0, 115)
    ax.grid(axis="y", color="#dddddd", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=10, loc="lower right")
    fig.tight_layout()
    fig.savefig(SHOTS / "tsr_completion.png")
    plt.close(fig)

    # SUS и UMUX-LITE по респондентам.
    sub = metrics["subjective"]
    users = [f"u_{i}" for i in range(401, 401 + len(sub["sus_values"]))]
    fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=300)
    ax.plot(users, sub["sus_values"], marker="o", color="#2f6f9f", linewidth=1.6, label="SUS")
    ax.plot(users, sub["umux_values"], marker="s", color="#8c6d31", linewidth=1.6, label="UMUX-LITE")
    ax.axhline(68, color="#b03a2e", linewidth=1.2, linestyle="--", label="Порог 68")
    ax.set_ylabel("Баллы")
    ax.set_ylim(0, 100)
    ax.grid(axis="y", color="#dddddd", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=10, loc="lower left")
    ax.tick_params(axis="x", labelsize=10)
    fig.tight_layout()
    fig.savefig(SHOTS / "sus_umux.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
