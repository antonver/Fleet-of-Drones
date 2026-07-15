#!/usr/bin/env python3
"""Restructure Module 0 assignment in drone-delivery-course.md (UTF-8 safe)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"

M0_START = "## Модуль 0. Архитектура системы и roadmap"
M1_START = "## Модуль 1. Инфраструктура: Kind, Docker, структура репозитория"
APP_A_START = "## Приложение A. Полный каталог REST API"

MILESTONE_TABLE = """| После модуля | Что ты можешь продемонстрировать |
|---|---|
| 1 | локально подняты compose + Kind, структура репо на месте |
| 2 | зарегистрироваться, залогиниться, получить JWT |
| 3 | создать заказ в Postgres, сток уменьшился |
| 4 | заказ появился в Kafka `orders.v1` |
| 5 | статус заказа `assigned` в Postgres (через `order-status.v1`) |
| 6–7 | дрон «летит», телеметрия в логах, статус `delivered` |
| 8 | всё выше — через `http://drone.local:8080` в Kind |
| 9 | `SELECT count() FROM drone_telemetry` > 0 |
| 10–11 | Airflow DAG зелёный, `/predict/demand` отвечает |
| 12 | UI: заказ с карты до статуса delivered |
| 13 | Grafana: consumer lag, RPS, число дронов |"""

FLEET_SECTION = """## Приложение: миграция с FleetOfDrones

### Согласование с репозиторием `FleetOfDrones` и альтернативной архитектурой

В git-репозитории сейчас лежит **ранний scaffold** (`dispatcher/`, `drone/`, `plan.txt`, `README.md`) — ~200 строк, без `main`, без БД, без Kafka. Курс ведёт к **полной системе** из `drone-delivery-course.md`.

Есть два допустимых пути — выбери один и придерживайся его:

| Аспект | **Курс (модули 0–14)** | **Альтернатива (модульный монолит)** |
|---|---|---|
| HTTP API + заказы | отдельный **Backend API** | всё в **Dispatcher** (пакеты внутри одного бинарника) |
| Дроны в K8s | StatefulSet, 1 pod = 1 дрон (учебный Actor Model) | 1 **Simulator** pod = N дронов (проще для Kind) |
| Kafka-топики | `orders.v1`, `order-status.v1`, … | `delivery.domain-events.v1`, `delivery.telemetry.v1` |
| Когда Kafka | модуль 4 (после outbox) | этап 6 (после работающей доставки) |

**Рекомендация для старта:** иди по курсу, но в модулях 5–7 можешь заменить «N pod-дронов» на «один `dronesim` с пулом горутин» — это не ломает остальную архитектуру. Позже, если захочешь упростить до одного Dispatcher без отдельного Backend — объедини сервисы, сохранив границы пакетов (`internal/order`, `internal/dispatch`).

Текущая структура репо → целевая (постепенная миграция):

*Миграция:* исходный scaffold репозитория → целевая структура курса.
```text
FleetOfDrones/          →  drone-delivery/ (цель курса)
├── dispatcher/         →  backend/ + dispatcher/ (разделить по мере роста)
├── drone/              →  dronesim/
├── plan.txt            →  docs/architecture.md
└── README.md           →  оставить как quick reference
```

