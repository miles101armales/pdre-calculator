"""Генератор статического прототипа калькулятора ПДРЕ.

Не код приложения: страницы нужны только для проверки навигации, вида экранов и
для выпуска SVG/PNG-мокапов. Все числа — из контрольного примера
docs/validation-and-risks.md (итог 29 721). Расчётного ядра здесь нет.

Запуск: python3 prototype/tools/build.py
"""

import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB = "\u00a0"


def n(s):
    """Число с неразрывными пробелами между разрядами."""
    return str(s).replace(" ", NB)


# ---------- компоненты ----------

def tag(kind, text):
    return f'<span class="tag tag--{kind}">{text}</span>'


def callout(kind, title, body, role=None):
    r = f' role="{role}"' if role else ""
    t = f'<div class="callout__title">{title}</div>' if title else ""
    return f'<div class="callout callout--{kind}"{r}>{t}{body}</div>'


def details(summary, body, open_=False):
    o = " open" if open_ else ""
    return f'<details class="explain"{o}><summary>{summary}</summary>{body}</details>'


def formula(text):
    return f'<div class="formula">{escape(text)}</div>'


def legend(items):
    return '<dl class="legend">' + "".join(f"<dt>{escape(a)}</dt><dd>{b}</dd>" for a, b in items) + "</dl>"


def field(fid, label, value="", unit=None, hint=None, width="w-10", source=None, error=None, extra="", ok=None):
    cls = "field field--error" if error else "field"
    desc = []
    h = ""
    if hint:
        h = f'<div class="hint" id="{fid}-hint">{hint}</div>'
        desc.append(f"{fid}-hint")
    e = ""
    if error:
        e = f'<p class="error-msg" id="{fid}-error"><span class="visually-hidden">Ошибка: </span>{error}</p>'
        desc.append(f"{fid}-error")
    db = f' aria-describedby="{" ".join(desc)}"' if desc else ""
    u = f'<span class="unit">{unit}</span>' if unit else ""
    s = f'<div class="source">Источник: {source}</div>' if source else ""
    o = f'<div class="ok-msg">{ok}</div>' if ok else ""
    inv = ' aria-invalid="true"' if error else ""
    return (f'<div class="{cls}"><label for="{fid}">{label}</label>{h}{e}'
            f'<div class="input-row"><input type="text" id="{fid}" name="{fid}" value="{escape(value)}" class="{width}"{db}{inv}>{u}</div>'
            f'{o}{s}{extra}</div>')


def select(fid, label, value, hint=None, width="w-20", options=None):
    h = f'<div class="hint" id="{fid}-hint">{hint}</div>' if hint else ""
    db = f' aria-describedby="{fid}-hint"' if hint else ""
    opts = options or [value]
    o = "".join(f'<option{" selected" if x == value else ""}>{escape(x)}</option>' for x in opts)
    return f'<div class="field"><label for="{fid}">{label}</label>{h}<select id="{fid}" class="{width}"{db}>{o}</select></div>'


def radios(name, legend_, options, hint=None, small=False):
    h = f'<div class="hint">{hint}</div>' if hint else ""
    lg = f'<legend>{legend_}</legend>'
    items = []
    for i, opt in enumerate(options):
        text, checked = opt[0], opt[1]
        ohint = opt[2] if len(opt) > 2 else None
        cond = opt[3] if len(opt) > 3 else ""
        oid = f"{name}-{i}"
        c = " checked" if checked else ""
        oh = f'<div class="hint">{ohint}</div>' if ohint else ""
        items.append(f'<div class="radio"><input type="radio" id="{oid}" name="{name}"{c}><div><label for="{oid}">{text}</label>{oh}</div></div>')
        if cond and checked:
            items.append(f'<div class="conditional">{cond}</div>')
    return f'<fieldset>{lg}{h}{"".join(items)}</fieldset>'


def computed(label, value, note=None, explain=None):
    nt = f'<div class="computed__note">{note}</div>' if note else ""
    ex = explain or ""
    return f'<div class="computed"><div class="computed__label">{label}</div><div class="computed__value">{value}</div>{nt}{ex}</div>'


def table(head, rows, num=(), caption=None, cls="", row_header=True, foot=None):
    cap = f"<caption>{caption}</caption>" if caption else ""
    th = "".join(f'<th scope="col"{" class=num" if i in num else ""}>{h}</th>' for i, h in enumerate(head))
    body = []
    for r in rows:
        rc = ""
        if isinstance(r, dict):
            rc = f' class="{r["cls"]}"'
            r = r["cells"]
        cells = []
        for i, c in enumerate(r):
            if isinstance(c, tuple):
                c, span = c
                sp = f' colspan="{span}"'
            else:
                sp = ""
            nc = ' class="num"' if i in num else ""
            if i == 0 and row_header:
                cells.append(f'<th scope="row"{nc}{sp}>{c}</th>')
            else:
                cells.append(f"<td{nc}{sp}>{c}</td>")
        body.append(f"<tr{rc}>{''.join(cells)}</tr>")
    f = ""
    if foot:
        f = "<tfoot>" + "".join(foot) + "</tfoot>"
    label = escape(re.sub("<[^>]+>", "", caption or head[0]))
    return f'<div class="table-wrap" role="region" tabindex="0" aria-label="Таблица: {label}"><table class="{cls}">{cap}<thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody>{f}</table></div>'


def sel(aria, value, options):
    o = "".join(f'<option{" selected" if x == value else ""}>{escape(x)}</option>' for x in options)
    return f'<select aria-label="{escape(aria)}" class="inline">{o}</select>'


def inp(aria, value, cls="w-4"):
    return f'<input type="text" value="{escape(value)}" aria-label="{escape(aria)}" class="{cls}">'


def btn(text, href="#", kind="", disabled=False):
    k = f" btn--{kind}" if kind else ""
    if disabled:
        return f'<a class="btn{k}" role="link" aria-disabled="true">{text}</a>'
    return f'<a class="btn{k}" href="{href}">{text}</a>'


def summary_list(rows):
    out = []
    for key, val, act in rows:
        a = f'<a href="{act[1]}">{act[0]}<span class="visually-hidden"> — {key}</span></a>' if act else ""
        out.append(f'<div><dt>{key}</dt><dd>{val}</dd><dd class="act">{a}</dd></div>')
    return '<dl class="summary">' + "".join(out) + "</dl>"


# ---------- каркас ----------

CALC = "Расчёт № 7"
PERIOD = "01.06–30.09.2026"

TASKS = [
    ("А. Период и состав", [
        ("params", "Параметры расчётного периода", "new-calculation.html"),
        ("objects", "Туристские объекты", "calculation.html#objects"),
    ]),
    ("Б. Общие данные ООПТ — один раз для всех объектов", [
        ("eco_area", "Экологические факторы ООПТ", "eco-factors.html#area"),
        ("area", "Посетители, жители, кадры", "area-data.html"),
    ]),
    ("В. Данные объектов", [
        ("eco_obj", "Экологические ограничения объектов", "eco-factors.html#objects"),
    ]),
    ("Г. Проверка и результат", [
        ("check", "Проверка исходных данных", "check.html"),
        ("result", "Результат и объяснение", "result.html"),
        ("fix", "Фиксация и документ", "finalized.html"),
    ]),
]

DONE = ("done", "Готово")
STATES = {
    "incomplete": dict(params=DONE, objects=("error", "Есть ошибки"), eco_area=DONE, area=DONE, eco_obj=DONE,
                       check=("todo", "Можно начать"), result=("muted", "Недоступно"), fix=("muted", "Недоступно")),
    "checking": dict(params=DONE, objects=DONE, eco_area=DONE, area=DONE, eco_obj=DONE,
                     check=("progress", "Идёт проверка"), result=("muted", "Недоступно"), fix=("muted", "Недоступно")),
    "result": dict(params=DONE, objects=DONE, eco_area=DONE, area=DONE, eco_obj=DONE,
                   check=DONE, result=("progress", "Предварительный"), fix=("todo", "Можно зафиксировать")),
    "final": dict(params=DONE, objects=DONE, eco_area=DONE, area=DONE, eco_obj=DONE,
                  check=DONE, result=DONE, fix=("final", "Зафиксирован")),
    "stale": dict(params=DONE, objects=("warn", "Изменено"), eco_area=DONE, area=DONE, eco_obj=DONE,
                  check=("warn", "Нужно повторить"), result=("warn", "Устарел"), fix=("muted", "Недоступно")),
}
RAIL_STATUS = {
    "incomplete": ("Черновик", "4 из 5 разделов данных готовы"),
    "checking": ("Черновик", "данные заполнены"),
    "result": ("Черновик", "предварительный результат"),
    "final": ("Зафиксирован", "23.12.2026, 14:40"),
    "stale": ("Черновик", "результат устарел"),
}


def rail(state, active):
    st = STATES[state]
    head, sub = RAIL_STATUS[state]
    done = sum(1 for k, v in st.items() if v == DONE)
    groups = []
    for g, items in TASKS:
        lis = []
        for key, name, href in items:
            kind, text = st[key]
            t = tag(kind, text)
            cur = ' aria-current="page"' if key == active else ""
            if kind == "muted" and key in ("result", "fix"):
                lis.append(f"<li><span>{name}{t}</span></li>")
            else:
                if state == "final" and key not in ("fix", "result"):
                    href = {"params": "new-calculation.html"}.get(key, href)
                lis.append(f'<li><a href="{href}"{cur}>{name}{t}</a></li>')
        groups.append(f'<div class="rail__group">{g}</div><ol>{"".join(lis)}</ol>')
    return (f'<nav class="rail" aria-label="Разделы расчёта"><details open><summary>Разделы расчёта · готово {done} из 8</summary>'
            f'<div class="rail__calc"><strong><a href="calculation.html">{CALC}</a></strong>НП «Демонстрационный» · {PERIOD}<br>{head}: {sub}</div>'
            f'{"".join(groups)}</details></nav>')


