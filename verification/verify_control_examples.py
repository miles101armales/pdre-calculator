"""Независимая арифметическая проверка контрольных примеров.

НЕ является кодом приложения и не должен импортироваться им.
Назначение: пересчитать контрольные примеры из
docs/validation-and-risks.md точной рациональной арифметикой (fractions.Fraction),
чтобы исключить ошибки ручного счёта и плавающей точки.

Запуск: python3 verification/verify_control_examples.py
Зависимости: только стандартная библиотека Python 3.10+.
Источники формул: ПП РФ от 31.10.2023 № 1811 (пп. 7-17),
приказ Минприроды России от 08.12.2025 № 688 (прил. 1-3).
Правило округления BCC/PCC/RCC вниз — проектное решение MVP (В-01),
округление g_p вниз — норма (п. 16 ПП № 1811).

Дополнительно проверяется способ вычислений, принятый для ядра (ADR-04):
Decimal + ROUND_FLOOR с раздельным накоплением числителя и знаменателя.
Он должен давать тот же целый результат, что и точные дроби.
"""

import random
from datetime import date, timedelta
from decimal import ROUND_FLOOR, Context, Decimal as D, Inexact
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
# Расчётный год 2026, расчётный период 01.06–30.09: календарные лето и осень (Р-12),
# в табл. 5 у них общий столбец I_s.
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
# eco4 (п. 7): данные собираются по ООПТ — суммарно по всем линейным
# и всем площадным туристским объектам; одно значение для всех объектов.
lm4_lin = 300 + 400 + 1500          # О-1, О-2, О-3, м
tm4_lin = 6000 + 8000 + 30000
lm4_area = 0 + 90035                # О-4, О-5, м²
tm4_area = 350 + 900000
eco4 = one_minus(lm4_lin, tm4_lin) * one_minus(lm4_area, tm4_area)
check("eco4 линейный множитель", one_minus(lm4_lin, tm4_lin), F(95, 100))
check("eco4 площадной множитель", one_minus(lm4_area, tm4_area), F(9, 10))
# eco7 (п. 10): данные объекта; у О-2…О-5 нет поверхностных водных объектов ->
# фактор неприменим к объекту и в произведение не входит.
eco7 = {"О-1": one_minus(2, 8)}
check("eco1", eco1, F(113, 122))
check("eco2", eco2, F(116, 122))

OBJ = ["О-1", "О-2", "О-3", "О-4", "О-5"]
cf_eco = {k: eco1 * eco2 * eco4 * eco7.get(k, F(1)) for k in OBJ}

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

EXP_O1, EXP_O2, EXP_O3 = (13950, 9486), (6820, 4637), (3306, 2248)
EXP_O4, EXP_O5, EXP_TOTAL = (15500, 10540), (4133, 2810), 29721
EXPECTED = {  # значения, записанные в docs/validation-and-risks.md
    "О-1": EXP_O1,
    "О-2": EXP_O2,
    "О-3": EXP_O3,
    "О-4": EXP_O4,
    "О-5": EXP_O5,
}
for k, bcc, ce, prod, pcc, rcc in rows:
    check(f"{k} PCC", pcc, EXPECTED[k][0])
    check(f"{k} RCC", rcc, EXPECTED[k][1])

RCC_total = sum(r[5] for r in rows)
check("RCC ООПТ (сумма, п. 7)", RCC_total, EXP_TOTAL)

# ------------------------------------------------- Особые случаи (КП-С)
# С-1. ООПТ < 1 года: Cf_soc = 1, Cf_socec = 1, MPЧ = MPИ = 1, eco = 0,9 каждый
c1_prod = F(9, 10) ** 2 * 1 * 1 * cf_soccult  # 2 eco-фактора по 0,9; soccult считается обычно
check("С-1 PCC О-4", floor(BCC4 * c1_prod), 23657)
check("С-1 RCC О-4 (MC=1)", floor(BCC4 * c1_prod) * 1, 23657)
# С-2. ООПТ > 3 лет, данных по 4 применимым eco-факторам нет: каждый 0,8 (п. 12)
check("С-2 Cf_eco при 4 факторах", F(8, 10) ** 4, F(4096, 10000))
# С-15. ООПТ < 3 лет, данные есть: всё равно 0,9 каждому применимому фактору (п. 12)
check("С-15 Cf_eco < 3 лет, 4 фактора", F(9, 10) ** 4, F(6561, 10000))
# С-17. Фактор неприменим: не входит в произведение (3 применимых по 0,8)
check("С-17 Cf_eco, 1 из 4 неприменим", F(8, 10) ** 3, F(512, 1000))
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


# С-14. Период 01.04–30.09 для О-5: весна (I_s = 2) и лето–осень (I_s = 1,5).
# Предлагаемое агрегирование (Р-12, требует подтверждения): сумма точных
# BCC сезонных интервалов, округление вниз один раз.
def days(a, b):
    return (b - a).days + 1

t_spring = days(date(2026, 4, 1), date(2026, 5, 31))
t_summer_autumn = days(date(2026, 6, 1), date(2026, 9, 30))
check("С-14 дней весна / лето–осень", (t_spring, t_summer_autumn), (61, 122))
raw14 = (F(900000) / (15000 * 2 * 2) * 4 * t_spring
         + F(900000) / (15000 * 2 * F("1.5")) * 4 * t_summer_autumn)
check("С-14 BCC О-5 по интервалам", floor(raw14), 13420)

