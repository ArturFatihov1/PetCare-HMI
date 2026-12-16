# -*- coding: utf-8 -*-
"""KLM-расчёт сценариев для ПЗ_1 (GOMS). Значения операторов из методички:
K=0.28 с, B=0.1 с, P=1.1 с, H=0.4 с, S=0.4 с, M=1.2 с, T(n)=n*0.28."""
import io

K, P, H, M = 0.28, 1.1, 0.4, 1.2
B = 0.1
T = lambda n: round(n * K, 4)
ORDER = {"M": 0, "P": 1, "B": 2, "H": 3, "K": 4, "T": 5}
UNIT = {"M": M, "P": P, "B": B, "H": H, "K": K}

# Цепочки операторов: строка, где PB означает P+B, T(n) ввод n символов,
# KK означает K+K (Ctrl+A). Пробелы игнорируются.


def parse(spec):
    tokens = []
    for chunk in spec.split():
        if chunk == "PB":
            tokens.extend([("P", None), ("B", None)])
        elif chunk.startswith("T("):
            tokens.append(("T", int(chunk[2:-1])))
        elif chunk == "KK":
            tokens.extend([("K", None), ("K", None)])
        elif chunk in UNIT:
            tokens.append((chunk, None))
        else:
            raise ValueError(chunk)
    return tokens


SCENARIOS = [
    ("C1a. Вход по коду, рука на клавиатуре (поле в автофокусе)",
     "M K K"),
    ("C1b. Вход по демо-карточке (мышь)",
     "M P B"),
    ("C1c. Вход по коду мышью: клик в поле, цифра, Enter",
     "M P B H K K"),
    ("C2. Регистрация аккаунта и подтверждение email",
     "PB M PB PB PB H M T(13) K M T(12) K M T(8) K M T(3) H PB PB M T(4) K"),
    ("C3a. Выбор услуги глазами из стартового каталога",
     "M P B"),
    ("C3b. Поиск текстом «выгул»",
     "M PB H M T(5) H PB"),
    ("C3c. Фильтр категории (select)",
     "M PB PB PB"),
    ("C4a. Заказ и оплата на предзаполненных полях",
     "M PB M PB M PB"),
    ("C4b. Заказ с правкой адреса",
     "M PB M PB H M T(21) H PB M PB"),
    ("C5. Отзыв о завершённом заказе",
     "M PB M PB H M T(11) H PB"),
    ("C6. Принять заказ и отметить выполнение",
     "M PB M PB"),
    ("C7. Вывод средств",
     "PB M PB M H M T(4) H PB"),
    ("C8a. Спор: полный возврат (радио по умолчанию)",
     "PB M PB"),
    ("C8b. Спор: частичный возврат (сумма 500)",
     "PB M PB M PB H KK T(3) H PB"),
    ("C8c. Спор: отказ с обязательным комментарием (24 символа)",
     "PB M PB M PB H M T(24) H PB"),
    ("C9a. Верификация: подтвердить заявку",
     "M PB"),
    ("C9b. Верификация: отклонить заявку (причина из списка)",
     "M PB M PB PB PB"),
    ("C10. Добавить услугу в справочник",
     "M PB M PB PB PB H M T(7) H PB H M T(3) H PB"),
]