def page(fname, title, body, state=None, active=None, crumbs=None):
    cr = ""
    if crumbs:
        parts = [f'<a href="{h}">{t}</a>' if h else t for t, h in crumbs]
        cr = f'<nav class="crumbs" aria-label="Навигационная цепочка">{" / ".join(parts)}</nav>'
    if state:
        content = f'<div class="shell">{rail(state, active)}<main class="main" id="main">{cr}{body}</main></div>'
    else:
        content = f'<main id="main">{cr}{body}</main>'
    html = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} — Калькулятор ПДРЕ (прототип)</title>
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<a class="skip" href="#main">Перейти к содержанию</a>
<header class="top"><div class="top__in">
<a class="brand" href="index.html">Калькулятор ПДРЕ</a>
<span class="top__org">ФГБУ «Национальный парк „Демонстрационный“»</span>
<nav class="top__nav" aria-label="Основное меню"><a href="index.html" aria-current="page">Расчёты</a></nav>
<span class="top__user">Иванова А. П. · <a href="#">Выйти</a></span>
</div></header>
<aside class="proto-note" aria-label="О прототипе">Прототип для проверки навигации. Данные условные — контрольный пример из docs/validation-and-risks.md; расчётного ядра нет.</aside>
<div class="wrap">{content}</div>
</body>
</html>
"""
    (ROOT / fname).write_text(html, encoding="utf-8")


# ---------- общие фрагменты ----------

OBJ_TABLE_HEAD = ["Объект", "Как организовано посещение", "Способ расчёта (определён по ответам)", "Состояние"]


def objects_rows(o6_excluded=False):
    rows = [
        ['<a href="object-route.html">О-1 Экотропа «Озёрная»</a>', "Маршрут, 1 день, время посещения не ограничено",
         "Маршрут без ограничения времени <span class=cell-sub>п. 14 Правил</span>", tag("done", "Готово")],
        ['<a href="object-route.html">О-2 Маршрут «К водопаду»</a>', "Маршрут, 1 день, вход 09:00–18:00",
         "Маршрут с фиксированным временем доступа <span class=cell-sub>пп. 15–16</span>", tag("done", "Готово")],
        ['<a href="object-route.html">О-3 Маршрут «Хребтовый»</a>', "Маршрут, 3 дня, без мест размещения и питания",
         "Автономный многодневный маршрут <span class=cell-sub>п. 17</span>", tag("done", "Готово")],
        ['<a href="object-area.html">О-4 Визит-центр</a>', "Площадной, интерактивная экспозиция",
         "Площадной объект <span class=cell-sub>пп. 12–13</span>", tag("done", "Готово")],
        ['<a href="object-area.html">О-5 Поляна у кордона</a>', "Площадной, особо охраняемая зона",
         "Площадной объект <span class=cell-sub>пп. 12–13</span>", tag("done", "Готово")],
    ]
    if o6_excluded:
        rows.append({"cls": "row-off", "cells": ["О-6 Тропа к гнездовьям", "Площадной, заповедная зона",
                                                 "Не рассчитывается", tag("muted", "Исключён: туризм не предусмотрен")]})
    else:
        rows.append(["О-6 Тропа к гнездовьям", "Площадной, заповедная зона", "Расчёт невозможен",
                     tag("error", "Нужно решение")])
    return rows


# ---------- 08. Список расчётов ----------

def p_list():
    rows = [
        ['<a href="calculation.html">Расчёт № 7</a><span class="cell-sub">создан 21.12.2026</span>',
         f"{PERIOD} · 122 дня<span class=cell-sub>Вся ООПТ: 6 объектов</span>",
         tag("draft", "Черновик") + '<span class="cell-sub">не завершён: 1 объект требует решения</span>',
         '<span class="muted">ещё не рассчитан</span>', "23.12.2026, 14:32<span class=cell-sub>Иванова А. П.</span>"],
        ['<a href="new-calculation.html">Расчёт № 8</a><span class="cell-sub">создан 23.12.2026</span>',
         "01.06–30.09.2027 · 122 дня<span class=cell-sub>Вся ООПТ</span>",
         tag("draft", "Черновик") + '<span class="cell-sub">не начат: заполнены только параметры</span>',
         '<span class="muted">ещё не рассчитан</span>', "23.12.2026, 09:15<span class=cell-sub>Петров С. Н.</span>"],
    ]
    body = f"""
<div class="page-head"><div><h1>Расчёты ПДРЕ</h1>
<p class="lead">Предельно допустимая рекреационная ёмкость считается по Правилам, утверждённым постановлением Правительства РФ № 1811, и приказу Минприроды № 688. Данные можно вносить частями и в разные дни: каждый раздел сохраняется отдельно.</p></div>
<div class="actions">{btn("Новый расчёт", "new-calculation.html")}</div></div>
<div class="card">
<div class="card__head"><h2>НП «Демонстрационный»</h2><span class="muted small">создан 14.05.2012 · 6 туристских объектов</span></div>
{table(["Расчёт", "Период и охват", "Состояние", "ПДРЕ, чел. за период", "Изменён"], rows, num=(3,), row_header=True)}
<details class="explain"><summary>Что означают состояния</summary>
<ul>
<li><strong>Черновик</strong> — данные можно менять. Результат, если он есть, предварительный.</li>
<li><strong>Результат устарел</strong> — после проверки изменились данные расчёта или паспорт объекта. Нужно проверить и рассчитать заново.</li>
<li><strong>Зафиксирован</strong> — расчёт технически проверен и больше не меняется. Из него формируется документ расчёта. Фиксация не означает утверждения ПДРЕ: ПДРЕ устанавливает уполномоченный орган (п. 4 Правил).</li>
</ul></details>
</div>
"""
    page("index.html", "Расчёты ПДРЕ", body)


# ---------- 09. Новый расчёт: параметры периода ----------

def p_new():
    scope = radios("scope", "Что входит в расчёт?", [
        ("Вся ООПТ", True, "Все действующие туристские объекты из реестра — сейчас 6. Результат — ПДРЕ ООПТ (п. 7 Правил)."),
        ("Часть ООПТ — выбранные объекты", False, "Результат называется ПДРЕ выбранных объектов, а не всей ООПТ (п. 3 Правил)."),
    ])
    body = f"""
<div class="narrow">
<div class="crumbs"><a href="index.html">Расчёты</a> / Новый расчёт</div>
<h1>Параметры расчётного периода</h1>
<p class="lead">Эти данные определяют число дней, календарные сезоны и то, какие годы статистики понадобятся в следующих разделах. Остальные данные можно внести позже.</p>
<div class="card">
{select("oopt", "Особо охраняемая природная территория", "Национальный парк «Демонстрационный»", hint="Список ООПТ, которыми управляет учреждение")}
{computed("Категория и возраст ООПТ", "Национальный парк · 14 лет на начало периода", "Создан 14.05.2012. Возраст определяет правила для случаев, когда данных нет: применяются правила для ООПТ старше 3 лет.")}
{field("year", "Год расчёта", "2026", width="w-4", hint="Статистику возьмём за 2025 год и за 2023–2025 годы")}
<fieldset><legend>Расчётный период</legend><div class="hint">Единица времени, для которой определяется ёмкость: обычно туристский сезон или год (п. 12 Правил)</div>
<div class="grid-2">{field("start", "Начало", "01.06.2026", width="w-6", hint="ДД.ММ.ГГГГ")}{field("end", "Окончание", "30.09.2026", width="w-6", hint="ДД.ММ.ГГГГ")}</div></fieldset>
{computed("Дней в периоде", "122 дня", "Календарные сезоны в периоде: лето 01.06–31.08 (92 дня) и осень 01.09–30.09 (30 дней). В нормах площади на посетителя у лета и осени общий столбец, поэтому интервал один — «лето–осень», 122 дня.",
          details("Почему сезоны разделены именно так", "<p>Приказ № 688 не задаёт даты сезонов. Календарные границы (весна 01.03–31.05, лето 01.06–31.08, осень 01.09–30.11, зима 01.12–28/29.02) — проектное допущение Р-12, оно ждёт подтверждения методолога (В-05). Високосный год и переход через год учитываются.</p>"))}
</div>
<div class="card">
<h2>Фактический туристский сезон 2026</h2>
<p class="muted">Нужен для экологических факторов: число дней сезона за каждый год. На календарные сезоны и нормы площади не влияет. Можно заполнить позже.</p>
<div class="grid-2">{field("ts-start", "Начало сезона", "01.06.2026", width="w-6")}{field("ts-end", "Окончание сезона", "30.09.2026", width="w-6")}</div>
{field("ts-src", "Документ, которым установлен сезон", "Приказ о режиме посещения № 15 от 20.03.2026", width="w-20", hint="Вид, номер и дата документа. Без источника расчёт нельзя зафиксировать")}
</div>
<div class="card">{scope}</div>
<div class="actions">{btn("Сохранить и перейти к расчёту", "calculation.html")}<a href="index.html">Отмена</a></div>
</div>
"""
    page("new-calculation.html", "Новый расчёт", body)


# ---------- 01. Обзор расчёта (незавершённый) ----------

def task_items(state, items):
    out = []
    for key, name, href, hint in items:
        kind, text = STATES[state][key]
        t = tag(kind, text)
        if kind == "muted":
            out.append(f'<li><div class="tasks__off"><span class="tasks__name">{name}</span><span class="tasks__hint">{hint}</span>{t}</div></li>')
        else:
            out.append(f'<li><a href="{href}"><span class="tasks__name">{name}</span><span class="tasks__hint">{hint}</span>{t}</a></li>')
    return '<ul class="tasks">' + "".join(out) + "</ul>"


def p_overview():
    st = "incomplete"
    body = f"""
