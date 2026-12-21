# Структура базы данных

СУБД — PostgreSQL 16 (JSONB, частичные индексы, `CHECK`-ограничения; PostGIS — опционально, см. «Расширения»). ORM — Django 5.x. Ниже — ER-диаграмма, затем описание таблиц и Django-моделей (без кода).

## 1. Django-приложения

| Приложение | Назначение | Модели |
|---|---|---|
| `accounts` | Организации, пользователи, роли | `Organization`, `User` |
| `registry` | Реестр ООПТ и туристских объектов | `ProtectedArea`, `FunctionalZone`, `TouristObject`, `RouteSegment`, `InfrastructureItem` |
| `norms` | Нормативка и версионируемые справочники | `NormativeAct`, `MethodologyVersion`, `AreaNorm`, `ZoneCoefficient`, `SeasonCoefficient`, `LimitingFactor` |
| `stats` | Многолетние первичные данные ООПТ | `VisitorSurvey`, `PermitStat`, `AppealStat` |
| `calculations` | Расчёты и их результаты | `Calculation`, `CalculationObject`, `FactorValue`, `ManagementInput`, `StatusTransition`, `ExportFile` |
| `evidence` | Подтверждающие документы | `Document`, `EvidenceLink` |
| `audit` | Журнал изменений | `AuditEvent` (или `django-simple-history`) |

Движок расчёта (`pdre_engine`) — отдельный пакет без зависимостей от Django: на вход — словарь входных данных, на выход — результаты и «трасса» (формула, подставленные значения, пункт НПА). Модели только сохраняют вход и выход.

## 2. ER-диаграмма

```mermaid
erDiagram
    Organization ||--o{ User : "сотрудники"
    Organization ||--o{ ProtectedArea : "управляет"
    ProtectedArea ||--o{ FunctionalZone : "делится на"
    ProtectedArea ||--o{ TouristObject : "содержит"
    FunctionalZone ||--o{ TouristObject : "расположен в"
    TouristObject ||--o{ RouteSegment : "участки p"
    AreaNorm |o--o{ TouristObject : "норма An"
    ProtectedArea ||--o{ InfrastructureItem : "инфраструктура"
    ProtectedArea ||--o{ VisitorSurvey : "опросы"
    ProtectedArea ||--o{ PermitStat : "разрешения по годам"
    ProtectedArea ||--o{ AppealStat : "обращения по годам"

    NormativeAct }o--o{ MethodologyVersion : "основание"
    MethodologyVersion ||--o{ AreaNorm : "табл. 1-3"
    MethodologyVersion ||--o{ ZoneCoefficient : "табл. 4 Iz"
    MethodologyVersion ||--o{ SeasonCoefficient : "табл. 5 Is"
    MethodologyVersion ||--o{ LimitingFactor : "перечень факторов"

    ProtectedArea ||--o{ Calculation : "расчёты"
    MethodologyVersion ||--o{ Calculation : "по версии"
    Calculation |o--o| Calculation : "предыдущий"
    Calculation ||--o{ CalculationObject : "объекты"
    TouristObject ||--o{ CalculationObject : "в расчётах"
    Calculation ||--|| ManagementInput : "MC"
    Calculation ||--o{ FactorValue : "коэффициенты"
    CalculationObject |o--o{ FactorValue : "для объекта"
    LimitingFactor ||--o{ FactorValue : "фактор"
    Calculation ||--o{ StatusTransition : "история статусов"
    Calculation ||--o{ ExportFile : "выгрузки"
    User ||--o{ StatusTransition : "автор"

    Document ||--o{ EvidenceLink : "подтверждает"
    FactorValue ||--o{ EvidenceLink : "обосновано"

    Organization {
        bigint id PK
        varchar name
        varchar inn UK
    }
    User {
        bigint id PK
        bigint organization_id FK
        varchar role "executor|approver|org_admin|viewer"
    }
    ProtectedArea {
        bigint id PK
        bigint organization_id FK
        varchar name
        varchar category "national_park|reserve|..."
        date established_on
        bool has_settlements_3km
        varchar natural_zone_code
    }
    FunctionalZone {
        bigint id PK
        bigint protected_area_id FK
        varchar zone_type "strict|specially_protected|recreational|..."
    }
    TouristObject {
        bigint id PK
        bigint protected_area_id FK
        bigint zone_id FK
        bigint area_norm_id FK
        varchar kind "area|linear"
        varchar route_mode "no_limit|fixed_time|autonomous"
        numeric area_m2 "A"
        numeric open_hours "T или Ts"
        numeric avg_stay_hours "Td"
        int group_size "GS"
        int days_on_route "tp"
    }
    RouteSegment {
        bigint id PK
        bigint tourist_object_id FK
        smallint seq "p"
        numeric length_km "DTp"
        numeric group_gap_km "DGp"
        numeric duration_h "Tdp"
        numeric speed_kmh "vp"
    }
    Calculation {
        bigint id PK
        bigint protected_area_id FK
        bigint methodology_version_id FK
        smallint year
        varchar period_unit
        int period_days "t"
        varchar season
        varchar status
        int rcc_total
        jsonb snapshot
    }
    CalculationObject {
        bigint id PK
        bigint calculation_id FK
        bigint tourist_object_id FK
        varchar formula "qs|qp1|qp2|qp3"
        numeric au
        numeric rf
        int bcc
        numeric cf_product
        int pcc
        int rcc
        jsonb trace
    }
    FactorValue {
        bigint id PK
        bigint calculation_id FK
        bigint calculation_object_id FK "NULL = уровень ООПТ"
        bigint limiting_factor_id FK
        numeric lm_a
        numeric tm_a
        numeric lm_b
        numeric tm_b
        numeric value
        varchar mode
    }
    ManagementInput {
        bigint id PK
        bigint calculation_id FK
        numeric staff_actual
        numeric staff_planned
        int infra_real
        int infra_plan
        numeric mc
    }
```

