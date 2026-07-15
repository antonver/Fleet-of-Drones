#!/usr/bin/env python3
"""Apply P1/P2 audit fixes to drone-delivery-course.md (UTF-8 safe).

Uses pathlib read_text/write_text only — never shell sed on Cyrillic markdown.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"
FRAGMENTS = Path(__file__).resolve().parent / "module_fragments"

# Known broken anchor fragments → canonical slugs (from actual headings)
ANCHOR_REPLACEMENTS: dict[str, str] = {
    "#модуль-6-grpc-протокол-dispatcher--drone": "#модуль-6-grpc-протокол-dispatcher-drone",
    "#модуль-10-airflow--pyspark-ночной-etl": "#модуль-10-airflow-pyspark-ночной-etl",
    "#событие-ordercreated-ordersv1": "#событие-ordercreated-orders-v1",
    "#событие-orderstatuschanged-order-statusv1": "#событие-orderstatuschanged-order-status-v1",
    "#orderservice--полный-createorder": "#orderservice-полный-createorder",
    "#модуль-8-kubernetes-деплой-в-kind": "#модуль-8-kubernetes-деплой-всей-системы-в-kind",
    "#4a6--две-consumer-group-и-rebalance": "#4a6-две-consumer-group-и-rebalance",
    "#fsm-проектирование--states-events-guards-actions": "#fsm-проектирование-states-events-guards-actions",
    "#go--python-мост-для-модуля-5": "#go-python-мост-для-модуля-5",
    "#syncmutex--syncrwmutex--защита-общей-памяти-между-горутинами": "#syncmutex-syncrwmutex-защита-общей-памяти-между-горутинами",
    "#go-для-pythonista-читай-если-go--новый-язык": "#go-для-pythonista-читай-если-go-новый-язык",
    "#статусы-ordersstatus-согласованы-с-kafka-и-ui": "#статусы-orders-status-согласованы-с-kafka-и-ui",
    "#crud-vertical-slice-get-apiv1parkings-и-get-apiv1parkingsidproducts": "#crud-vertical-slice-get-api-v1-parkings-и-get-api-v1-parkings-id-products",
    "#4a6-две-consumer-group-и-rebalance": "#4a-6-две-consumer-group-и-rebalance",
    "#syncmutex-syncrwmutex-защита-общей-памяти-между-горутинами": "#sync-mutex-sync-rwmutex-защита-общей-памяти-между-горутинами",
}

INGEST_WEATHER_IMPL = '''def ingest_weather(**context):
    """Open-Meteo → weather_events за data interval (см. Приложение F)."""
    import requests
    import clickhouse_connect
    from datetime import datetime

    run_date = context["ds"]
    # Координаты зон — в seed / parkings_dim; для MVP одна зона
    zones = [{"city_zone": "berlin-mitte", "lat": 52.52, "lon": 13.405}]

    client = clickhouse_connect.get_client(host=CH_HOST, port=8123)
    rows = []
    for z in zones:
        r = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": z["lat"],
                "longitude": z["lon"],
                "hourly": "temperature_2m,precipitation,wind_speed_10m",
                "timezone": "Europe/Berlin",
                "start_date": run_date,
                "end_date": run_date,
            },
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()["hourly"]
        for i, ts in enumerate(data["time"]):
            rows.append({
                "city_zone": z["city_zone"],
                "temp_c": data["temperature_2m"][i],
                "wind_ms": data["wind_speed_10m"][i],
                "precipitation_mm": data["precipitation"][i],
                "ts": ts,
            })

    if not rows:
        raise ValueError(f"Open-Meteo вернул 0 строк за {run_date}")

    client.insert(
        "weather_events",
        [[r["city_zone"], r["temp_c"], r["wind_ms"], r["precipitation_mm"], r["ts"]] for r in rows],
        column_names=["city_zone", "temp_c", "wind_ms", "precipitation_mm", "ts"],
    )
    context["ti"].xcom_push(key="weather_rows", value=len(rows))
'''


def github_slug(title: str) -> str:
    """Approximate GitHub heading slug (Cyrillic preserved)."""
    t = title.strip().lower()
    t = re.sub(r"[`:]", "", t)
    t = re.sub(r"[^\w\s-]", " ", t, flags=re.UNICODE)
    t = re.sub(r"\s+", "-", t.strip())
    return re.sub(r"-+", "-", t)


def collect_heading_slugs(text: str) -> set[str]:
    slugs: set[str] = set()
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.+)$", line)
        if m:
            slugs.add(github_slug(m.group(2)))
    return slugs


def fix_anchor_links(text: str) -> str:
    for old, new in ANCHOR_REPLACEMENTS.items():
        text = text.replace(f"]({old})", f"]({new})")
    # Collapse accidental double-hyphen slugs not in code
    def repl(m: re.Match[str]) -> str:
        anchor = m.group(1)
        if anchor.startswith("#") and "--" in anchor:
            collapsed = re.sub(r"-{2,}", "-", anchor)
            return f"]({collapsed})"
        return m.group(0)

    return re.sub(r"\]\((#[^)]+)\)", repl, text)


def delete_orphan_appendix_b_rows(text: str) -> str:
    orphan = (
        "\n|---|---|---|---|\n"
        "| `dispatcher-group` | `orders.v1` | Dispatcher | назначение дронов |\n"
        "| `backend-order-status` | `order-status.v1` | Backend | синхронизация Postgres |\n"
        "| `clickhouse-orders` | `orders.v1` | CH Kafka Engine | аналитика (отдельный group!) |\n"
        "| `clickhouse-order-status` | `order-status.v1` | CH Kafka Engine | воронка статусов |\n"
    )
    if orphan in text:
        text = text.replace(orphan, "\n")
    return text


def unify_clickhouse_consumer_group(text: str) -> str:
    replacements = [
        ('| `clickhouse-orders` (имя в CH Engine) |', '| `clickhouse-orders-v1` |'),
        ('Consumer group "clickhouse-orders":', 'Consumer group "clickhouse-orders-v1":'),
        ("`dispatcher-group` и `clickhouse-orders` оба", "`dispatcher-group` и `clickhouse-orders-v1` оба"),
        ("| `clickhouse-orders` | `orders.v1` | CH Kafka Engine |", "| `clickhouse-orders-v1` | `orders.v1` | CH Kafka Engine |"),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    return text


def fix_pending_to_created(text: str) -> str:
    text = text.replace(
        "t0   POST /orders  →  Postgres: status=pending     UI: «Оформляется…»",
        "t0   POST /orders  →  Postgres: status=created     UI: «Оформляется…»",
    )
    text = text.replace(
        "t1   relay → orders.v1 → Dispatcher назначает    UI: всё ещё pending (poll)",
        "t1   relay → orders.v1 → Dispatcher назначает    UI: всё ещё created (poll)",
    )
    text = text.replace(
        "Что если Kafka уже `assigned`, а Postgres ещё `pending`? | UI покажет `pending`",
        "Что если Kafka уже `assigned`, а Postgres ещё `created`? | UI покажет `created`",
    )
    text = text.replace(
        "Клиент может видеть `pending`, хотя событие уже в Kafka",
        "Клиент может видеть `created`, хотя событие уже в Kafka",
    )
    text = text.replace(
        "только заказ пока «висит» в `pending` без исполнения",
        "только заказ пока «висит» в `created` без исполнения",
    )
    return text


def remove_duplicate_theory_m4(text: str) -> str:
    return text.replace("### Теория\n\n### Теория\n\n", "### Теория\n\n", 1)


def slim_m0_kafka_preview(text: str) -> str:
    """Keep one diagram + link to M4; cut redundant Kafka re-teach (~100 lines)."""
    start = text.find("#### Kafka — общая шина, а не «статистика в стороне»")
    end = text.find("#### At-least-once и outbox: как не потерять заказ")
    if start == -1 or end == -1:
        return text

    replacement = """#### Kafka — общая шина, а не «статистика в стороне»

