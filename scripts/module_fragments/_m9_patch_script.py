#!/usr/bin/env python3
"""One-shot patch for Module 9 and Appendix G in drone-delivery-course.md"""
from pathlib import Path

path = Path("drone-delivery-course.md")
text = path.read_text(encoding="utf-8")

M9_THEORY_OLD = """### Теория

Postgres прекрасен для OLTP (много маленьких транзакций, точечные запросы по индексу), но плох для аналитики по миллионам строк телеметрии ("средний заряд батареи по всем дронам за последний час", "сколько заказов доставлено по районам за месяц") — такие запросы сканируют огромные объёмы и Postgres не оптимизирован под колоночное хранение.

**ClickHouse** — колоночная OLAP-СУБД: данные хранятся по столбцам, что даёт огромное ускорение агрегаций (`SUM`, `AVG`, `COUNT ... GROUP BY`) и отличное сжатие. Мы используем движок таблиц **MergeTree** (базовый) и **Kafka Engine** — специальную "виртуальную таблицу", которая сама читает Kafka-топик и превращает сообщения в строки, которые дальше через `MATERIALIZED VIEW` перекладываются в реальную MergeTree-таблицу. Это стандартный паттерн "ClickHouse как consumer Kafka без единой строчки кода consumer'а".

Схема данных:
- `drone_telemetry_raw` (Kafka Engine, читает `drone.telemetry.v1`) → `MATERIALIZED VIEW` → `drone_telemetry` (MergeTree, партиционирование по дню, `ORDER BY (drone_id, ts)`).
- `order_events` (аналогично из `orders.v1` + `order-status.v1`) → таблица `order_events` для аналитики воронки заказов.

Партиционирование по дню (`PARTITION BY toYYYYMMDD(ts)`) + `ORDER BY` по ключам, по которым чаще всего фильтруешь/агрегируешь — это две главные ручки настройки производительности в ClickHouse, обязательно разберись, почему `ORDER BY` — это фактически "первичный индекс" в MergeTree (сортированные на диске данные), а не просто SQL-конструкция вывода."""

M9_THEORY_NEW = path.read_text(encoding="utf-8").split("M9_THEORY_PLACEHOLDER")[0]  # noqa - will set below

# Read new theory from embedded string file - actually inline it
exec(open(__file__).read().split("# NEW_THEORY_START")[1].split("# NEW_THEORY_END")[0])