rows = []
with io.open("_klm_summary.txt", "w", encoding="utf-8") as f:
    for name, spec in SCENARIOS:
        tokens = parse(spec)
        agg = {}
        for op, n in tokens:
            key = (op, n)
            agg[key] = agg.get(key, 0) + 1
        entries = []
        total = 0.0
        for (op, n), cnt in agg.items():
            val = T(n) if op == "T" else cnt * UNIT[op]
            entries.append((ORDER[op], op, n, cnt, val))
            total += val
        entries.sort(key=lambda e: e[0])
        chain = " + ".join(
            (f"{cnt}x{op}" if op != "T" else f"1xT({n})") + f" {val:.2f}"
            for _, op, n, cnt, val in entries
        )
        total_r = round(total, 2)
        rows.append((name, total_r))
        f.write(f"{name} | {chain} | ИТОГО {total_r:.2f} с\n")
    lo, hi = min(rows, key=lambda r: r[1]), max(rows, key=lambda r: r[1])
    vals = dict()
    for name, t in rows:
        vals[name.split(".")[0]] = (name, t)
    f.write(f"\nМИНИМУМ {lo[0]} = {lo[1]:.2f} с\n"
            f"МАКСИМУМ {hi[0]} = {hi[1]:.2f} с\n"
            f"СРЕДНЕЕ = {sum(r[1] for r in rows) / len(rows):.2f} с\n"
            f"СТАТИСТИКА | цепочек {len(rows)} | короче 5 с: "
            f"{sum(1 for r in rows if r[1] < 5)}\n")
    compar = [
        ("Вход: демо-карточка против клавиатуры", "C1b", "C1a"),
        ("Вход: мышь против клавиатуры", "C1c", "C1a"),
        ("Выбор услуги: фильтр против выбора глазами", "C3c", "C3a"),
        ("Выбор услуги: поиск текстом против выбора глазами", "C3b", "C3a"),
        ("Заказ: правка адреса против предзаполненной формы", "C4b", "C4a"),
        ("Спор: частичный возврат против полного", "C8b", "C8a"),
        ("Спор: отказ против частичного возврата", "C8c", "C8b"),
        ("Верификация: отклонение против подтверждения", "C9b", "C9a"),
    ]
    for label, ka, kb in compar:
        a = vals[ka][1]
        b = vals[kb][1]
        f.write(f"СРАВНЕНИЕ {label} | {ka} {a:.2f} с против {kb} {b:.2f} с "
                f"разница {a - b:.2f} с\n")

    # Фрагменты C2: значения, которые попадут в таблицу отчета.
    frag = [
        ("Вкладка Регистрация", 0, 1, 1, 0, 0, 0),
        ("Осмотр формы", 1, 0, 0, 0, 0, 0),
        ("Роль через select", 0, 2, 2, 0, 0, 0),
        ("Поле имени и переход на клавиатуру", 0, 1, 1, 1, 0, 0),
        ("Имя 13 символов", 1, 0, 0, 0, 13, 0),
        ("Email 12 символов", 1, 0, 0, 0, 12, 1),
        ("Пароль 8 символов", 1, 0, 0, 0, 8, 1),
        ("Город 3 символа", 1, 0, 0, 0, 3, 1),
        ("Чекбокс согласия", 0, 1, 1, 1, 0, 0),
        ("Кнопка Создать аккаунт", 0, 1, 1, 0, 0, 0),
        ("Осмотр панели подтверждения", 1, 0, 0, 0, 0, 0),
        ("Код 4 цифры и Enter", 0, 0, 0, 0, 4, 1),
    ]
    fsum = 0.0
    for name, m4, p4, b4, h4, t_n, k4 in frag:
        v = m4 * M + p4 * P + b4 * B + h4 * H + (T(t_n) if t_n else 0.0) + k4 * K
        fsum += v
        f.write(f"ФРАГМЕНТ C2 {name} | M{m4} P{p4} B{b4} H{h4} T({t_n}) K{k4} | {v:.2f} с\n")
    if abs(fsum - vals["C2"][1]) > 0.01:
        raise SystemExit(f"Фрагменты C2 не сходятся: {fsum:.2f} != {vals['C2'][1]:.2f}")
    f.write(f"ПОДСУММА C2 наборы текста | T(13)+T(12)+T(8)+T(3)+T(4) | "
            f"{T(13) + T(12) + T(8) + T(3) + T(4):.2f} с\n"
            f"ПОДСУММА C2 прочее | {vals['C2'][1] - (T(13) + T(12) + T(8) + T(3) + T(4)):.2f} с\n")

for name, t in rows:
    print(f"{name} = {t:.2f} с")