<div class="page-head"><div><h1>{CALC}: НП «Демонстрационный», {PERIOD}</h1>
<div class="meta">{tag("draft", "Черновик")}<span>Вся ООПТ · 122 дня</span><span>Сохранено 23.12.2026 в 14:32</span></div></div></div>
{callout("warn", "Расчёт не завершён", "<p>Готовы 4 из 5 разделов исходных данных. Осталось решить, что делать с объектом О-6 «Тропа к гнездовьям»: в заповедной зоне расчёт невозможен. После этого можно проверить данные и получить результат.</p>")}
<h2>Период и состав</h2>
{task_items(st, [("params", "Параметры расчётного периода", "new-calculation.html", "01.06–30.09.2026, 122 дня, вся ООПТ, фактический сезон с источником"),
                 ("objects", "Туристские объекты", "#objects", "6 объектов: 5 готовы, 1 требует решения")])}
<h2>Общие данные ООПТ</h2>
<p class="muted">Вводятся один раз и применяются ко всем объектам расчёта.</p>
{task_items(st, [("eco_area", "Экологические факторы ООПТ", "eco-factors.html#area", "Перечень учреждения: 4 из 8 факторов; данные за 2023–2025 годы"),
                 ("area", "Посетители, жители, кадры", "area-data.html", "Опрос посетителей, разрешения, обращения, штат и инфраструктура")])}
<h2>Данные объектов</h2>
{task_items(st, [("eco_obj", "Экологические ограничения объектов", "eco-factors.html#objects", "Качество воды у О-1; у остальных объектов фактор неприменим")])}
<h2>Проверка и результат</h2>
{task_items(st, [("check", "Проверка исходных данных", "check.html", "Покажет все ошибки и предупреждения сразу"),
                 ("result", "Результат и объяснение", "", "Станет доступен после проверки без ошибок"),
                 ("fix", "Фиксация и документ", "", "PDF и XLSX формируются из зафиксированного расчёта")])}
<div class="card" id="objects">
<div class="card__head"><h2>Туристские объекты в расчёте</h2><span class="muted small">Паспорта общие для всех расчётов ООПТ</span></div>
{table(OBJ_TABLE_HEAD, objects_rows())}
{callout("error", "О-6 «Тропа к гнездовьям»: расчёт невозможен", "<p>Объект находится в заповедной зоне национального парка. Для неё норма площади на посетителя не установлена: коэффициент зоны равен 0 (табл. 4 приказа № 688), туризм не предусмотрен.</p><p>Если зона указана ошибочно — исправьте её в паспорте. Если верно — исключите объект как находящийся вне допустимой туристской деятельности: охват расчёта останется полным, итог — ПДРЕ ООПТ (Р-18). Причина попадёт в документ расчёта.</p><div class=actions>" + btn("Исключить: туризм не предусмотрен", "check.html", "secondary") + '<a href="object-area.html">Открыть паспорт О-6</a></div>')}
</div>
"""
    page("calculation.html", f"{CALC}", f'<div class="hub">{body}</div>',
         crumbs=[("Расчёты", "index.html"), (CALC, None)])


# ---------- 02. Маршрут ----------

def p_route():
    q1 = radios("days", "Сколько дней занимает прохождение маршрута?", [("Один день", True), ("Несколько дней", False)])
    q2 = radios("fixed", "Вход на маршрут открыт только в установленные часы?", [
        ("Да, вход и выход — строго в установленные часы", True, "Например, по приказу о режиме посещения вход закрывается в 18:00"),
        ("Нет, время посещения не ограничено", False)])
    method = (f'<div class="method"><span class="section-label">Способ расчёта — определён по ответам</span>'
              f'<strong>Маршрут с фиксированным временем доступа</strong>'
              f'<p>Почему: вход открыт только в установленные часы, поэтому число групп в сутки ограничено временем до закрытия (пп. 15–16 Правил). Выбирать формулу не нужно.</p>'
              + details("Формула и обозначения", formula("Базовая ёмкость = Σ(g_p × GS) × t / t_p\ng_p = 1 + ⌊ v_p × (Ts − Td_p) / DG_p ⌋") +
                        legend([("g_p", "групп в сутки на участке p — вычисляется"), ("GS", "средний размер группы"), ("t", "дней в периоде — из параметров"),
                                ("t_p", "дней на маршруте"), ("Ts", "время, когда маршрут открыт"), ("Td_p", "время прохождения участка"),
                                ("v_p", "средняя скорость на участке"), ("DG_p", "расстояние между группами"), ("⌊ ⌋", "округление вниз до целого — норма п. 16")]))
              + "</div>")
    seg = table(["Участок", "Длина, км", "Расстояние между группами, км", "Время прохождения с остановками, ч", "Средняя скорость, км/ч", "Групп в сутки"],
                [["1", '<input type="text" value="8,0" aria-label="Длина участка 1, км" class="w-4">',
                  '<input type="text" value="1,0" aria-label="Расстояние между группами на участке 1, км" class="w-4">',
                  '<input type="text" value="4,0" aria-label="Время прохождения участка 1, ч" class="w-4">',
                  '<input type="text" value="2,0" aria-label="Средняя скорость на участке 1, км/ч" class="w-4">',
                  "<strong>11</strong><span class=cell-sub>вычислено</span>"]], num=(5,))
    body = f"""
<div class="page-head"><div><span class="section-label">Туристский объект О-2 · маршрут</span><h1>Маршрут «К водопаду»</h1>
<div class="meta"><span>Рекреационная зона национального парка</span><span>Сохранено 21.12.2026</span></div></div></div>
{callout("info", None, "<p>Паспорт объекта общий для всех расчётов ООПТ. Изменения попадут во все черновики; зафиксированные расчёты не изменятся.</p>")}
<div class="card">
<h2>Как организовано посещение</h2>
<p class="muted">Ответы определяют, по какому пункту Правил считается ёмкость.</p>
{q1}{q2}
<p class="small muted">Вопросы о ночлеге и о нескольких входах задаются только для многодневных маршрутов.</p>
{method}
</div>
<div class="card">
<h2>Время и группы</h2>
<div class="grid-2">
{field("ts", "Сколько часов в сутки маршрут открыт", "9", "ч", hint="С 09:00 до 18:00 по приказу о режиме посещения. От 0 до 24 ч", width="w-4")}
{field("gs", "Средний размер группы, включая сопровождающих", "12", "чел.", hint="Из журнала учёта групп за прошлый сезон. Допускается дробное среднее, например 11,5", width="w-4")}
</div>
{computed("Дней на маршруте", "1 день", "Маршрут однодневный")}
{field("src", "Документ-источник", "Паспорт маршрута № 4 от 12.03.2025", width="w-20", hint="Вид, номер и дата. Без источника расчёт нельзя зафиксировать")}
</div>
<div class="card">
<h2>Участки маршрута</h2>
<p class="muted">У однодневного маршрута один участок. Скорость не подставляется автоматически: справочно длина / время = 2,0 км/ч.</p>
{seg}
{callout("ok", "Участок 1 проверен", "<p>Маршрут открыт 9 ч, участок проходится за 4 ч — группа успевает пройти участок до закрытия.</p>")}
{details("Как получено 11 групп в сутки", formula("g_1 = 1 + ⌊ 2,0 × (9 − 4,0) / 1,0 ⌋ = 1 + ⌊ 10 ⌋ = 11") + "<p class=small>Округление вниз до целого — требование п. 16 Правил.</p>")}
</div>
{computed("Базовая ёмкость маршрута, предварительно", n("16 104 чел. за период"), "Окончательное значение — на странице результата, вместе с поправочными коэффициентами.",
          details("Как рассчитано", formula("11 групп × 12 чел. × 122 дня / 1 день = 16 104")))}
<div class="actions">{btn("Сохранить и вернуться к расчёту", "calculation.html")}<a href="calculation.html">Отмена</a></div>
"""
    page("object-route.html", "О-2 Маршрут «К водопаду»", body, state="incomplete", active="objects",
         crumbs=[("Расчёты", "index.html"), (CALC, "calculation.html"), ("Туристские объекты", "calculation.html#objects"), ("О-2", None)])


# ---------- 03. Площадной объект ----------

def p_area_object():
    q = radios("an", "Как определяется норма площади на посетителя?", [
        ("По типу объекта: музей, кордон, пляж, палаточные места…", False, "Таблица 1 приказа № 688"),
        ("По природной зоне: объект не оборудован настилами, зона указана в кадастре ООПТ", True, "Таблица 2",
         select("zone", "Природная зона / подзона по кадастру ООПТ", "Южная тайга", options=["Северная тайга", "Средняя тайга", "Южная тайга", "Смешанные леса"])),
        ("По таксации леса: для места посещения выполнена таксация", False, "Таблица 3. Если таксация есть, используйте её: она точнее (Р-13)"),
    ])
    au = table(["Интервал периода", "Дней", "Норма площади", "Коэффициент зоны", "Коэффициент сезона", "Площадь на посетителя"],
               [["Лето–осень, 01.06–30.09", "122", n("15 000 м²") + "<span class=cell-sub>табл. 2, южная тайга</span>",
                 "2<span class=cell-sub>табл. 4, особо охраняемая зона</span>", "1,5<span class=cell-sub>табл. 5, лето и осень</span>",
                 f"<strong>{n('45 000 м²')}</strong>"]], num=(1,))
    body = f"""