Kafka в этой системе — **центральная нервная система**, а не optional add-on для Grafana. Через неё проходят:

- **Командный контур доставки:** `orders.v1` → Dispatcher; `order-status.v1` → Backend обновляет OLTP.
- **Наблюдаемость и история:** `drone.telemetry.v1`, `drone.events.v1` → ClickHouse без отдельного Go-consumer на каждый топик.
- **Развязка команд:** Backend не знает, сколько реплик Dispatcher'а и какой pod держит gRPC с `drone-7`.

В курсе **одна Kafka** вместо дублирования «очереди заказов» (RabbitMQ) и event log. Полная таблица топиков, ключей партиционирования, заголовков (`event_type`, `schema_version`, `trace_id`) — в [Приложении B](#приложение-b-kafka-топики-события-заголовки). Commit log, consumer groups, outbox relay, RabbitMQ vs Kafka, rebalance и JSON-контракт `OrderCreated` — [Модуль 4. Kafka: событийная шина заказов](#модуль-4-kafka-событийная-шина-заказов).

**Ментальная модель (кратко):** Kafka — **append-only журнал** (commit log). Сообщение **не исчезает** после прочтения — retention (7 дней в dev). Каждая **consumer group** хранит свой **offset** («до какой строки журнала дочитали»).

```
Topic orders.v1
├── partition 0:  [offset 0] OrderCreated(ord-A) → [1] OrderCreated(ord-D) → ...
├── partition 1:  [offset 0] OrderCreated(ord-B) → ...
└── partition 2:  [offset 0] OrderCreated(ord-C) → ...

Consumer group "dispatcher-group":  partition 0 → worker-1,  partition 1 → worker-2, ...
Consumer group "clickhouse-orders-v1":  независимый offset — читает тот же топик параллельно
```

Что именно публикует Dispatcher из gRPC-телеметрии — [Приложение F](#приложение-f-что-именно-слать-в-kafka-от-дронов). **Дрон в Kafka не пишет** — только Dispatcher.

"""
    return text[:start] + replacement + text[end:]


def shorten_m0_outbox_preview(text: str) -> str:
    start = text.find("#### At-least-once и outbox: как не потерять заказ")
    end = text.find("#### OLTP (Postgres) + OLAP (ClickHouse): два хранилища — одна система")
    if start == -1 or end == -1:
        return text

    replacement = """#### At-least-once и outbox: как не потерять заказ

Без outbox типичный dual-write: `INSERT INTO orders` успел, `kafka.Produce` — нет (процесс упал). Заказ в Postgres есть, Dispatcher его **никогда не увидит**. Outbox решает это **одной транзакцией** (order + `outbox_events` в одном `COMMIT`), relay публикует в `orders.v1` с at-least-once; consumer **идемпотентен** по `order_id` / `event_id`.

Полная схема таблицы outbox, relay, ASCII-диаграмма и три сценария dual-write — [Модуль 3](#outbox-полная-схема-и-relay-пиши-именно-так) и [Модуль 4](#модуль-4-kafka-событийная-шина-заказов). Здесь достаточно запомнить: **Postgres + outbox = atomic; Kafka = at-least-once; consumer = idempotent**.

"""
    return text[:start] + replacement + text[end:]


def remove_drone_commands_v1(text: str) -> str:
    text = text.replace(
        "(`orders.v1`, `drone.telemetry.v1`, `drone.commands.v1` — опционально).",
        "(`orders.v1`, `drone.telemetry.v1`, `drone.events.v1`).",
    )
    return text


def neutralize_llm_voice(text: str) -> str:
    text = text.replace(
        "Ты правильно почувствовал, что **дублировать**",
        "В курсе **не дублируем**",
    )
    text = text.replace(
        '4. **Kafka — общая шина, а не только "для статистики".** Ты правильно почувствовал, что дублировать очередь и Kafka — плохая идея. Решение:',
        '4. **Kafka — общая шина, а не только "для статистики".** Дублировать очередь и Kafka — плохая идея. Решение курса:',
    )
    return text


def add_4a6_heading(text: str) -> str:
    marker = "6. **4A.6 — две consumer group и rebalance:**"
    heading = "#### 4A.6 — две consumer group и rebalance\n\n"
    if marker in text and heading.strip() not in text:
        text = text.replace(marker, heading + marker, 1)
    return text


def add_event_id_order_status(text: str) -> str:
    old_json = '''```json
{
  "schema_version": 1,
  "event_type": "OrderStatusChanged",
  "order_id": "uuid",
  "status": "assigned",
  "drone_id": "uuid",
  "detail": "",
  "changed_at": "2026-07-14T10:16:00Z"
}
```'''
    new_json = '''```json
{
  "schema_version": 1,
  "event_id": "uuid",
  "event_type": "OrderStatusChanged",
  "order_id": "uuid",
  "status": "assigned",
  "drone_id": "uuid",
  "detail": "",
  "changed_at": "2026-07-14T10:16:00Z"
}
```'''
    text = text.replace(old_json, new_json, 1)

    old_struct = '''type OrderStatusChanged struct {
    SchemaVersion int    `json:"schema_version"`
    EventType     string `json:"event_type"` // всегда "OrderStatusChanged"
    OrderID       string `json:"order_id"`'''
    new_struct = '''type OrderStatusChanged struct {
    SchemaVersion int    `json:"schema_version"`
    EventID         string `json:"event_id"`
    EventType     string `json:"event_type"` // всегда "OrderStatusChanged"
    OrderID       string `json:"order_id"`'''
    text = text.replace(old_struct, new_struct, 1)
    return text


def clarify_low_battery_proto(text: str) -> str:
    marker = "Полный `proto/drone/v1/drone.proto` (канонический — копируй отсюда):"
    note = (
        "> **MVP proto (модули 6–7, базовый код):** `oneof payload` ниже — `Hello`, `Telemetry`, `MissionEvent`. "
        "`LowBatteryWarning` **не входит** в MVP-блок; добавь поле `low_battery = 5` из "
        "[расширенного proto](#расширенный-proto-добавь-в-задании-модуля-6) — тогда M7 сможет слать warning при `< 15%`.\n\n"
    )
    if marker in text and "MVP proto (модули 6–7" not in text:
        text = text.replace(marker, note + marker, 1)

    ext = "### Расширенный proto (добавь в задании модуля 6)"
    if ext in text and "**Не MVP**" not in text:
        text = text.replace(
            ext,
            ext + "\n\n**Не MVP:** блок ниже расширяет `DroneMessage.oneof` для `LowBatteryWarning` и `DroneBroken`. "
            "Базовый канонический `.proto` выше работает без них; задание модуля 6 требует добавить `low_battery = 5`.",
            1,
        )
    return text


def replace_ingest_weather_stub(text: str) -> str:
    pattern = re.compile(
        r"def ingest_weather\(\*\*context\):\n"
        r"    run_date = context\[\"ds\"\].*?\n"
        r"        raise ValueError\(f\"weather_events пуст за \{run_date\}\"\)\n",
        re.DOTALL,
    )
    return pattern.sub(INGEST_WEATHER_IMPL + "\n", text, count=1)


def trim_m12_react_primer(text: str) -> str:
    """Cut generic React hooks tutorial; keep drone-specific patterns."""
    cuts = [
        (
            "#### Ментальная модель React: рендер, хуки, где что хранить\n\n"
            "Если ты пришёл из Django-шаблонов или FastAPI + Jinja, React сначала кажется «магией DOM». На самом деле цикл простой:\n\n"
            "```\n"
            "props/state меняются → React вызывает функцию-компонент → получает JSX → reconciler сравнивает с прошлым деревом → обновляет только изменившиеся узлы DOM\n"
            "```\n\n"
            "**Правила хуков** (нарушишь — получишь тихие баги или crash в dev):\n\n"
            "| Правило | Смысл | Типичная ошибка в курсе |\n"
            "|---|---|---|\n"
            "| Вызывай хуки только на верхнем уровне | не внутри `if`, цикла, вложенной функции | `if (role) useQuery(...)` — сломает порядок хуков |\n"
            "| Только в React-функциях | не в обычных `utils.ts` | `useState` внутри `api()` |\n"
            "| Имена с `use` | кастомные хуки тоже подчиняются правилам | `useOrderStatus` вызывает `useQuery` — ок |\n\n"
            "**Когда `useState`, когда TanStack Query, когда Context:**\n\n"
            "| Инструмент | Что хранит | Примеры в drone-delivery |\n"
            "|---|---|---|\n"
            "| **`useState` / `useReducer`** | локальный UI state, живёт только в этом компоненте | выбранный паркинг, координаты dropoff, «режим регистрации» на форме |\n"
            "| **TanStack Query** | server state — данные, которыми владеет backend | паркинги, продукты, статус заказа, список дронов |\n"
            "| **Context (`AuthProvider`)** | глобальный UI/auth state, нужный многим страницам без prop drilling | `user`, `isAuthenticated`, `login()`, `logout()` |\n\n"
            "Золотое правило: **не клади в Context то, что приходит с API и должно кэшироваться** — для этого Query. Context для «кто залогинен» и колбэков auth; Query для «какие паркинги на экране».\n\n",
            "#### React в курсе: минимум теории\n\n"
            "SPA: один `index.html`, маршруты через `react-router-dom`, данные — `fetch` к `/api/v1/...`. "
            "**Server state** (паркинги, заказы, дроны) — TanStack Query; **auth-сессия** — `AuthProvider`; локальный UI (dropoff на карте) — `useState`. "
            "Подробнее про хуки — [документация React](https://react.dev/reference/react); здесь только паттерны drone-delivery.\n\n",
        ),
        (
            "#### Дизайн компонентов: Page → секции, loading / error / empty\n\n"
            "Каждый экран курса — **страница** (`pages/`), которая собирает **секции** из `components/`. Страница не рисует 400 строк JSX — она оркестрирует данные и раскладку.\n\n"
            "```\n"
            "CatalogPage\n"
            "├── PageHeader          (заголовок + logout)\n"
            "├── ParkingPicker       (useQuery parkings)\n"
            "├── ProductGrid         (useQuery products, enabled: !!parkingId)\n"
            "└── DropoffMapSection   (локальный useState dropoff + DroneMap)\n"
            "```\n\n"
            "**Паттерн трёх состояний** — обязателен для каждого `useQuery` на странице:\n\n"
            "```tsx\n"
            "const { data, isLoading, isError, error } = useQuery({ queryKey: [\"parkings\"], ... });\n\n"
            "if (isLoading) return <Spinner aria-label=\"Загрузка паркингов\" />;\n"
            "if (isError) return <ErrorAlert message={getErrorMessage(error)} />;\n"
            "if (!data?.length) return <EmptyState text=\"Паркингов пока нет\" />;\n"
            "return <ParkingList items={data} />;\n"
            "```\n\n"
            "Порядок важен: сначала loading, потом error, потом empty, потом контент. Для **мутаций** (`useMutation`) — отдельные флаги: `isPending` на кнопке submit, `isError` под формой.\n\n",
            "",
        ),
        (
            "#### `useMutation` — логин, регистрация, создание заказа\n\n"
            "**Чтение** — `useQuery` (GET, кэш, поллинг). **Изменение** на сервере — `useMutation` (POST). Не вызывай `createOrder` напрямую из `onClick` без мутации: потеряешь `isPending` и централизованную обработку ошибок.\n\n"
            "| Действие | Метод | Хук | После успеха |\n"
            "|---|---|---|---|\n"
            "| Вход | `POST /auth/login` | `useLoginMutation` | `setAccessToken`, `setUser`, `navigate(\"/catalog\")` |\n"
            "| Регистрация | `POST /auth/register` | `useRegisterMutation` | то же или auto-login |\n"
            "| Создать заказ | `POST /orders` | `useCreateOrderMutation` | `navigate(\"/orders/\" + order_id)` |\n\n"
            "```tsx\n"
            "// src/hooks/useCreateOrder.ts\n"
            "import { useMutation } from \"@tanstack/react-query\";\n"
            "import { createOrder } from \"../api/orders\";\n\n"
            "export function useCreateOrderMutation() {\n"
            "  return useMutation({\n"
            "    mutationFn: (vars: { productId: string; dropoffX: number; dropoffY: number }) =>\n"
            "      createOrder(vars.productId, vars.dropoffX, vars.dropoffY),\n"
            "  });\n"
            "}\n\n"
            "// CatalogPage\n"
            "const createOrderMut = useCreateOrderMutation();\n"
            "<button\n"
            "  disabled={!dropoff || createOrderMut.isPending}\n"
            "  onClick={() => createOrderMut.mutate(\n"
            "    { productId, dropoffX: dropoff.x, dropoffY: dropoff.y },\n"
            "    { onSuccess: (res) => navigate(`/orders/${res.order_id}`) },\n"
            "  )}\n"
            ">\n"
            "  {createOrderMut.isPending ? \"Оформляем…\" : \"Заказать\"}\n"
            "</button>\n"
            "{createOrderMut.isError && <ErrorAlert message={getErrorMessage(createOrderMut.error)} />}\n"
            "```\n\n",
            "#### `useMutation` — POST-запросы\n\n"
            "Логин, регистрация и `POST /orders` — через `useMutation` (флаги `isPending` / `isError`). Пример `useCreateOrderMutation` — в разделе «Пример» ниже вместе с поллингом статуса.\n\n",
        ),
        (
            "#### Error Boundary — когда Query не спасает\n\n"
            "`isError` в `useQuery` ловит **ошибки fetch**. **Error Boundary** ловит **ошибки рендера** — `undefined.map`, битый JSON, throw внутри компонента.\n\n"
            "```tsx\n"
            "// src/components/ErrorBoundary.tsx\n"
            "class ErrorBoundary extends React.Component<{ children: React.ReactNode }, { hasError: boolean }> {\n"
            "  state = { hasError: false };\n"
            "  static getDerivedStateFromError() { return { hasError: true }; }\n"
            "  render() {\n"
            "    if (this.state.hasError) {\n"
            "      return <div role=\"alert\">Что-то пошло не так. Обновите страницу.</div>;\n"
            "    }\n"
            "    return this.props.children;\n"
            "  }\n"
            "}\n"
            "```\n\n"
            "Оберни `App` или `DispatcherDashboard`. Не заменяет обработку API-ошибок — дополняет.\n\n",
            "",
        ),
    ]
    for old, new in cuts:
        if old in text:
            text = text.replace(old, new, 1)
    return text


def consolidate_checklists(text: str) -> str:
    m4_checklist = "#### Чеклист «понял теорию»\n\n- [ ] Могу объяснить"
    note = (
        "#### Чеклист «понял теорию»\n\n"
        "> Операционные проверки (топик, relay, lag) — [чекпоинт Kafka](#чекпоинт-kafka) выше; "
        "ниже — понимание концепций.\n\n"
        "- [ ] Могу объяснить"
    )
    text = text.replace(m4_checklist, note, 1)
    return text


def fix_m7_duplicate_fsm_table(text: str) -> str:
    old = """### Таблица переходов FSM (краткая, для кода)

Полная таблица с guards/actions — [выше](#fsm-проектирование-states-events-guards-actions).

| From | Event | To |
|---|---|---|
| `idle` | Mission | `flying_to_pickup` |
| `flying_to_pickup` | reached pickup | `flying_to_dropoff` (+ `picked_up` event) |
| `flying_to_pickup` / `flying_to_dropoff` | battery < 15% (раз) | *(state без изменений)* (+ `LowBatteryWarning`) |
| `flying_to_dropoff` | reached dropoff | `returning` (+ `delivered`) |
| `flying_to_pickup` / `flying_to_dropoff` | battery < 10% | `returning` (+ `failed`) |
| `returning` | at parking | `charging` |
| `charging` | battery ≥ 95% | `idle` |
| any flight | chaos `broken` | `broken` |

"""
    new = """### Таблица переходов FSM (краткая, для кода)

См. [полную таблицу выше](#fsm-проектирование-states-events-guards-actions) — guards, actions и пороги батареи.

"""
    return text.replace(old, new, 1)


def apply_all_fixes(text: str) -> str:
    text = delete_orphan_appendix_b_rows(text)
    text = unify_clickhouse_consumer_group(text)
    text = fix_pending_to_created(text)
    text = remove_duplicate_theory_m4(text)
    text = slim_m0_kafka_preview(text)
    text = shorten_m0_outbox_preview(text)
    text = remove_drone_commands_v1(text)
    text = neutralize_llm_voice(text)
    text = add_4a6_heading(text)
    text = add_event_id_order_status(text)
    text = clarify_low_battery_proto(text)
    text = replace_ingest_weather_stub(text)
    text = trim_m12_react_primer(text)
    text = consolidate_checklists(text)
    text = fix_m7_duplicate_fsm_table(text)
    text = fix_anchor_links(text)
    return text


def validate_anchors(text: str) -> tuple[int, list[str]]:
    slugs = collect_heading_slugs(text)
    broken: list[str] = []
    for m in re.finditer(r"\]\((#[^)]+)\)", text):
        anchor = m.group(1)
        slug = anchor[1:]  # drop #
        if slug not in slugs:
            broken.append(anchor)
    return len(broken), broken


def patch_fragments() -> None:
    """Mirror key fixes into module_fragments so re-merge won't revert."""
    fragment_map = {
        "m0.md": [
            ("Consumer group \"clickhouse-orders\":", 'Consumer group "clickhouse-orders-v1":'),
            ("`drone.commands.v1` — опционально", "`drone.events.v1`"),
            ("Ты правильно почувствовал", "В курсе **не дублируем**"),
            ("status=pending", "status=created"),
        ],
        "m4.md": [
            ("### Теория\n\n### Теория\n\n", "### Теория\n\n"),
            ("`clickhouse-orders` оба", "`clickhouse-orders-v1` оба"),
            ("#4a6--две-consumer-group", "#4a6-две-consumer-group"),
        ],
        "m5.md": [
            ('EventType     string `json:"event_type"` // всегда "OrderStatusChanged"',
             'EventID         string `json:"event_id"`\n    EventType     string `json:"event_type"` // всегда "OrderStatusChanged"'),
        ],
        "m7.md": [
            ("#fsm-проектирование--states", "#fsm-проектирование-states"),
        ],
        "m10.md": [
            ("# Реализация: HTTP Open-Meteo", "import requests"),
        ],
    }
    for fname, reps in fragment_map.items():
        path = FRAGMENTS / fname
        if not path.exists():
            continue
        content = path.read_text(encoding="utf-8")
        original = content
        for old, new in reps:
            content = content.replace(old, new)
        if fname == "m10.md" and "def ingest_weather" in content and "Open-Meteo → weather_events" not in content:
            content = replace_ingest_weather_stub(content)
        if content != original:
            path.write_text(content, encoding="utf-8")
            print(f"  patched fragment: {fname}")


def main() -> int:
    if not COURSE.exists():
        print(f"Missing {COURSE}", file=sys.stderr)
        return 1

    before_lines = len(COURSE.read_text(encoding="utf-8").splitlines())
    broken_before, broken_list_before = validate_anchors(COURSE.read_text(encoding="utf-8"))

    text = COURSE.read_text(encoding="utf-8")
    text = apply_all_fixes(text)
    COURSE.write_text(text, encoding="utf-8")

    after_lines = len(text.splitlines())
    broken_after, broken_list_after = validate_anchors(text)

    # file -I check
    fi = subprocess.run(["file", "-I", str(COURSE)], capture_output=True, text=True)
    charset = fi.stdout.strip()

    print("=== fix_audit_p1.py report ===")
    print(f"Lines: {before_lines} → {after_lines} (Δ {after_lines - before_lines:+d})")
    print(f"Broken anchors: {broken_before} → {broken_after}")
    if broken_list_before:
        print(f"  before (first 10): {broken_list_before[:10]}")
    if broken_list_after:
        print(f"  after (first 10): {broken_list_after[:10]}")
    print(f"Charset: {charset}")

    # grep sanity
    patterns_gone = [
        "clickhouse-orders` | `orders.v1` | CH Kafka Engine | аналитика",
        "#модуль-6-grpc-протокол-dispatcher--drone",
        "drone.commands.v1",
        "### Теория\n\n### Теория",
        "Ты правильно почувствовал",
    ]
    for p in patterns_gone:
        count = text.count(p)
        print(f"  pattern {p!r}: {count} (want 0)")

    print("\nPatching module_fragments...")
    patch_fragments()
    return 0 if broken_after == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