# С-20. Период через границу года и високосный февраль (зима 2027/2028)
check("С-20 t 01.12.2027–29.02.2028", days(date(2027, 12, 1), date(2028, 2, 29)), 91)
check("С-20 t 01.12.2026–28.02.2027", days(date(2026, 12, 1), date(2027, 2, 28)), 90)

# С-22. Разрешений 100, 100 и 0: среднее 66,67 > 0, деления на ноль нет.
# Cf_socec = 0 / 66,67 = 0 (п. 20: нижней границы нет) -> PCC и RCC всех объектов 0.
permits22 = {2023: 100, 2024: 100, 2025: 0}
avg22 = F(sum(permits22.values())) / 3
cf_socec22 = F(permits22[2025]) / avg22
check("С-22 среднее разрешений > 0", avg22 > 0, True)
check("С-22 Cf_socec", cf_socec22, 0)
check("С-22 RCC ООПТ", sum(floor(floor(BCC[k] * cf_eco[k] * cf_soc * cf_socec22 * cf_soccult) * MC) for k in OBJ), 0)

# С-23. Действующий объект О-3 исключён из-за недостатка данных (Р-18):
# итог — «сумма по выбранным объектам», не ПДРЕ ООПТ. По В-17 О-3 не входит
# в суммы эрозии; линейный множитель остаётся 1 − 700 / 14 000 = 0,95.
check("С-23 eco4 линейный множитель без О-3", one_minus(300 + 400, 6000 + 8000), F(95, 100))
check("С-23 сумма по 4 объектам", sum(r[5] for r in rows if r[0] != "О-3"), 27473)


# С-16. Возраст ровно 3 года на дату начала периода (Р-16)
def age_class(established, ref):
    try:
        anniv3 = established.replace(year=established.year + 3)
    except ValueError:  # 29 февраля
        anniv3 = date(established.year + 3, 3, 1)
    if ref < anniv3:
        return "lt3"
    return "eq3" if ref == anniv3 else "gt3"

ref = date(2026, 6, 1)
check("С-16 создана 01.06.2023 -> ровно 3", age_class(date(2023, 6, 1), ref), "eq3")
check("С-16 создана 02.06.2023 -> менее 3", age_class(date(2023, 6, 2), ref), "lt3")
check("С-16 создана 31.05.2023 -> более 3", age_class(date(2023, 5, 31), ref), "gt3")


# --------------------------- Decimal + ROUND_FLOOR (способ ядра, ADR-04)
EXACT = Context(prec=80, traps=[Inexact])


def floor_ratio(num_factors, den_factors):
    """Точные произведения числителей и знаменателей, одно деление с ROUND_FLOOR."""
    num, den = D(1), D(1)
    for x in num_factors:
        num = EXACT.multiply(num, D(str(x)))
    for x in den_factors:
        den = EXACT.multiply(den, D(str(x)))
    q = Context(prec=80, rounding=ROUND_FLOOR).divide(num, den)
    return int(q.to_integral_value(rounding=ROUND_FLOOR))


def frac_parts(fr):
    return fr.numerator, fr.denominator


for k in OBJ:
    prod = cf_eco[k] * cf_soc * cf_socec * cf_soccult
    n, d_ = frac_parts(BCC[k] * prod)
    check(f"{k} PCC: Decimal ROUND_FLOOR = Fraction", floor_ratio([n], [d_]), floor(BCC[k] * prod))

rng = random.Random(1811)
mismatch = 0
for _ in range(10000):
    bcc = rng.randint(1, 100000)
    lms = [(rng.randint(0, 50), rng.randint(51, 400)) for _ in range(6)]
    nums = [bcc] + [tm - lm for lm, tm in lms]
    dens = [tm for _, tm in lms]
    exact = F(bcc)
    for lm, tm in lms:
        exact *= 1 - F(lm, tm)
    if floor_ratio(nums, dens) != floor(exact):
        mismatch += 1
check("Decimal ROUND_FLOOR = Fraction на 10 000 случайных входов", mismatch, 0)
# Граница: точное целое не должно превращаться в n − 1
check("граница: 15 500 × 113/113", floor_ratio([15500, 113], [113]), 15500)


if __name__ == "__main__":
    print("Объект | BCC | Cf_eco | ΠCf | PCC | RCC")
    for k, bcc, ce, prod, pcc, rcc in rows:
        print(f"{k} | {bcc} | {fmt(ce)} | {fmt(prod)} | {pcc} | {rcc}")
    print(f"Cf_soc={fmt(cf_soc)} Cf_socec={fmt(cf_socec)} Cf_soccult={fmt(cf_soccult)} MC={fmt(MC)}")
    print(f"RCC ООПТ = {RCC_total}")
    print(f"О-1 точная BCC*ΠCf = {fmt(BCC1 * rows[0][3], 4)}; PCC*MC = {fmt(rows[0][4] * MC, 4)}")
    print(f"О-1 PCC*MC через Decimal ROUND_FLOOR = {floor_ratio([rows[0][4], 68], [100])}")
    print()
    failed = [c for c in CHECKS if not c[3]]
    for name, a, e, ok in CHECKS:
        print(("OK  " if ok else "FAIL"), name, "=", fmt(a), "" if ok else f"(ожидалось {fmt(e)})")
    print(f"\nПроверок: {len(CHECKS)}, расхождений: {len(failed)}")
    raise SystemExit(1 if failed else 0)