## 3. Таблицы и модели

Общие поля всех моделей (абстрактная `TimeStampedModel`): `created_at`, `updated_at`, `created_by` (FK `User`, null). Первичные ключи — `BigAutoField`. Десятичные коэффициенты — `DecimalField(max_digits=8, decimal_places=4)`; ёмкости — `PositiveIntegerField`.

### 3.1. `accounts`

**Organization — учреждение (ФГБУ)**

| Поле | Тип Django | Описание |
|---|---|---|
| name | CharField(255) | Полное наименование |
| short_name | CharField(100) | Краткое |
| inn | CharField(12), unique | ИНН |
| ministry_department | CharField(255), blank | Ведомство, в ведении которого (обычно Минприроды) |

**User — пользователь** (наследник `AbstractUser`)

| Поле | Тип | Описание |
|---|---|---|
| organization | FK → Organization, PROTECT | Учреждение |
| role | CharField(choices) | `executor` — исполнитель расчёта, `approver` — утверждающий (директор / зам.), `org_admin` — администратор учреждения, `viewer` — наблюдатель (в т.ч. представитель министерства) |
| position | CharField(255) | Должность (выводится в отчёт) |

Права реализуются группами Django + проверка `organization` во всех querysets (изоляция данных учреждений).

### 3.2. `registry`

**ProtectedArea — ООПТ**

| Поле | Тип | Описание |
|---|---|---|
| organization | FK → Organization | Управляющее учреждение |
| name | CharField(255) | Например, «Национальный парк „Лосиный остров“» |
| category | CharField(choices) | `national_park`, `state_reserve` (заповедник), `federal_refuge` (заказник), `natural_monument`, `dendro_park`, `other` — влияет на выбор Iz/Is |
| established_on | DateField | Дата создания — для правил «моложе 1/3 лет» |
| has_settlements_3km | BooleanField | Населённые пункты в границах или ≤ 3 км — включает Cf_soccult |
| natural_zone_code | CharField(choices), blank | Природная зона по кадастру (табл. 2 Прил. 3) |
| cadastre_number | CharField(50), blank | Номер в госкадастре ООПТ |
| boundary_geojson | JSONField, null | Контур для карты (только просмотр) |