<div class="page-head"><div><span class="section-label">Туристский объект О-5 · площадной</span><h1>Поляна у кордона</h1>
<div class="meta"><span>Особо охраняемая зона национального парка</span><span>Сохранено 21.12.2026</span></div></div></div>
<div class="card">
<h2>Площадь на одного посетителя</h2>
<p class="muted">Норму выбирает система по ответам и таблицам приказа № 688. Ввести её вручную нельзя.</p>
{select("fz", "Функциональная зона национального парка", "Особо охраняемая зона", hint="По положению о национальном парке", options=["Заповедная зона", "Особо охраняемая зона", "Познавательного туризма", "Рекреационная зона"])}
{q}
<div class="computed"><div class="computed__label">Площадь на одного посетителя</div>
{au}
<div class="computed__note">Весной у той же поляны коэффициент сезона 2 и площадь 60 000 м² на посетителя. Границы календарных сезонов — проектное допущение (Р-12).</div>
{details("Формула и обозначения", formula("Площадь на посетителя (A_u) = A_n × I_z × I_s") + legend([("A_n", "норма площади — табл. 1, 2 или 3"), ("I_z", "коэффициент функциональной зоны — табл. 4"), ("I_s", "коэффициент сезона — табл. 5, по календарному сезону интервала")]) + "<p class=small>Приложение 3 к приказу Минприроды № 688, п. 2.</p>")}
</div>
</div>
<div class="card">
<h2>Площадь и режим посещения</h2>
<div class="grid-3">
{field("a", "Площадь, на которой проходит посещение", "900 000", "м²", hint="Только используемая часть: 90 га", width="w-6")}
{field("t", "Часов в сутки объект открыт", "12", "ч", hint="От 0 до 24 ч", width="w-4")}
{field("td", "Среднее время пребывания посетителя", "3", "ч", hint="По наблюдениям сезона 2025 г.", width="w-4")}
</div>
{computed("Сколько раз за день место может смениться посетителями", "4", "12 ч / 3 ч — коэффициент возвращения (п. 13 Правил)")}
{field("src", "Документы-источники", "Схема благоустройства поляны от 10.02.2025; журнал наблюдений 2025 г.", width="w-full", hint="Вид, номер и дата документа")}
</div>
{computed("Базовая ёмкость объекта, предварительно", n("9 760 чел. за период"), "Окончательное значение — на странице результата.",
          details("Как рассчитано", formula("900 000 м² / 45 000 м² × 4 × 122 дня = 20 × 4 × 122 = 9 760")))}
<div class="actions">{btn("Сохранить и вернуться к расчёту", "calculation.html")}<a href="calculation.html">Отмена</a></div>
"""
    page("object-area.html", "О-5 Поляна у кордона", body, state="incomplete", active="objects",
         crumbs=[("Расчёты", "index.html"), (CALC, "calculation.html"), ("Туристские объекты", "calculation.html#objects"), ("О-5", None)])


# ---------- 04. Посетители, жители, кадры ----------

def p_area_data():
    soc = table(["Вопрос опроса", "Ответили «недоволен», чел.", "Коэффициент"],
                [[q, f'<input type="text" value="{v}" aria-label="{q}: недовольных, чел." class="w-4">', c]
                 for q, v, c in [("Удовлетворённость посещением", "96", "0,92"), ("Услуги и инфраструктура", "180", "0,85"),
                                 ("Действия администрации", "60", "0,95"), ("Плотность посетителей", "144", "0,88")]], num=(2,))
    socec = table(["Год", "Выдано разрешений на посещение"],
                  [[y, f'<input type="text" value="{n(v)}" aria-label="Разрешений в {y} году" class="w-6">'] for y, v in [("2023", "9 800"), ("2024", "10 700"), ("2025", "11 500")]])
    soccult = table(["Обращения за 2025 год", "С недовольством", "Всего", "Коэффициент"],
                    [["Жители: отношение к туризму", '<input type="text" value="4" aria-label="Обращения жителей с недовольством" class="w-4">', '<input type="text" value="25" aria-label="Обращения жителей всего" class="w-4">', "0,84"],
                     ["Туристы: гостеприимство жителей", '<input type="text" value="3" aria-label="Обращения туристов с недовольством" class="w-4">', '<input type="text" value="60" aria-label="Обращения туристов всего" class="w-4">', "0,95"]], num=(3,))
    body = f"""
<div class="page-head"><div><span class="section-label">Общие данные ООПТ</span><h1>Посетители, жители, кадры</h1>
<p class="lead">Вводятся один раз и применяются ко всем объектам расчёта. Статистика — за 2025 год, разрешения — за 2023–2025 годы.</p></div></div>
<div class="card">
<h2>Опрос посетителей</h2>
<div class="grid-2">{field("vis", "Посетителей в 2025 году", "11 500", "чел.", width="w-6", hint="По журналу учёта посещений")}
{radios("survey", "Проводился ли опрос посетителей?", [("Да", True), ("Нет", False, "Тогда социальный коэффициент целиком равен 0,9 (п. 19)")])}</div>
<div class="grid-2">{field("sdate", "Дата окончания опроса", "30.09.2025", width="w-6", hint="Не ранее 1 года до года расчёта")}
{field("sn", "Опрошено", "1 200", "чел.", width="w-6", ok="Выборка достаточна: при числе посетителей больше 10 000 нужно опросить не менее 1 000 человек (п. 19)")}</div>
{soc}
{computed("Социальный коэффициент", "0,653752", "Произведение четырёх коэффициентов опроса. Коэффициенты не округляются.",
          details("Формула и пункты", formula("Cf_soc = (1 − 96/1200) × (1 − 180/1200) × (1 − 60/1200) × (1 − 144/1200)\n       = 0,92 × 0,85 × 0,95 × 0,88 = 0,653752") + "<p class=small>Приложение 2 к приказу № 688, пп. 13–19.</p>"))}
<div class="source">Источник: отчёт об опросе посетителей от 30.09.2025</div>
</div>
<div class="card">
<h2>Разрешения на посещение</h2>
{socec}
{computed("Социально-экономический коэффициент", "1,078125", "Разрешений в 2025 году больше среднего за три года, поэтому коэффициент больше 1 и увеличивает ёмкость. Так устроена норма (п. 21, В-09).",
          details("Формула", formula("Cf_socec = 11 500 / ((9 800 + 10 700 + 11 500) / 3) = 11 500 / 10 666,67 = 1,078125")))}
<div class="source">Источник: журнал выдачи разрешений 2023–2025</div>
</div>
<div class="card">
<h2>Населённые пункты рядом</h2>
{radios("settl", "Есть ли населённые пункты в границах ООПТ или ближе 3 км от неё?", [("Да", True, None, field("settl-name", "Какие и на каком расстоянии", "пос. Лесной, 2 км", width="w-20")), ("Нет", False, "Тогда социокультурный коэффициент равен 1")])}
{soccult}
{computed("Социокультурный коэффициент", "0,798", "0,84 × 0,95", details("Пункты", "<p>Приложение 2 к приказу № 688, пп. 22–27.</p>"))}
<div class="source">Источник: журнал обращений граждан за 2025 год</div>
</div>
<div class="card">
<h2>Кадры и инфраструктура</h2>
<div class="grid-2">
{field("staff", "Штатная численность", "80", "ед.", width="w-4", hint="Основная деятельность учреждения")}
{field("staff-f", "Занято штатных единиц на 31.12.2025", "68", "ед.", width="w-4")}
{field("inf", "Объектов туристской инфраструктуры есть", "24", "шт.", width="w-4")}
{field("inf-p", "Нужно дополнительно по плану на 3 года", "6", "шт.", width="w-4", hint="По плану рекреационной деятельности")}
</div>
{computed("Коэффициент управленческой ёмкости", "0,68", "Обеспеченность кадрами 68 / 80 = 0,85 × обеспеченность инфраструктурой 24 / 30 = 0,8",
          details("Пункты", "<p>Приложение 1 к приказу № 688.</p>"))}
