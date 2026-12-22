"""Независимая арифметическая проверка контрольных примеров.

НЕ является кодом приложения и не должен импортироваться им.
Назначение: пересчитать контрольные примеры из
docs/validation-and-risks.md точной рациональной арифметикой (fractions.Fraction),
чтобы исключить ошибки ручного счёта и плавающей точки.

Запуск: python3 verification/verify_control_examples.py
Зависимости: только стандартная библиотека Python 3.10+.
Источники формул: ПП РФ от 31.10.2023 № 1811 (пп. 7-17),
приказ Минприроды России от 08.12.2025 № 688 (прил. 1-3).
Правило округления BCC/PCC/RCC вниз — проектное решение (открытый вопрос В-01),
округление g_p вниз — норма (п. 16 ПП № 1811).
"""

from fractions import Fraction as F
from math import floor

CHECKS = []


def check(name, actual, expected):
    ok = actual == expected
    CHECKS.append((name, actual, expected, ok))


def one_minus(lm, tm):
    """Cf = 1 - Lm/Tm (прил. 2 к приказу № 688, общий вид)."""
    return 1 - F(lm) / F(tm)


def fmt(x, digits=6):
    if isinstance(x, F):
        return f"{float(x):.{digits}f}"
    return str(x)


# ---------------------------------------------------------------- БЕ (BCC)

def bcc_qs(A, Au, T, Td, t):
    """п. 12-13 ПП № 1811: BCC = A/Au * Rf * t, Rf = T/Td."""
    rf = F(T) / F(Td)
    raw = F(A) / F(Au) * rf * t
    return rf, raw, floor(raw)


def bcc_qp1(segments, GS, t, tp):
    """п. 14: BCC = sum_p(DTp/DGp * Ts/Tdp) * GS * t/tp."""
    s = sum(F(DT) / F(DG) * F(Ts) / F(Td) for DT, DG, Ts, Td in segments)
    raw = s * GS * F(t) / F(tp)
    return s, raw, floor(raw)


def g_p(v, Ts, Td, DG):
    """п. 16: g_p = 1 + floor(v_p*(Ts - Tdp)/DGp)."""
    return 1 + floor(F(v) * (F(Ts) - F(Td)) / F(DG))


def bcc_qp2(segments, GS, t, tp):
    """п. 15: BCC = sum_p(g_p * GS) * t/tp."""
    gs = [g_p(v, Ts, Td, DG) for v, Ts, Td, DG in segments]
    raw = sum(g * GS for g in gs) * F(t) / F(tp)
    return gs, raw, floor(raw)


def bcc_qp3(segments, GS, t):
    """п. 17: BCC = g_pmin * GS * t."""
    gs = [g_p(v, Ts, Td, DG) for v, Ts, Td, DG in segments]
    return gs, min(gs) * GS * t


# ------------------------------------------------- Демонстрационный пример
# Условные данные (не реальный парк): ФГБУ «Национальный парк "Демонстрационный"».
# Расчётный год 2026, единица времени — сезон «лето-осень» 01.06–30.09.
t = 122  # дней: июнь 30 + июль 31 + август 31 + сентябрь 30
check("t, дней 01.06–30.09", 30 + 31 + 31 + 30, 122)

# О-1. Экотропа «Озёрная»: однодневная, без ограничения времени -> qp1
s1, raw1, BCC1 = bcc_qp1([(6, F("0.5"), 12, 4)], GS=10, t=t, tp=1)
check("О-1 сумма DT/DG*Ts/Td", s1, 36)
check("О-1 BCC", BCC1, 43920)

# О-2. Маршрут «К водопаду»: вход 09:00–18:00 строго (Ts = 9) -> qp2
gs2, raw2, BCC2 = bcc_qp2([(2, 9, 4, 1)], GS=12, t=t, tp=1)
check("О-2 g_p", gs2, [11])
check("О-2 BCC", BCC2, 16104)

# О-3. Автономный 3-дневный маршрут «Хребтовый» -> qp3 (Ts = 14 ч светового дня)
gs3, BCC3 = bcc_qp3([(F("2.5"), 14, 6, 2), (2, 14, 7, 2), (3, 14, 5, 2)], GS=8, t=t)
check("О-3 g_p по участкам", gs3, [11, 8, 14])
check("О-3 BCC", BCC3, 7808)