**FunctionalZone — функциональная зона / участок**

| Поле | Тип | Описание |
|---|---|---|
| protected_area | FK → ProtectedArea, CASCADE | |
| zone_type | CharField(choices) | `strict` (заповедная / без вмешательства), `specially_protected` (особо охраняемая), `recreational`, `cultural_heritage`, `economic`, `traditional_use`, `partial_use` (заповедник: хоз. использования), `biosphere_polygon`, `other` |
| name | CharField(255) | |
| area_ha | DecimalField | |

**TouristObject — туристский объект**

| Поле | Тип | Описание |
|---|---|---|
| protected_area | FK → ProtectedArea | |
| zone | FK → FunctionalZone, PROTECT | Даёт Iz и Is |
| code | CharField(30) | Внутренний код, уникален в пределах ООПТ (`UniqueConstraint`) |
| name | CharField(255) | |
| kind | CharField(choices) | `area` — площадной, `linear` — маршрут (п. 2 ПП 1811) |
| route_mode | CharField(choices), null | Только для `linear`: `no_limit` (п. 14), `fixed_time` (п. 15–16), `autonomous` (п. 17) |
| route_days_type | CharField(choices), null | `one_day`, `multi_day`, `autonomous_multi_day` — справочно для отчёта |
| area_norm | FK → AreaNorm, null | Норма An (для площадных; для маршрутов не нужна) |
| area_m2 | DecimalField, null | A |
| open_hours | DecimalField, null | T (площадной) или Ts (маршрут), ч |
| avg_stay_hours | DecimalField, null | Td, ч (площадной) |
| group_size | PositiveSmallIntegerField, null | GS |
| days_on_route | PositiveSmallIntegerField, default 1 | tp |
| track_geojson | JSONField, null | Трек/контур |
| is_active | BooleanField | Используется ли в туризме |

`CheckConstraint`: для `kind=area` обязательны `area_m2`, `open_hours`, `avg_stay_hours`; для `kind=linear` — `route_mode`, `group_size`. Длина маршрута — вычисляемое свойство (сумма участков).

**RouteSegment — однодневный участок p маршрута**

| Поле | Тип | Описание |
|---|---|---|
| tourist_object | FK → TouristObject, CASCADE | |
| seq | PositiveSmallIntegerField | p; уникален в пределах объекта |
| name | CharField(255), blank | «День 1: кордон — озеро» |
| length_km | DecimalField | DTp |
| group_gap_km | DecimalField | DGp |
| duration_h | DecimalField | Tdp (с остановками) |
| speed_kmh | DecimalField, null | vp; если пусто — DTp / Tdp |

**InfrastructureItem — объект рекреационной инфраструктуры** (для МРИ)

| Поле | Тип | Описание |
|---|---|---|
| protected_area | FK | |
| infra_type | CharField(choices) | экотропа-настил, визит-центр, стоянка, туалет, информационный щит, смотровая площадка, … |
| name | CharField | |
| state | CharField(choices) | `existing` (в N_real) / `planned` (в N_plan) |
| planned_year | PositiveSmallIntegerField, null | Для планируемых — горизонт 3 года |
| quantity | PositiveIntegerField, default 1 | |
| basis_document | FK → evidence.Document, null | План рекреационной деятельности и т. п. |

### 3.3. `norms` — версионируемые справочники

**NormativeAct**: `kind` (федеральный закон / постановление / приказ), `number`, `date`, `title`, `url`, `registered_minjust` (номер и дата), `valid_from`, `valid_to`.

**MethodologyVersion** — набор правил, по которым выполнен расчёт.