<div class="source">Источник: штатное расписание на 31.12.2025; план рекреационной деятельности</div>
</div>
{callout("neutral", "Если данных нет", "<p>Для этих коэффициентов действуют свои правила. ООПТ моложе 1 года — коэффициенты равны 1. Опросов не было и ООПТ старше 1 года — социальный коэффициент целиком равен 0,9 (п. 19), а не 0,9 по каждому вопросу. Значения 0,8 и 0,9 для экологических факторов (п. 12) сюда не переносятся.</p><p>У этой ООПТ (14 лет) все значения рассчитаны по данным.</p>")}
<div class="actions">{btn("Сохранить и вернуться к расчёту", "calculation.html")}<a href="calculation.html">Отмена</a></div>
"""
    page("area-data.html", "Посетители, жители, кадры", body, state="incomplete", active="area",
         crumbs=[("Расчёты", "index.html"), (CALC, "calculation.html"), ("Посетители, жители, кадры", None)])


# ---------- 05. Экологические факторы ----------

def p_eco():
    AP = ["Да", "Нет"]
    DS = ["Данные есть", "Данных нет", "Требуется уточнение"]

    def grp(gid, name, scope, status, value, body, open_=False):
        o = " open" if open_ else ""
        return (f'<details class="group" id="{gid}"{o}><summary>'
                f'<span class="group__name">{name}<span class="cell-sub">{scope}</span></span>'
                f'<span class="group__value">{value}</span>{status}</summary>'
                f'<div class="group__body">{body}</div></details>')

    def applic(name, ap, reason=None, ds=None):
        a = (f'<div class="field"><label for="{name}-ap">Применим к ООПТ?</label>'
             f'<div class="hint">Решает учреждение (п. 12 абз. 1). Неприменимый фактор не уменьшает коэффициент</div>'
             f'<select id="{name}-ap" class="inline">' + "".join(f"<option{' selected' if x == ap else ''}>{x}</option>" for x in AP) + "</select></div>")
        if reason:
            a += field(f"{name}-why", "Причина, по которой фактор неприменим", reason, width="w-full", hint="Попадёт в документ расчёта")
        if ds:
            a += (f'<div class="field"><label for="{name}-ds">Наличие данных</label>'
                  f'<div class="hint">Если данных нет, система присвоит нормативное значение по п. 12 — вводить его не нужно</div>'
                  f'<select id="{name}-ds" class="inline">' + "".join(f"<option{' selected' if x == ds else ''}>{x}</option>" for x in DS) + "</select></div>")
        return f'<div class="grid-2">{a}</div>' if not reason else a

    done = tag("done", "Заполнено")
    warn = tag("warn", "Проверьте причину")
    off = tag("muted", "Исключён учреждением")
    seasons = table(["Год", "Туристский сезон", "Дней сезона"],
                    [["2023", '<input type="text" value="01.06–28.09.2023" aria-label="Сезон 2023" class="w-10">', "120"],
                     ["2024", '<input type="text" value="01.06–01.10.2024" aria-label="Сезон 2024" class="w-10">', "123"],
                     ["2025", '<input type="text" value="01.06–01.10.2025" aria-label="Сезон 2025" class="w-10">', "123"],
                     {"cls": "total", "cells": ["Среднее", "вычислено", "122"]}], num=(2,))

    def lm_table(label, key, vals, avg):
        rows = [[y, d, inp(f"{label} {y}, дней", v)] for y, d, v in zip(["2023", "2024", "2025"], ["120", "123", "123"], vals)]
        rows.append({"cls": "total", "cells": ["Среднее", "122", avg]})
        return table(["Год", "Дней сезона", f"Дней {key}"], rows, num=(1, 2))

    erosion_l = table(["Маршрут", "Длина, м", "С эрозией, м"],
                      [["О-1 Экотропа «Озёрная»", n("6 000"), inp("О-1: с эрозией, м", "300")], ["О-2 «К водопаду»", n("8 000"), inp("О-2: с эрозией, м", "400")], ["О-3 «Хребтовый»", n("30 000"), inp("О-3: с эрозией, м", "1 500")],
                       {"cls": "total", "cells": ["Всего", n("44 000"), n("2 200")]}], num=(1, 2))
    erosion_a = table(["Площадной объект", "Площадь, м²", "С эрозией, м²"],
                      [["О-4 Визит-центр", "350", inp("О-4: с эрозией, м²", "0")], ["О-5 Поляна у кордона", n("900 000"), inp("О-5: с эрозией, м²", "90 035", "w-6")],
                       {"cls": "total", "cells": ["Всего", n("900 350"), n("90 035")]}], num=(1, 2))
    groups = "".join([
        grp("seasons", "Туристские сезоны 2023–2025", "Общие для пожароопасности и погоды: из дат считаются дни сезона", done, "в среднем 122 дня",
            seasons + '<div class="source">Источник: приказы о режиме посещения 2023–2025</div>'),
        grp("eco1", "Пожароопасность: закрытие доступа", "Данные ООПТ · п. 4", done, "0,926230",
            applic("eco1", "Да", ds="Данные есть") + lm_table("Пожароопасность", "с закрытым доступом", ["8", "10", "9"], "9")
            + computed("Пожароопасность", "0,926230", "1 − 9 / 122 · рассчитано по данным, п. 4")
            + '<div class="source">Источник: приказы о закрытии доступа 2023–2025</div>', open_=True),
        grp("eco2", "Неблагоприятная погода", "Данные ООПТ · п. 5", done, "0,950820",
            applic("eco2", "Да", ds="Данные есть") + lm_table("Погода", "с ограничением посещения", ["5", "7", "6"], "6")
            + computed("Неблагоприятная погода", "0,950820", "1 − 6 / 122 · рассчитано по данным, п. 5")),
        grp("eco3", "Затопление и подтопление", "Данные ООПТ — все объекты · п. 6", off, "не входит",
            applic("eco3", "Нет", reason="Затоплений на территории не бывает")),
        grp("eco4", "Эрозия", "Данные ООПТ — суммы по объектам · п. 7", done, "0,855",
            applic("eco4", "Да", ds="Данные есть")
            + '<p class="muted small">Протяжённость и площадь берутся из паспортов объектов расчёта. Вводятся только участки с эрозией. О-6 исключён из расчёта и в суммы не входит — допущение MVP, ждёт подтверждения (В-17).</p>'
            + f'<div class="grid-2">{erosion_l}{erosion_a}</div>'
            + computed("Эрозия", "0,855", "Маршруты: 1 − 2 200 / 44 000 = 0,95 · Площадные: 1 − 90 035 / 900 350 = 0,9 · 0,95 × 0,9 = 0,855. Одно значение для всех объектов (Р-07, В-02)")
            + '<div class="source">Источник: акт обследования маршрутов и площадок № 12 от 15.10.2025</div>'),
        grp("eco5", "Почвенный и растительный покров", "Данные ООПТ — площадные объекты · п. 8", warn, "не входит",
            applic("eco5", "Нет", reason="Мониторинг не ведётся")),
        grp("eco6", "Ландшафты", "Данные каждого объекта · п. 9", warn, "не входит",
            applic("eco6", "Нет", reason="Мониторинг не ведётся")),
        grp("eco7", "Водные объекты", "Данные каждого объекта · п. 10", tag("info", "По объектам — часть Б"), "по объектам",
            applic("eco7", "Да") + '<p class="small">Пробы вводятся по каждому объекту <a href="#objects">в части Б</a>.</p>'),
        grp("eco8", "Животный и растительный мир", "Данные каждого объекта · п. 11", warn, "не входит",
            applic("eco8", "Нет", reason="Мониторинг не ведётся")),
    ])
    origins = ('<p class="small muted">Значение коэффициента вручную не вводится. Возможное происхождение: рассчитано по данным · нормативное 0,8 — данных нет (ООПТ старше 3 лет) · '
               'нормативное 0,9 — ООПТ моложе 3 лет · решение специалиста — ровно 3 года · исключён учреждением · требуется уточнение данных (расчёт объекта остановлен).</p>')
    W = ["Применим", "Неприменим"]
    no_water = 'Неприменим'
    reason = '<span class="cell-sub">Причина: нет поверхностных водных объектов</span>'
    objs = table(["Объект", "Водные объекты: применим к объекту?", "Проб с превышением / всего", "Значение", "Экологический коэффициент объекта"],
                 [["О-1 Экотропа «Озёрная»", sel("О-1: водные объекты", "Применим", W) + '<span class="cell-sub">озеро в границах объекта</span>', '<span class="nowrap">' + inp("О-1: проб с превышением", "2", "w-3") + " / " + inp("О-1: всего проб", "8", "w-3") + "</span>", "0,75", "<strong>0,564734</strong><span class=cell-sub>0,926230 × 0,950820 × 0,855 × 0,75</span>"],
                  ["О-2 «К водопаду»", sel("О-2: водные объекты", no_water, W) + reason, "—", "не входит", "<strong>0,752979</strong><span class=cell-sub>0,926230 × 0,950820 × 0,855</span>"],
                  ["О-3 «Хребтовый»", sel("О-3: водные объекты", no_water, W) + reason, "—", "не входит", "<strong>0,752979</strong>"],
                  ["О-4 Визит-центр", sel("О-4: водные объекты", no_water, W) + reason, "—", "не входит", "<strong>0,752979</strong>"],
                  ["О-5 Поляна у кордона", sel("О-5: водные объекты", no_water, W) + reason, "—", "не входит", "<strong>0,752979</strong>"]], num=(3, 4))
    body = f"""