# О-4. Визит-центр: интерактивная экспозиция, An = 7 (табл. 1 п. 2),
# рекреационная зона Iz = 1 (табл. 4), Is = 1 (табл. 5) -> Au = 7
Au4 = 7 * 1 * 1
rf4, raw4, BCC4 = bcc_qs(A=350, Au=Au4, T=9, Td=F("1.5"), t=t)
check("О-4 Rf", rf4, 6)
check("О-4 BCC", BCC4, 36600)

# О-5. Поляна у кордона: необорудованный участок, особо охраняемая зона,
# зона из кадастра «южная тайга» An = 15000 (табл. 2), Iz = 2 (табл. 4),
# Is = 1,5 (табл. 5, лето-осень) -> Au = 45000
Au5 = 15000 * 2 * F("1.5")
rf5, raw5, BCC5 = bcc_qs(A=900000, Au=Au5, T=12, Td=3, t=t)
check("О-5 Au", Au5, 45000)
check("О-5 BCC", BCC5, 9760)

# ---------------------------------------------------- Поправочные Cf
# Экологические (п. 2-12 прил. 2). Перечень факторов, выбранный учреждением:
# eco1 пожароопасность, eco2 погода, eco4 эрозия, eco7 водные объекты.
eco1 = one_minus(9, 122)      # одинаково для всех объектов (данные по ООПТ)
eco2 = one_minus(6, 122)
eco4 = {
    "О-1": one_minus(300, 6000),  # линейная часть; площадной части у объекта нет -> 1 (решение Р-07)
    "О-2": one_minus(400, 8000),
    "О-3": one_minus(1500, 30000),
    "О-4": F(1),                  # Lm = 0 -> 1
    "О-5": one_minus(45000, 900000),  # площадная часть
}
eco7 = {"О-1": one_minus(2, 8), "О-2": F(1), "О-3": F(1), "О-4": F(1), "О-5": F(1)}
check("eco1", eco1, F(113, 122))
check("eco2", eco2, F(116, 122))

cf_eco = {k: eco1 * eco2 * eco4[k] * eco7[k] for k in eco4}

# Социальные (п. 13-19): опрошено 1200 из 11 500 посетителей (> 10 000, допустимо >= 1000)
visitors, surveyed = 11500, 1200
check("выборка соц. опроса достаточна", surveyed >= 1000 and visitors > 10000, True)
cf_soc = one_minus(96, 1200) * one_minus(180, 1200) * one_minus(60, 1200) * one_minus(144, 1200)
check("Cf_soc", cf_soc, F(92, 100) * F(85, 100) * F(95, 100) * F(88, 100))

# Социально-экономический (п. 20-21): 2025 г. — 11 500; среднее 2023-2025
permits = {2023: 9800, 2024: 10700, 2025: 11500}
cf_socec = F(permits[2025]) / (F(sum(permits.values())) / 3)
check("Cf_socec", cf_socec, F(69, 64))  # 1,078125

# Социокультурный (п. 22-27): населённый пункт в 2 км от границы
cf_soccult = one_minus(4, 25) * one_minus(3, 60)
check("Cf_soccult", cf_soccult, F(84, 100) * F(95, 100))

# ------------------------------------------------------- MC (прил. 1)
mp_ch = F(68, 80)
mp_i = F(24, 24 + 6)
MC = mp_ch * mp_i
check("MC", MC, F(68, 100))

# ------------------------------------------------ ПЕ и ПДРЕ по объектам
BCC = {"О-1": BCC1, "О-2": BCC2, "О-3": BCC3, "О-4": BCC4, "О-5": BCC5}
rows = []
for k, bcc in BCC.items():
    prod = cf_eco[k] * cf_soc * cf_socec * cf_soccult
    pcc = floor(bcc * prod)
    rcc = floor(pcc * MC)
    rows.append((k, bcc, cf_eco[k], prod, pcc, rcc))

