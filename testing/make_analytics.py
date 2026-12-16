# -*- coding: utf-8 -*-
"""ЛР4: генерация семидневного среза поведенческих метрик PetCare.

Данные имитируют выгрузку веб-аналитики за 01.12.2026-07.12.2026:
визиты, уникальные пользователи, отказы, целевые действия (оплаченные
заказы), поисковые сессии, повторные заказы. Для когорты 01.12.2026
отдельно рассчитаны возвраты на 1-й и 7-й день.

Результаты: results/analytics_daily.csv, results/retention.csv,
results/analytics_summary.json.
"""
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RESULTS = BASE / "results"
RESULTS.mkdir(exist_ok=True)

DAYS = [
    # дата, визиты, уникальные, новые, отказы, оплаченные заказы, поиски, успешные поиски, поиски без результатов, повторные заказы
    ("2026-12-01", 214, 161, 58, 78, 27, 45, 39, 3, 13),
    ("2026-12-02", 231, 174, 63, 82, 31, 48, 42, 3, 15),
    ("2026-12-03", 198, 149, 54, 71, 24, 40, 34, 4, 11),
    ("2026-12-04", 245, 184, 66, 88, 33, 52, 45, 4, 16),
    ("2026-12-05", 262, 197, 71, 92, 36, 55, 47, 4, 17),
    ("2026-12-06", 276, 208, 75, 96, 38, 58, 50, 3, 19),
    ("2026-12-07", 240, 180, 65, 84, 32, 50, 43, 3, 15),
]

# Когорта новых пользователей 01.12.2026.
COHORT_DATE = "2026-12-01"
COHORT_NEW = 58
COHORT_D1 = 16
COHORT_D7 = 8

# Целевые ориентиры продукта для ниши сервисных маркетплейсов.
TARGETS = {
    "conversion": (10.0, 15.0),
    "bounce": 40.0,
    "retention_d1": 25.0,
    "retention_d7": 12.0,
    "feature_adoption": 20.0,
    "search_success": 80.0,
    "zero_results": 10.0,
}


def pct(part, whole):
    return round(part / whole * 100, 2) if whole else 0.0


def main():
    with (RESULTS / "analytics_daily.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(["date", "visits", "unique_users", "new_users", "bounces",
                         "paid_orders", "searches", "search_success", "zero_results", "repeat_orders"])
        writer.writerows(DAYS)

    with (RESULTS / "retention.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(["cohort_date", "new_users", "returned_d1", "returned_d7"])
        writer.writerow([COHORT_DATE, COHORT_NEW, COHORT_D1, COHORT_D7])

    visits = sum(row[1] for row in DAYS)
    unique = sum(row[2] for row in DAYS)
    new_users = sum(row[3] for row in DAYS)
    bounces = sum(row[4] for row in DAYS)
    orders = sum(row[5] for row in DAYS)
    searches = sum(row[6] for row in DAYS)
    search_ok = sum(row[7] for row in DAYS)
    zero = sum(row[8] for row in DAYS)
    repeat_orders = sum(row[9] for row in DAYS)

    summary = {
        "period": {"start": DAYS[0][0], "end": DAYS[-1][0], "days": len(DAYS)},
        "visits": visits, "unique_users": unique, "new_users": new_users,
        "bounces": bounces, "paid_orders": orders,
        "searches": searches, "search_success": search_ok, "zero_results": zero,
        "repeat_orders": repeat_orders,
        "conversion_rate": pct(orders, visits),
        "bounce_rate": pct(bounces, visits),
        "retention_d1": pct(COHORT_D1, COHORT_NEW),
        "retention_d7": pct(COHORT_D7, COHORT_NEW),
        "feature_adoption": pct(orders, unique),
        "search_success_rate": pct(search_ok, searches),
        "zero_results_rate": pct(zero, searches),
        "retention_cohort": {"date": COHORT_DATE, "new_users": COHORT_NEW,
                             "returned_d1": COHORT_D1, "returned_d7": COHORT_D7},
        "targets": TARGETS,
    }
    (RESULTS / "analytics_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("За 7 дней:")
    print(f"  визиты={visits}, уникальные={unique}, новые={new_users}")
    print(f"  конверсия={summary['conversion_rate']} %, отказы={summary['bounce_rate']} %")
    print(f"  D1={summary['retention_d1']} %, D7={summary['retention_d7']} %")
    print(f"  feature adoption={summary['feature_adoption']} %")
    print(f"  успешные поиски={summary['search_success_rate']} %, без результатов={summary['zero_results_rate']} %")


if __name__ == "__main__":
    main()