---"""

MODULE_OUTCOMES: dict[str, str] = {
    M1_START: "поднять локальную инфраструктуру: `docker compose` (Postgres/Redis/Kafka) и Kind-кластер с registry",
    "## Модуль 2. Backend API (Go): аутентификация и пользователи": "зарегистрироваться, залогиниться и получить JWT",
    "## Модуль 3. Backend API (Go): паркинги, дроны, товары, заказы": "создать заказ в Postgres — сток уменьшится",
    "## Модуль 4. Kafka: событийная шина заказов": "увидеть событие заказа в Kafka `orders.v1` через outbox relay",
    "## Модуль 5. Dispatcher Service: назначение дронов заказам": "получить статус заказа `assigned` в Postgres через `order-status.v1`",
    "## Модуль 6. gRPC-протокол Dispatcher ↔ Drone": "держать gRPC bidi-stream между Dispatcher и дроном",
    "## Модуль 7. Drone Simulator Service: физика, батарея, состояние": "увидеть полёт дрона, телеметрию в логах и статус `delivered`",
    "## Модуль 8. Kubernetes: деплой всей системы в Kind": "пройти весь happy path через `http://drone.local:8080` в Kind",
    "## Модуль 9. ClickHouse: аналитическое хранилище событий": "выполнить `SELECT count() FROM drone_telemetry` и получить > 0",
    "## Модуль 10. Airflow + PySpark: ночной ETL": "запустить ночной Airflow DAG и записать агрегаты в ClickHouse",
    "## Модуль 11. ML: прогноз спроса на основе погоды и истории заказов": "получить ответ от `/predict/demand` на основе обученной модели",
    "## Модуль 12. Frontend (React): личный кабинет клиента и дашборд диспетчера": "пройти заказ в UI с карты до статуса `delivered`",
    "## Модуль 13. Observability: Prometheus, Grafana, трейсинг": "открыть Grafana и увидеть consumer lag, RPS и число дронов",
    "## Модуль 14. Roadmap расширений": "выбрать и реализовать одно направление расширения из roadmap",
}

THEORY_BULLETS: dict[str, str] = {
    "## Модуль 2. Backend API (Go): аутентификация и пользователи": (
        "- **Redis** — rate-limit на `POST /api/v1/orders` (защита от спама) и кэш каталога товаров TTL 30s."
    ),
    "## Модуль 3. Backend API (Go): паркинги, дроны, товары, заказы": (
        "- **Idempotency-Key** на создание заказа — защита от double-submit на фронте.\n"
        "- **Timeline заказа** — массив переходов статусов для UI (храни в `order_status_history` или собирай из Kafka)."
    ),
    "## Модуль 5. Dispatcher Service: назначение дронов заказам": (
        "- **Dispatcher пишет в Kafka** (`order-status.v1`, `drone.telemetry.v1`, `drone.events.v1`) — единый формат событий и контроль доступа."
    ),
    "## Модуль 6. gRPC-протокол Dispatcher ↔ Drone": (
        "- **Дрон — только gRPC**, без прямой записи в Kafka: телеметрия идёт в Dispatcher, который публикует в топики (безопасность и единый контракт)."
    ),
    "## Модуль 9. ClickHouse: аналитическое хранилище событий": (
        "- **Погода через Open-Meteo** — бесплатный ingestion без API-ключей; сырые погодные события пойдут в `weather_events` для join с заказами (см. [модуль 10](#модуль-10-airflow--pyspark-ночной-etl))."
    ),
    "## Модуль 11. ML: прогноз спроса на основе погоды и истории заказов": (
        "- **Два ML use-case:** (1) прогноз спроса для диспетчеров, (2) ETA для клиента на чекауте."
    ),
}

OUTCOME_PREFIX = "**После этого модуля ты сможешь:**"


def line_count(text: str) -> int:
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def m0_line_count(text: str) -> int:
    start = text.index(M0_START)
    end = text.index(M1_START)
    return line_count(text[start:end])


def extract_between(text: str, start_marker: str, end_marker: str) -> str:
    start = text.index(start_marker) + len(start_marker)
    end = text.index(end_marker, start)
    return text[start:end].lstrip("\n")


def has_outcome_line(theory_body: str) -> bool:
    return OUTCOME_PREFIX in theory_body.split("\n", 3)[0]


def insert_after_theory_header(module_chunk: str, outcome: str, bullet: str | None = None) -> str:
    marker = "### Теория\n\n"
    idx = module_chunk.index(marker) + len(marker)
    head = module_chunk[:idx]
    tail = module_chunk[idx:]

    if has_outcome_line(tail):
        new_tail = tail
    else:
        new_tail = f"{OUTCOME_PREFIX} {outcome}.\n\n" + tail

    if bullet and bullet not in new_tail:
        # Insert bullet block after first paragraph (after first blank line following outcome)
        parts = new_tail.split("\n\n", 2)
        if len(parts) >= 2:
            new_tail = parts[0] + "\n\n" + bullet + "\n\n" + "\n\n".join(parts[1:])
        else:
            new_tail = new_tail.rstrip() + "\n\n" + bullet + "\n"

    return head + new_tail


def rebuild_m0(m0_old: str) -> str:
    theory_marker = "### Теория\n\n"
    primer_marker = "### Пример (как читать этот курс)\n\n"
    assignment_marker = "### Задание\n\n"

    theory = extract_between(m0_old, theory_marker, primer_marker)
    for section_title in (
        "### Eventual consistency (превью)",
        "### Kafka (превью)",
        "### Roadmap: что работает после каждого модуля",
    ):
        idx = theory.find(section_title)
        if idx != -1:
            theory = theory[:idx].rstrip()
    ideas_idx = theory.find("Дополнительные идеи курса")
    if ideas_idx != -1:
        theory = theory[:ideas_idx].rstrip()
    primer = extract_between(m0_old, primer_marker, assignment_marker)
    assignment_block = m0_old[m0_old.index(assignment_marker) + len(assignment_marker) :]

    # Assignment items 1-2 only (stop before Milestone or ---)
    for stop in ("\n\n### Milestone-карта", "\n\n### Чекпоинт", "\n\n---"):
        item_end = assignment_block.find(stop)
        if item_end != -1:
            break
    else:
        item_end = len(assignment_block)
    assignment_items = assignment_block[:item_end].rstrip() + "\n"

    extra_theory = """