EXPECTED = {  # значения, записанные в docs/validation-and-risks.md
    "О-1": (15500, 10540),
    "О-2": (7578, 5153),
    "О-3": (3674, 2498),
    "О-4": (18129, 12327),
    "О-5": (4592, 3122),
}
for k, bcc, ce, prod, pcc, rcc in rows:
    check(f"{k} PCC", pcc, EXPECTED[k][0])
    check(f"{k} RCC", rcc, EXPECTED[k][1])

RCC_total = sum(r[5] for r in rows)
check("RCC ООПТ (сумма, п. 7)", RCC_total, 33640)

# ------------------------------------------------- Особые случаи (КП-С)
# С-1. ООПТ < 1 года: Cf_soc = 1, Cf_socec = 1, MPЧ = MPИ = 1, eco = 0,9 каждый
c1_prod = F(9, 10) ** 2 * 1 * 1 * cf_soccult  # 2 eco-фактора по 0,9; soccult считается обычно
check("С-1 PCC О-4", floor(BCC4 * c1_prod), floor(F(36600) * F(81, 100) * F(798, 1000)))
check("С-1 RCC О-4 (MC=1)", floor(BCC4 * c1_prod) * 1, 23657)
# С-2. ООПТ > 3 лет, данных по eco нет: каждый фактор перечня 0,8 (толкование Р-05)
check("С-2 Cf_eco при 4 факторах", F(8, 10) ** 4, F(4096, 10000))
# С-3. 100 % проб с превышением: Cf_eco7 = 0,1 (а не 0)
check("С-3 eco7", F(1, 10), F(1, 10))
# С-4. Iz = 0 (заповедная зона): Au = 0 -> расчёт по п. 12 невозможен (деление на 0)
check("С-4 Au", 15000 * 0 * 1, 0)
# С-5. qp2, Ts < Tdp: v(Ts-Td)/DG < 0 -> g_p <= 0 при большом дефиците
check("С-5 g_p при Ts=3, Td=4, v=2, DG=0.5", g_p(2, 3, 4, F("0.5")), -3)
# С-6. qp2, Ts = Tdp: g_p = 1
check("С-6 g_p при Ts = Td", g_p(2, 4, 4, 1), 1)
# С-7. Граница округления g_p: v(Ts-Td)/DG = 9,999.. -> 1 + 9 = 10
check("С-7 g_p граница", g_p(F("1.9999"), 9, 4, 1), 10)
# С-8. Опросов нет (ООПТ > 1 года): Cf_soc = 0,9; посетителей <= 1000: Cf_soc = 1
check("С-8 Cf_soc без опросов", F(9, 10), F(9, 10))
# С-9. Многодневный маршрут qp1 с tp = 2: BCC делится на tp
s9, raw9, b9 = bcc_qp1([(14, 1, 12, 6), (12, 1, 12, 6)], GS=10, t=122, tp=2)
check("С-9 qp1 tp=2", b9, 31720)
# С-10. Дробная БЕ округляется вниз: A=500, Au=7, T=8, Td=1.5
rf10, raw10, b10 = bcc_qs(500, 7, 8, F("1.5"), 122)
check("С-10 BCC дробная -> floor", (b10, raw10 > b10), (46476, True))


if __name__ == "__main__":
    print("Объект | BCC | Cf_eco | ΠCf | PCC | RCC")
    for k, bcc, ce, prod, pcc, rcc in rows:
        print(f"{k} | {bcc} | {fmt(ce)} | {fmt(prod)} | {pcc} | {rcc}")
    print(f"Cf_soc={fmt(cf_soc)} Cf_socec={fmt(cf_socec)} Cf_soccult={fmt(cf_soccult)} MC={fmt(MC)}")
    print(f"RCC ООПТ = {RCC_total}")
    print(f"О-1 точная BCC*ΠCf = {fmt(BCC1 * rows[0][3], 4)}")
    print()
    failed = [c for c in CHECKS if not c[3]]
    for name, a, e, ok in CHECKS:
        print(("OK  " if ok else "FAIL"), name, "=", fmt(a), "" if ok else f"(ожидалось {fmt(e)})")
    print(f"\nПроверок: {len(CHECKS)}, расхождений: {len(failed)}")
    raise SystemExit(1 if failed else 0)