<div class="page-head"><div><h1>Экологические факторы</h1>
<p class="lead">Экологический коэффициент считается для каждого объекта: это произведение применимых факторов. Значения не вводятся вручную — их определяют применимость, исходные данные и возраст ООПТ.</p></div></div>
<section id="area" class="card">
<div class="card__head"><h2>А. Общие данные ООПТ — вводятся один раз</h2>{tag("done", "Готово")}</div>
<p>Перечень факторов определяет учреждение (п. 12 прил. 2 к приказу № 688). Применимы 4 из 8: 3 рассчитаны по данным ООПТ, водные объекты — по объектам. Исключены 4, у 3 из них нужно проверить причину.</p>
{callout("warn", "3 фактора исключены с причиной «мониторинг не ведётся»", "<p>Отсутствие наблюдений — это обычно «данных нет», а не «неприменим». Если фактор отражает специфику туризма на ООПТ, а данных нет, ему присваивается 0,8 (п. 12 абз. 3). «Неприменим» — фактор не отражает специфику туризма на этой ООПТ. Решает учреждение (п. 12 абз. 1); причина попадёт в документ расчёта.</p><div class=actions><a href='#eco5'>Почвенный покров</a><a href='#eco6'>Ландшафты</a><a href='#eco8'>Животный и растительный мир</a></div>")}
<div class="groups">{groups}</div>
{origins}
{details("Что будет, если по фактору нет данных", "<p>Возраст ООПТ на начало периода — 14 лет. Для ООПТ старше 3 лет каждому применимому фактору без данных присваивается 0,8 (п. 12 абз. 3). Значения перемножаются: четыре фактора без данных дают 0,8 × 0,8 × 0,8 × 0,8 = 0,4096.</p><p>Для ООПТ моложе 3 лет каждому применимому фактору присваивается 0,9 — даже если данные есть (абз. 2). Ровно 3 года нормой не охвачены: решение принимает специалист с обоснованием. Неприменимый фактор в произведение не входит и коэффициент не уменьшает.</p>")}
</section>
<section id="objects" class="card">
<div class="card__head"><h2>Б. Данные конкретных объектов</h2>{tag("done", "Готово")}</div>
<p class="muted">Здесь — только факторы, данные которых относятся к территории объекта. Общие данные ООПТ повторно не вводятся: они уже учтены в каждом коэффициенте ниже.</p>
{objs}
<div class="source">Источник для О-1: протокол испытаний проб воды № 31 от 12.08.2025</div>
{details("Как устроен экологический коэффициент объекта", formula("Cf_eco объекта = произведение применимых факторов\nО-1: 0,926230 × 0,950820 × 0,855 × 0,75 = 0,564734\nО-2…О-5: 0,926230 × 0,950820 × 0,855 = 0,752979") + "<p class=small>Приложение 2 к приказу № 688, пп. 2–12. Если пробы с превышением — все 100 %, фактор водных объектов равен 0,1, а не 0 (п. 10). Коэффициент применяется к каждому объекту один раз и к сумме по ООПТ повторно не применяется.</p>")}
</section>
<div class="actions">{btn("Сохранить и вернуться к расчёту", "calculation.html")}<a href="calculation.html">Отмена</a></div>
"""
    page("eco-factors.html", "Экологические факторы", body, state="incomplete", active="eco_area",
         crumbs=[("Расчёты", "index.html"), (CALC, "calculation.html"), ("Экологические факторы", None)])


# ---------- 10. Проверка исходных данных ----------

def p_check():
    sec = lambda title, rows, href: f'<div class="card"><div class="card__head"><h2>{title}</h2><a href="{href}">Изменить раздел</a></div>{summary_list(rows)}</div>'
    body = f"""
<div class="page-head"><div><h1>Проверьте исходные данные</h1>
<p class="lead">Перед расчётом система проверит полноту и допустимость значений. Результат будет предварительным, пока расчёт не зафиксирован.</p></div></div>
{callout("ok", "Ошибок нет", "<p>Все объекты можно рассчитать. О-6 исключён как объект вне допустимой туристской деятельности — охват остаётся полным (Р-18).</p>")}
{callout("warn", "1 предупреждение — не мешает расчёту", "<p>3 экологических фактора исключены с причиной «мониторинг не ведётся». Убедитесь, что это неприменимость, а не отсутствие данных. <a href='eco-factors.html#area'>Перейти к перечню факторов</a></p>")}
{sec("Параметры расчётного периода", [
        ("Период", "01.06–30.09.2026 · 122 дня", ("Изменить", "new-calculation.html")),
        ("Календарные сезоны", "лето 01.06–31.08 (92 дня), осень 01.09–30.09 (30 дней) → один интервал норм «лето–осень» <span class=muted>(вычислено, допущение Р-12)</span>", None),
        ("Фактический туристский сезон", "01.06–30.09.2026 · приказ о режиме посещения № 15 от 20.03.2026", ("Изменить", "new-calculation.html")),
        ("Охват", "Вся ООПТ", ("Изменить", "new-calculation.html")),
        ("Возраст ООПТ на 01.06.2026", "14 лет (создана 14.05.2012) <span class=muted>(вычислено)</span>", None)], "new-calculation.html")}
<div class="card"><div class="card__head"><h2>Туристские объекты</h2><a href="calculation.html#objects">Изменить раздел</a></div>
{table(OBJ_TABLE_HEAD, objects_rows(o6_excluded=True))}
<p class="small"><strong>Исключение О-6:</strong> вне допустимой туристской деятельности. Причина: заповедная зона национального парка, туризм не предусмотрен (табл. 4 приказа № 688, коэффициент зоны 0). <a href="calculation.html#objects">Изменить<span class="visually-hidden"> причину исключения О-6</span></a></p></div>
{sec("Экологические факторы ООПТ", [
        ("Применимы", "пожароопасность, неблагоприятная погода, эрозия, водные объекты", ("Изменить", "eco-factors.html#area")),
        ("Исключены учреждением", "затопление — «затоплений не бывает»; почвенный покров, ландшафты, животный и растительный мир — «мониторинг не ведётся»", ("Изменить", "eco-factors.html#area")),
        ("Пожароопасность и погода", "2023–2025: в среднем 9 и 6 дней из 122 · источники указаны", ("Изменить", "eco-factors.html#area")),
        ("Эрозия", "маршруты 2 200 из 44 000 м; площадные 90 035 из 900 350 м² · акт № 12 от 15.10.2025", ("Изменить", "eco-factors.html#area"))], "eco-factors.html#area")}
{sec("Посетители, жители, кадры", [
        ("Опрос посетителей", "1 200 из 11 500 посетителей, окончен 30.09.2025 · выборка достаточна", ("Изменить", "area-data.html")),
        ("Разрешения", "2023 — 9 800; 2024 — 10 700; 2025 — 11 500", ("Изменить", "area-data.html")),
        ("Населённые пункты", "пос. Лесной, 2 км · обращения жителей 4 из 25, туристов 3 из 60", ("Изменить", "area-data.html")),
        ("Кадры и инфраструктура", "занято 68 из 80 ед.; объектов 24, нужно ещё 6", ("Изменить", "area-data.html"))], "area-data.html")}
{sec("Экологические ограничения объектов", [
        ("Водные объекты", "О-1: 2 из 8 проб с превышением · протокол № 31 от 12.08.2025. О-2…О-5: неприменим — нет поверхностных водных объектов", ("Изменить", "eco-factors.html#objects"))], "eco-factors.html#objects")}
<div class="actions">{btn("Проверить и рассчитать", "result.html")}<a href="calculation.html">Вернуться к разделам</a></div>
"""
    page("check.html", "Проверка исходных данных", body, state="checking", active="check",
         crumbs=[("Расчёты", "index.html"), (CALC, "calculation.html"), ("Проверка исходных данных", None)])


# ---------- 06. Результат ----------

RESULT_ROWS = [
    ["О-1 Экотропа «Озёрная»", "Маршрут без ограничения времени", "43 920", "0,564734", "0,317636", "13 950", "9 486"],
    ["О-2 Маршрут «К водопаду»", "Маршрут с фиксированным временем", "16 104", "0,752979", "0,423514", "6 820", "4 637"],
    ["О-3 Маршрут «Хребтовый»", "Автономный многодневный маршрут", "7 808", "0,752979", "0,423514", "3 306", "2 248"],
    ["О-4 Визит-центр", "Площадной объект", "36 600", "0,752979", "0,423514", "15 500", "10 540"],
    ["О-5 Поляна у кордона", "Площадной объект", "9 760", "0,752979", "0,423514", "4 133", "2 810"],
]
RESULT_HEAD = ["Объект и способ расчёта", "Базовая ёмкость", "Экологический коэффициент", "Все коэффициенты, произведение", "Потенциальная ёмкость", "ПДРЕ объекта"]


def result_table(stale=False):
    rows = [[f'{r[0]}<span class="cell-sub">{r[1]}</span>'] + [n(x) for x in r[2:6]] + [f"<strong>{n(r[6])}</strong>"] for r in RESULT_ROWS]
    rows.append({"cls": "row-off", "cells": ["О-6 Тропа к гнездовьям", ("Исключён: вне допустимой туристской деятельности — заповедная зона, туризм не предусмотрен (Р-04). Охват не уменьшается (Р-18)", 5)]})
    total = f'<tr class="total"><th scope="row" colspan="5">ПДРЕ ООПТ — сумма по 5 объектам (п. 7 Правил)</th><td class="num">{n("29 721")}</td></tr>'
    return table(RESULT_HEAD, rows, num=(1, 2, 3, 4, 5), caption="По туристским объектам, чел. за период", foot=[total])


TRACE = table(["Шаг", "Подстановка", "До округления", "Результат", "Основание"],
              [["Способ расчёта", "вход открыт только в установленные часы → маршрут с фиксированным временем доступа", "—", "—", "пп. 15–16 Правил"],
               ["Групп в сутки, участок 1", "1 + ⌊2,0 × (9 − 4,0) / 1,0⌋", "11", "11", "п. 16 — округление вниз (норма)"],
               ["Базовая ёмкость", "11 × 12 × 122 / 1", n("16 104"), n("16 104"), "п. 15"],
               ["Экологический коэффициент", "0,926230 × 0,950820 × 0,855; водные объекты неприменимы", "0,752979", "не округляется", "прил. 2, пп. 2–12"],
               ["Все коэффициенты", "0,752979 × 0,653752 × 1,078125 × 0,798", "0,423514", "не округляется", "п. 10 Правил"],
               ["Потенциальная ёмкость", n("16 104 × 0,423514"), n("6 820,2718"), n("6 820"), "п. 10; вниз — Р-01"],
               ["ПДРЕ объекта", n("6 820 × 0,68"), n("4 637,6"), n("4 637"), "п. 8; вниз — Р-01"]], num=(2, 3))


def p_result():
    body = f"""