| Поле | Тип | Описание |
|---|---|---|
| name | CharField | «ПП 1811 + Приказ 688 (ред. от 08.12.2025)» |
| acts | M2M → NormativeAct | |
| valid_from / valid_to | DateField | |
| rounding_rule | CharField(choices) | `floor_each_level` (по умолчанию) / `round_final` |
| settings | JSONField | Значения по умолчанию (0,9 / 0,8 / 1 / 0,1), пороги выборки опросов (10 %, 1 000) — чтобы новая редакция приказа не требовала миграции кода |
| is_current | BooleanField | Частичный уникальный индекс: только одна текущая |

**AreaNorm** — нормы An (табл. 1–3 Прил. 3): `methodology_version`, `table_no` (1/2/3), `code`, `name`, `value_m2`, `unit_note` («на каждого проживающего», «пляжной полосы»), `attrs` (JSONField: порода, возраст, тип почв для табл. 3; природная зона для табл. 2).

**ZoneCoefficient** — Iz (табл. 4): `methodology_version`, `pa_category`, `zone_type`, `value`. Уникальность по трём первым полям.

**SeasonCoefficient** — Is (табл. 5): `methodology_version`, `pa_category`, `zone_type`, `season` (`spring|summer|autumn|winter|all`), `value`.

**LimitingFactor** — каталог факторов (Прил. 2): `methodology_version`, `code` (`eco1`…`eco8`, `soc_satisfaction`, `soc_service`, `soc_management`, `soc_density`, `socec`, `soccult1`, `soccult2`), `group` (`eco|soc|socec|soccult`), `name`, `formula_kind` (`one_minus_ratio`, `product_two_ratios`, `ratio`), `level` (`object|area`), `clause` («Прил. 2 п. 4»), `lm_label`, `tm_label`, `lm_unit`, `is_mandatory`.

Справочники загружаются фикстурой/миграцией данных (data migration) для каждой версии методики; редактирование — только суперпользователем.

### 3.4. `stats` — многолетние первичные данные

Хранятся отдельно от расчёта, чтобы использовать их повторно (средние «за последние 3 года»).

- **VisitorSurvey**: `protected_area`, `date_from`, `date_to`, `visitors_last_year`, `respondents`, `dissatisfied_experience` (Lm9), `dissatisfied_service` (Lm10), `dissatisfied_management` (Lm11), `dissatisfied_density` (Lm12), `source_document`. Свойство «выборка достаточна» — `respondents ≥ 10 % visitors` или `≥ 1000` при `visitors > 10 000`.
- **PermitStat**: `protected_area`, `year`, `permits_count`; уникальность (`protected_area`, `year`).
- **AppealStat**: `protected_area`, `year`, `residents_total` (Tm13), `residents_negative` (Lm13), `tourists_total` (Tm14), `tourists_negative` (Lm14).

### 3.5. `calculations`

**Calculation — расчёт ПДРЕ ООПТ**

| Поле | Тип | Описание |
|---|---|---|
| protected_area | FK, PROTECT | |
| methodology_version | FK → MethodologyVersion, PROTECT | Фиксируется при создании |
| year | PositiveSmallIntegerField | Год расчёта (данные — на 31.12 предыдущего) |
| reason | CharField(choices) | `scheduled` (плановый, ≤ 5 лет) / `state_change` (изменение состояния объектов) |
| period_unit | CharField(choices) | `day`, `month`, `season`, `year` |
| period_days | PositiveIntegerField | t |
| season | CharField(choices) | Для выбора Is |
| status | CharField(choices) | `draft` → `review` → `approved` → `submitted`; `archived` |
| rcc_total | PositiveIntegerField, null | ПДРЕ ООПТ (Σ) |
| previous | FK → self, null | Для сравнения |
| snapshot | JSONField | Полный снимок входных данных на момент утверждения |
| engine_version | CharField | Версия пакета `pdre_engine` |
| approved_by / approved_at | FK User / DateTime | |
| submitted_at, outgoing_number | DateTime / CharField | Реквизиты письма в Минприроды |

Ограничения: уникальный частичный индекс «один неархивный расчёт на (ООПТ, год)». После `approved` запись и все дочерние — только чтение (проверка в сервисном слое + запрет в админке).