### Eventual consistency (превью)

Статус заказа в Postgres и факт полёта дрона **сходятся не мгновенно**: Backend коммитит `created`, Dispatcher назначает дрон асинхронно, статусы приходят обратно через `order-status.v1`. Это нормальный **eventual consistency** — владелец данных (`orders` в Backend) обновляется только из своих consumer'ов, а не прямым вызовом чужого сервиса. Подробно — в [модуле 3](#модуль-3-backend-api-go-паркинги-дроны-товары-заказы) и [модуле 4](#модуль-4-kafka-событийная-шина-заказов).

### Kafka (превью)

Kafka — общая шина между Backend, Dispatcher и ClickHouse: outbox relay публикует `orders.v1`, Dispatcher отвечает в `order-status.v1` и телеметрию. Топики, партиции, consumer groups и outbox-паттерн — в [модуле 4](#модуль-4-kafka-событийная-шина-заказов).

### Roadmap: что работает после каждого модуля

""" + MILESTONE_TABLE + """

Дополнительные идеи курса (rate-limit, idempotency, timeline, ML, погода, Kafka от Dispatcher) разобраны в модулях [2](#модуль-2-backend-api-go-аутентификация-и-пользователи)–[3](#модуль-3-backend-api-go-паркинги-дроны-товары-заказы), [5](#модуль-5-dispatcher-service-назначение-дронов-заказам)–[6](#модуль-6-grpc-протокол-dispatcher--drone), [9](#модуль-9-clickhouse-аналитическое-хранилище-событий)–[11](#модуль-11-ml-прогноз-спроса-на-основе-погоды-и-истории-заказов). Миграция с scaffold `FleetOfDrones` — в [приложении](#приложение-миграция-с-fleetofdrones).

"""

    checkpoint = """
### Чекпоинт

```bash
test -d backend && test -d dispatcher && test -d dronesim && test -d docs
test -f docs/architecture.md && wc -l docs/architecture.md
```

Ожидаешь: каталоги монорепо на месте, `docs/architecture.md` существует и содержит **своё** описание границ сервисов (не копипаста из курса).

### Частые ошибки

| Симптом | Причина | Что сделать |
|---|---|---|
| `architecture.md` — копия диаграммы из курса | не продумал границы | перепиши своими словами: кто владеет какими данными |
| Пустые папки не в git | нет `.gitkeep` | добавь `.gitkeep` в каждый каталог |
| Смешал Backend и Dispatcher в одном сервисе | ранний монолит | ок для старта, но зафиксируй план разделения в `architecture.md` |
| Ищешь FleetOfDrones в задании M0 | миграция вынесена | см. [Приложение: миграция с FleetOfDrones](#приложение-миграция-с-fleetofdrones) |

"""

    return (
        M0_START
        + "\n\n"
        + theory_marker
        + theory.rstrip()
        + extra_theory
        + "\n"
        + primer_marker
        + primer.rstrip()
        + "\n\n"
        + assignment_marker
        + assignment_items
        + checkpoint.rstrip()
        + "\n\n---\n\n"
    )


def patch_module_sections(text: str) -> str:
    module_headers = list(MODULE_OUTCOMES.keys())
    for i, header in enumerate(module_headers):
        start = text.index(header)
        end = len(text) if i == len(module_headers) - 1 else text.index(module_headers[i + 1])
        chunk = text[start:end]
        patched = insert_after_theory_header(
            chunk,
            MODULE_OUTCOMES[header],
            THEORY_BULLETS.get(header),
        )
        text = text[:start] + patched + text[end:]
    return text


def add_toc_entry(text: str) -> str:
    toc_line = "- [ ] [Приложение: миграция с FleetOfDrones](#приложение-миграция-с-fleetofdrones)\n"
    if toc_line.strip() in text:
        return text
    anchor = "- [ ] [Приложение A. Полный каталог REST API](#приложение-a-полный-каталог-rest-api)\n"
    return text.replace(anchor, toc_line + anchor, 1)


def insert_fleet_appendix(text: str) -> str:
    if "## Приложение: миграция с FleetOfDrones" in text:
        return text
    return text.replace(
        "\n---\n\n" + APP_A_START,
        "\n---\n\n" + FLEET_SECTION + "\n\n" + APP_A_START,
        1,
    )


def fix_stale_anchors(text: str) -> str:
    text = text.replace(
        "[Milestone-карту](#milestone-карта-что-должно-работать-после-каждого-этапа)",
        "[Roadmap модуля 0](#roadmap-что-работает-после-каждого-модуля)",
    )
    text = text.replace(
        "(см. [Roadmap модуля 0](#roadmap-что-работает-после-каждого-модуля), строка 14)",
        "(см. [Roadmap модуля 0](#roadmap-что-работает-после-каждого-модуля))",
    )
    text = text.replace(
        "checkpoint из Milestone-карты M0",
        "checkpoint из [Roadmap модуля 0](#roadmap-что-работает-после-каждого-модуля)",
    )
    return text


def verify_utf8(path: Path) -> None:
    raw = path.read_bytes()
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SystemExit(f"UTF-8 verification failed: {exc}") from exc


def main() -> int:
    text = COURSE.read_text(encoding="utf-8")
    before_m0 = m0_line_count(text)

    m0_start = text.index(M0_START)
    m0_end = text.index(M1_START)
    m0_old = text[m0_start:m0_end]
    m0_new = rebuild_m0(m0_old)

    text = text[:m0_start] + m0_new + text[m0_end:]
    text = patch_module_sections(text)
    text = add_toc_entry(text)
    text = insert_fleet_appendix(text)
    text = fix_stale_anchors(text)

    COURSE.write_text(text, encoding="utf-8", newline="\n")
    verify_utf8(COURSE)

    after_m0 = m0_line_count(text)
    print(f"M0 lines: {before_m0} -> {after_m0} (delta {after_m0 - before_m0:+d})")
    print("Moved:")
    print("  - Milestone-карта -> M0 theory: ### Roadmap: что работает после каждого модуля")
    print("  - Идеи bullets -> M2, M3, M5, M6, M9, M11 theory")
    print("  - FleetOfDrones + migration tree -> Приложение: миграция с FleetOfDrones (before A)")
    print("  - M0 ### Задание -> only items 1-2; added Чекпоинт + Частые ошибки")
    print("  - Outcome one-liners -> start of M1-M14 ### Теория")
    return 0


if __name__ == "__main__":
    sys.exit(main())