<div class="page-head"><div><h1>Результат расчёта</h1>
<div class="meta">{tag("progress", "Предварительный")}<span>Проверено 23.12.2026 в 14:32</span></div></div></div>
{callout("info", "Черновик не зафиксирован", "<p>Данные ещё можно изменить. Для отчётности используется только зафиксированный расчёт.</p>")}
<section class="answer" aria-labelledby="ans">
<div class="answer__label" id="ans">ПДРЕ национального парка «Демонстрационный» — предварительно</div>
<div class="answer__value">{n("29 721")} <small>человек за период 01.06–30.09.2026</small></div>
<dl class="facts">
<dt>Территория</dt><dd>ООПТ в целом: сумма по всем 5 объектам, где допустим туризм (п. 7 Правил). Исключений из-за недостатка данных нет, поэтому итог — ПДРЕ ООПТ (Р-18)</dd>
<dt>Исключено</dt><dd>1 объект — О-6 «Тропа к гнездовьям»: вне допустимой туристской деятельности (заповедная зона, Р-04). Охват не уменьшается</dd>
<dt>Период</dt><dd>122 дня; календарные сезоны лето и осень — один интервал норм (Р-12)</dd>
<dt>Методика</dt><dd>Правила, утв. ПП РФ от 31.10.2023 № 1811; приказ Минприроды России от 08.12.2025 № 688</dd>
<dt>Округление</dt><dd>До целого вниз. Для групп в сутки — норма (п. 16). Для базовой, потенциальной и предельной ёмкости — проектное решение Р-01, ждёт подтверждения (В-01)</dd>
<dt>Использование</dt><dd>После фиксации — обоснование значения ПДРЕ для отчётности. Фиксация подтверждает техническую корректность расчёта; установление ПДРЕ — полномочие уполномоченного органа (п. 4 Правил).</dd>
</dl>
</section>
<div class="card">{result_table()}</div>
<div class="grid-2">
<div class="card">
<h2>Что повлияло на результат</h2>
<p class="muted small">Коэффициенты, общие для всех объектов, — от сильного снижения к росту.</p>
{table(["Коэффициент", "Значение", "Почему такое"], [
        ["Социальный", "0,653752", "недовольство услугами — 15 % опрошенных"],
        ["Управленческая ёмкость", "0,68", "занято 68 из 80 ед.; инфраструктуры 24 из 30"],
        ["Социокультурный", "0,798", "обращения жителей 4 из 25"],
        ["Социально-экономический", "1,078125", "разрешений больше среднего — ёмкость растёт"]], num=(1,))}
<p class="small">Экологический коэффициент — по объектам: 0,752979; у О-1 ниже, 0,564734, из-за проб воды с превышением.</p>
</div>
<div class="card">
<h2>Принятые допущения</h2>
<ul>
<li>Р-01 — ёмкости округляются вниз (В-01)</li>
<li>Р-07 — эрозия по суммам ООПТ, одно значение для всех объектов (В-02); исключённый О-6 в суммы не входит (В-17)</li>
<li>Р-12 — календарные границы сезонов (В-05)</li>
<li>Р-04 — объект в заповедной зоне исключён как вне допустимой туристской деятельности (В-04); по Р-18 итог остаётся ПДРЕ ООПТ</li>
<li>Учреждение исключило 4 экологических фактора; причины — в документе расчёта</li>
</ul>
<p class="small muted">Все допущения печатаются в документе расчёта.</p>
</div></div>
<div class="card">
<h2>Объяснение вычислений</h2>
{select("trace-obj", "Показать шаги для объекта", "О-2 Маршрут «К водопаду»", options=[r[0] for r in RESULT_ROWS], width="w-20")}
{details("Шаги расчёта О-2 — значения до и после округления", TRACE + "<p class=small>Коэффициенты показаны с 6 знаками; в расчёте используются точные значения. Источники: паспорт маршрута № 4 от 12.03.2025; акт обследования № 12 от 15.10.2025; отчёт об опросе от 30.09.2025.</p>", open_=True)}
</div>
<div class="card">
<h2>Фиксация</h2>
<p>Проверка пройдена: ошибок нет, все исключения с причинами, источники данных указаны, решений специалиста не требуется.</p>
<p>После фиксации расчёт нельзя изменить. Изменения — только в новом расчёте, созданном копией.</p>
<div class="actions">{btn("Зафиксировать расчёт", "finalized.html")}{btn("Изменить данные", "check.html", "secondary")}<a href="stale.html">Что будет при изменении данных после проверки</a></div>
</div>
"""
    page("result.html", "Результат расчёта", body, state="result", active="result",
         crumbs=[("Расчёты", "index.html"), (CALC, "calculation.html"), ("Результат", None)])


# ---------- 11. Зафиксирован: документ ----------

def p_final():
    doc_rows = [[r[0].split(" ", 1)[0], n(r[2]), n(r[5]), n(r[6])] for r in RESULT_ROWS]
    paper = f"""
<article class="paper" aria-label="Предпросмотр документа расчёта, страница 1">
<h2>Расчёт предельно допустимой рекреационной ёмкости</h2>
<p style="text-align:center">ФГБУ «Национальный парк „Демонстрационный“» · расчёт № 7</p>
<h3>1. Общие сведения</h3>
<table><tbody>
<tr><th scope="row">ООПТ</th><td>Национальный парк «Демонстрационный», создан 14.05.2012</td></tr>
<tr><th scope="row">Охват</th><td>ООПТ в целом; туристских объектов 6, рассчитано 5, исключён 1 — вне допустимой туристской деятельности</td></tr>
<tr><th scope="row">Расчётный период</th><td>01.06–30.09.2026, 122 дня; интервал норм «лето–осень» (Р-12)</td></tr>
<tr><th scope="row">Методика</th><td>Правила, утв. ПП РФ от 31.10.2023 № 1811; приказ Минприроды России от 08.12.2025 № 688 (в силе с 21.02.2026)</td></tr>
<tr><th scope="row">Версии</th><td>методика RF-1811-2023__MNR-688-2025; алгоритм pdre-core 1.0.0; округление floor_bcc_pcc_rcc</td></tr>
</tbody></table>
<h3>2. Итог, чел. за период</h3>
{table(["Объект", "Базовая", "Потенциальная", "ПДРЕ"], doc_rows, num=(1, 2, 3), foot=[f'<tr class="total"><th scope="row" colspan="3">ПДРЕ ООПТ (п. 7)</th><td class="num">{n("29 721")}</td></tr>'])}
<p>Исключён: О-6 «Тропа к гнездовьям» — вне допустимой туристской деятельности (заповедная зона, туризм не предусмотрен, Р-04). Объектов, исключённых из-за недостатка данных, нет — итог является ПДРЕ ООПТ (Р-18).</p>
<h3>Далее в документе</h3>
<ol start="3">
<li>Исходные данные с единицами и источниками</li>
<li>Поправочные коэффициенты, их происхождение и пункты актов</li>
<li>Основания нормативных значений и решения специалиста</li>
<li>Промежуточные вычисления до и после округления</li>
<li>Принятые толкования Р-xx и открытые вопросы</li>
</ol>
<div class="paper__foot"><span>Зафиксирован 23.12.2026 в 14:40 · Иванова А. П.</span><span>Страница 1</span></div>
</article>"""
    body = f"""
<div class="page-head"><div><h1>Расчёт № 7 зафиксирован</h1>
<div class="meta">{tag("final", "Зафиксирован")}<span>23.12.2026 в 14:40 · Иванова А. П.</span></div></div></div>
{callout("ok", None, f"<p><strong>ПДРЕ ООПТ: {n('29 721')} человек за период 01.06–30.09.2026.</strong> Расчёт больше не меняется: сохранены все исходные данные, результат и версии методики и алгоритма. Повторный расчёт по сохранённым данным даёт тот же результат.</p>")}
{callout("neutral", "Фиксация — не утверждение", "<p>Зафиксированный расчёт — обоснование значения ПДРЕ. Устанавливает ПДРЕ уполномоченный орган (п. 4 Правил). Значение используется в разделе 3 плана рекреационной деятельности национального парка (ПП № 1407).</p>")}
<div class="card">
<h2>Документ расчёта</h2>
<p>Оба файла формируются из зафиксированного расчёта и содержат одинаковые данные.</p>
<div class="actions">{btn("Скачать PDF", "#")}{btn("Скачать XLSX", "#", "secondary")}{btn("Создать копию для изменения", "#", "secondary")}</div>
<p class="btn-note">Система не отправляет документ в Минприроды. Форма документа, подписание и канал передачи не утверждены (В-13) — передайте документ в порядке, принятом в учреждении.</p>
</div>
<h2>Предпросмотр PDF</h2>
{paper}
"""
    page("finalized.html", "Расчёт зафиксирован", body, state="final", active="fix",
         crumbs=[("Расчёты", "index.html"), (CALC, "calculation.html"), ("Фиксация и документ", None)])


# ---------- 12. Результат устарел ----------

def p_stale():
    rows = [[f'{r[0]}<span class="cell-sub">{r[1]}</span>'] + [n(x) for x in r[2:6]] + [n(r[6])] for r in RESULT_ROWS]
    t = table(RESULT_HEAD, rows, num=(1, 2, 3, 4, 5), caption="Значения по данным до изменения — не использовать")
    body = f"""