**CalculationObject — объект в составе расчёта**

| Поле | Тип | Описание |
|---|---|---|
| calculation | FK, CASCADE | |
| tourist_object | FK, PROTECT | |
| included | BooleanField | Можно исключить объект с обоснованием |
| formula | CharField(choices) | `qs`, `qp1`, `qp2`, `qp3` |
| inputs | JSONField | Копия параметров объекта и участков на момент расчёта |
| au, rf | DecimalField, null | Промежуточные |
| bcc | PositiveIntegerField | БЕ |
| cf_eco, cf_product | DecimalField | |
| pcc | PositiveIntegerField | ПЕ |
| rcc | PositiveIntegerField | ПДРЕ объекта |
| closed_reason | CharField, blank | Например, «Iz = 0: заповедная зона» |
| trace | JSONField | Шаги: формула, значения, пункт НПА — источник для экрана «Итог» и отчёта |

**FactorValue — значение поправочного коэффициента**

| Поле | Тип | Описание |
|---|---|---|
| calculation | FK, CASCADE | |
| calculation_object | FK, null | `NULL` — коэффициент уровня ООПТ (soc, socec, soccult) |
| limiting_factor | FK → LimitingFactor | |
| lm_a, tm_a | DecimalField, null | Lm/Tm (для двухчастных — линейная / синантропные) |
| lm_b, tm_b | DecimalField, null | Вторая часть (площадная / исчезнувшие) |
| mode | CharField(choices) | `calculated`, `default_new_area` (0,9 / 1), `default_no_data` (0,8 / 0,9), `not_applicable` (=1), `special_rule` (0,1 для eco7) |
| value | DecimalField(8,4) | Итоговое значение |
| justification | TextField, blank | Обязательно при `default_*` и при значении > 1 |

`CheckConstraint`: `lm ≤ tm`, `tm > 0`. Уникальность (`calculation`, `calculation_object`, `limiting_factor`) с `nulls_distinct=False` (PostgreSQL 15+).

**ManagementInput — MC** (OneToOne с Calculation): `staff_actual` (NЧфакт), `staff_planned` (NЧштат), `infra_real` (NИreal), `infra_plan` (NИplan) — по умолчанию подставляются из `InfrastructureItem`, `is_new_area`, `mp_h`, `mp_i`, `mc`.

**StatusTransition**: `calculation`, `from_status`, `to_status`, `user`, `comment`, `created_at` — журнал согласования.

**ExportFile**: `calculation`, `kind` (`pdf|xlsx|zip`), `file` (FileField, S3/MinIO), `sha256`, `generated_at`, `generated_by`.

### 3.6. `evidence`

**Document**: `organization`, `title`, `doc_type` (приказ о закрытии, акт обследования, отчёт мониторинга, результаты опроса, штатное расписание, план рекреационной деятельности, …), `number`, `date`, `file`, `sha256`.

**EvidenceLink**: `document` + `GenericForeignKey` (`content_type`, `object_id`) — привязка документа к `FactorValue`, `ManagementInput`, `TouristObject`, `VisitorSurvey` и т. д.; `note`.

### 3.7. `audit`

`AuditEvent`: `user`, `action` (`create|update|delete|transition|export`), `content_type`, `object_id`, `changes` (JSONField diff), `ip`, `created_at`. Реализация — сигналы или `django-simple-history` для ключевых моделей.

## 4. Индексы и расширения

- Индексы: `TouristObject(protected_area, is_active)`, `Calculation(protected_area, year)`, `FactorValue(calculation, limiting_factor)`, GIN по `Calculation.snapshot` не нужен (не ищем внутри).
- PostGIS (`django.contrib.gis`) — опционально, если понадобится расчёт длины трека и пересечение с зонами на сервере; в v1 достаточно `JSONField` + расчёт длины на клиенте/в Python (`pyproj`/haversine).
- Хранилище файлов — S3-совместимое (MinIO) через `django-storages`.