<div class="page-head"><div><h1>Результат расчёта</h1>
<div class="meta">{tag("warn", "Результат устарел")}<span>Проверено 23.12.2026 в 14:32 · данные изменены в 15:10</span></div></div></div>
<div class="error-summary" role="alert" tabindex="-1"><h2>Результат не соответствует текущим данным</h2>
<p>После проверки изменились исходные данные. Сравнение с данными, сохранёнными при проверке в 14:32:</p>
<ul><li><a href="object-route.html#gs">Паспорт О-2 «К водопаду»: средний размер группы 12 → 14 чел.</a> <span class="muted">Последнее изменение паспорта: Иванова А. П., 23.12.2026 в 15:10</span></li></ul>
<p class="small">Паспорт общий: изменение затронуло также черновик расчёта № 8.</p></div>
<section class="answer answer--stale" aria-labelledby="ans">
<div class="answer__label" id="ans">ПДРЕ по данным до изменения — устарело</div>
<div class="answer__value"><s>{n("29 721")}</s> <small>человек за период 01.06–30.09.2026</small></div>
<p class="muted">Новое значение появится после повторной проверки. Фиксация недоступна, пока результат устарел.</p>
<div class="actions">{btn("Проверить и рассчитать заново", "check.html")}<a href="object-route.html">Посмотреть изменённый паспорт</a></div>
</section>
<div class="card">{t}</div>
<div class="card"><h2>Фиксация</h2>
<div class="actions">{btn("Зафиксировать расчёт", disabled=True)}<span class="btn-note">Недоступно: результат устарел. Сначала проверьте и рассчитайте заново.</span></div></div>
"""
    page("stale.html", "Результат устарел", body, state="stale", active="result",
         crumbs=[("Расчёты", "index.html"), (CALC, "calculation.html"), ("Результат", None)])


# ---------- 07. Каталог состояний ----------

def p_states():
    def case(cid, title, kind, body):
        return f'<div class="card"><div class="case-id">{cid}</div>{callout(kind, title, body)}</div>'
    decision = (radios("age3", "Какое правило применить?", [
        ("Как к ООПТ моложе 3 лет: 0,9 каждому применимому фактору", False),
        ("Как к ООПТ старше 3 лет: по данным, без данных — 0,8", True)]) +
        '<div class="field"><label for="why">Обоснование</label><div class="hint" id="why-hint">Обязательно. Решение и обоснование попадут в документ расчёта</div>'
        '<textarea id="why" aria-describedby="why-hint">Решение научно-технического совета № 5 от 10.12.2026</textarea></div>')
    err_field = field("td1", "Время прохождения участка 1 с остановками", "4", "ч", width="w-4",
                      error="Время прохождения участка (4 ч) больше, чем маршрут открыт (3 ч): группа не успеет пройти участок до закрытия. Проверьте время работы маршрута или время прохождения.")
    empty_field = field("gs2", "Средний размер группы, включая сопровождающих", "", "чел.", width="w-4",
                        hint="Из журнала учёта групп за прошлый сезон", error="Укажите средний размер группы — без него нельзя рассчитать базовую ёмкость маршрута.")
    exclude = (radios("exkind", "Почему объект исключается из расчёта?", [
        ("Вне допустимой туристской деятельности — доступно, только если расчёт невозможен по зоне (Р-04)", False),
        ("Недостаточно данных — итог станет частичным", True)]) +
        '<div class="field"><label for="exwhy">Причина</label><div class="hint" id="exwhy-hint">Обязательно. Попадёт в документ расчёта</div>'
        '<textarea id="exwhy" aria-describedby="exwhy-hint">Нет паспорта маршрута 2026 года</textarea></div>')
    body = f"""
<div class="crumbs"><a href="index.html">Расчёты</a> / Состояния интерфейса</div>
<h1>Ошибки, предупреждения и невозможность расчёта</h1>
<p class="lead">Каждое сообщение отвечает на три вопроса: что не так, почему (пункт акта) и что сделать. Коды — особые случаи из контрольных примеров.</p>
<div class="error-summary" role="alert" tabindex="-1"><h2>Есть проблемы: 2</h2><ul>
<li><a href="#td1">Время прохождения участка 1 (4 ч) больше, чем маршрут открыт (3 ч)</a></li>
<li><a href="#gs2">Укажите средний размер группы</a></li></ul></div>
<div class="state-grid">
<div class="card"><div class="case-id">С-5 · ошибка у поля</div>{err_field}</div>
<div class="card"><div class="case-id">Не заполнено обязательное поле</div>{empty_field}</div>
</div>
<h2>Расчёт невозможен — объект не получает ноль</h2>
<div class="state-grid">
{case("С-4", "Заповедная зона: туризм не предусмотрен", "error", "<p>Коэффициент зоны 0 (табл. 4 приказа № 688), норма площади на посетителя не определена. Исправьте зону, если она указана ошибочно, или исключите объект как находящийся вне допустимой туристской деятельности: охват останется полным (Р-18).</p>")}
{case("С-13", "Способ расчёта не установлен Правилами", "error", "<p>Многодневный маршрут с одним входом, большой протяжённости, без ограничения времени: ни один из пп. 14, 15, 17 не применим. Уточните характеристики или дождитесь разъяснения (В-11).</p>")}
{case("С-12", "Деление на ноль: разрешений не выдавалось", "error", "<p>Среднее число разрешений за 2023–2025 годы равно 0, социально-экономический коэффициент не определён (п. 20). Проверьте журнал разрешений.</p>")}
{case("С-18", "Требуется уточнение данных", "warn", "<p>Пожароопасность: дней с закрытым доступом (130) больше, чем дней туристского сезона (122). Данные фактора требуют уточнения, поэтому объекты, к которым он применяется, не рассчитываются — здесь это все объекты ООПТ. Фиксация недоступна. Проверьте приказы о закрытии и даты сезона 2024 года.</p>")}
</div>
<h2>Нормативные значения и решения специалиста</h2>
<div class="state-grid">
{case("С-2", "Применим, данных нет — нормативное значение", "info", "<p>Эрозия применима, данных нет. ООПТ старше 3 лет → 0,8 (п. 12 абз. 3). В документе будет отмечено «нормативное значение: данных нет». Акт обследования маршрутов даст точное значение.</p>")}
{case("С-11", "Выборка опроса недостаточна", "error", "<p>Опрошено 800 из 11 500 посетителей; при числе посетителей больше 10 000 нужно не менее 1 000 (п. 19). Опрос нельзя использовать. Укажите другой опрос или отметьте «опросы, отвечающие требованиям, не проводились» — тогда социальный коэффициент 0,9 (Р-08).</p>")}
<div class="card"><div class="case-id">С-16 · требуется решение специалиста</div>{callout("warn", "Ровно 3 года со дня создания ООПТ", "<p>ООПТ создана 01.06.2023, период начинается 01.06.2026. Пункт 12 говорит о «менее трёх» и «более трёх» лет — этот день нормой не охвачен (В-12). Пока решения нет, фиксация недоступна.</p>")}{decision}</div>
{case("С-14", "Сезоны с разными нормами: сумма по интервалам", "warn", "<p>Период 01.04–30.09, О-5 в особо охраняемой зоне: весна 61 день (коэффициент сезона 2) и лето–осень 122 дня (1,5). Базовая ёмкость = 3 660 + 9 760 = 13 420, одно округление в конце (Р-12б). Способ не подтверждён нормой (В-16): результат помечается и попадает в документ.</p>")}
</div>
<h2>Исключение объекта: полный и частичный итог (Р-18)</h2>
<div class="state-grid">
<div class="card"><div class="case-id">Выбор вида исключения · О-3</div>{exclude}</div>
<div class="card"><div class="case-id">С-23 · итог частичный</div>{callout("warn", "Сумма по 4 из 5 действующих объектов — не ПДРЕ ООПТ", "<p>О-3 «Хребтовый» исключён: недостаточно данных (нет паспорта маршрута 2026 года). Итог 27 473 чел. — сумма по О-1, О-2, О-4, О-5. Он не называется ПДРЕ ООПТ ни на экране, ни в документе (Р-18). Эрозия считается без О-3: по маршрутам 1 − 700 / 14 000 = 0,95 — значение не изменилось.</p>")}
<div class="answer answer--partial"><div class="answer__label">Сумма ПДРЕ по 4 из 5 действующих объектов — предварительно</div><div class="answer__value">{n("27 473")} <small>человек за период 01.06–30.09.2026</small></div></div></div>
{case("С-22", "Разрешений в последнем году 0: коэффициент равен 0", "warn", "<p>Разрешения 2023–2025: 100, 100, 0. Среднее 66,67 больше нуля, поэтому деления на ноль нет. Социально-экономический коэффициент 0 / 66,67 = 0 (п. 20: нижней границы нет), ПДРЕ всех объектов — 0. Расчёт возможен; проверьте журнал разрешений 2025 года.</p>")}
</div>
<div class="card"><h2>Фиксация заблокирована</h2>
<ul><li>О-6: расчёт невозможен — исключите объект как находящийся вне допустимой туристской деятельности или исправьте зону</li>
<li>О-2: не указан средний размер группы</li>
<li>Пожароопасность: требуется уточнение данных</li>
<li>Возраст ровно 3 года: нужно решение специалиста</li></ul>
<div class="actions">{btn("Зафиксировать расчёт", disabled=True)}<a href="#td1">Перейти к первой проблеме</a></div></div>
"""
    page("states.html", "Состояния интерфейса", body)


def main():
    p_list()
    p_new()
    p_overview()
    p_route()
    p_area_object()
    p_area_data()
    p_eco()
    p_check()
    p_result()
    p_final()
    p_stale()
    p_states()
    print("ok")


if __name__ == "__main__":
    main()
