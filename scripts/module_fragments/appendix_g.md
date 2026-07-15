## Приложение G. ClickHouse: итоговая схема

**Когда открывать:** [модуль 9](#модуль-9-clickhouse-аналитическое-хранилище-событий) (создание таблиц и Kafka Engine), [модуль 10](#модуль-10-airflow--pyspark-ночной-etl) (какие таблицы читает PySpark), [модуль 11](#модуль-11-ml-прогноз-спроса-на-основе-погоды-и-истории-заказов) (`demand_hourly_agg`, `build_features_for_request`). Если `SELECT count()` не растёт — сверь топик и `kafka_group_name` с таблицей consumer groups ниже.

**Как читать:** для Kafka-потоков — **топик → Kafka Engine → MV → MergeTree**. Теория (гранулы, at-least-once, PREWHERE, `weather_events` без Kafka) — [модуль 9](#модуль-9-clickhouse-аналитическое-хранилище-событий); полный DDL — там же в «Пример». Источники событий — [Приложение B](#приложение-b-kafka-топики-события-заголовки) и [F](#приложение-f-что-именно-слать-в-kafka-от-дронов). `parkings_dim` — из [Приложения I](#приложение-i-seed-данные-и-сиды).

### Карта таблиц

| MergeTree (целевая) | Источник | Kafka Engine / MV | Назначение |
|---|---|---|---|
| `drone_telemetry` | `drone.telemetry.v1` | `drone_telemetry_kafka` → `drone_telemetry_mv` | OLAP телеметрия ~2 Hz |
| `order_events` | `orders.v1` | `orders_kafka` → `order_events_from_orders_mv` | создание заказа |
| `order_events` | `order-status.v1` | `order_status_kafka` → `order_events_from_status_mv` | смены статуса, воронка |
| `drone_events` | `drone.events.v1` | `drone_events_kafka` → `drone_events_mv` | delivered / mission_failed / … |
| `parkings_dim` | Postgres seed | — (ручной INSERT) | join `city_zone` для PySpark |
| `weather_events` | Open-Meteo / Airflow | — (batch INSERT) | погода для ML |
| `demand_hourly_agg` | PySpark ETL | — (JDBC write) | обучающая витрина XGBoost |

### Consumer groups (уникальны на каждый Kafka Engine)

| Kafka Engine таблица | `kafka_topic_list` | `kafka_group_name` | `kafka_num_consumers` |
|---|---|---|---|
| `drone_telemetry_kafka` | `drone.telemetry.v1` | `clickhouse-telemetry-v1` | 2 |
| `orders_kafka` | `orders.v1` | `clickhouse-orders-v1` | 1 |
| `order_status_kafka` | `order-status.v1` | `clickhouse-order-status-v1` | 1 |
| `drone_events_kafka` | `drone.events.v1` | `clickhouse-drone-events-v1` | 1 |

**Правило:** не делись `kafka_group_name` между Engine-таблицами. После пересоздания с **тем же** group — возможны дубликаты (at-least-once); для чистого перечитывания смени суффикс (`clickhouse-telemetry-v2`).

### Колонки и ORDER BY — зачем так

#### `drone_telemetry`

| Колонка | Тип | Зачем |
|---|---|---|
| `drone_id` | String | ключ флота; первый в `ORDER BY` |
| `order_id` | Nullable(String) | миссия; null вне заказа |
| `pos_x`, `pos_y` | Float64 | траектория |
| `battery_pct` | Int32 | средний заряд |
| `status` | LowCardinality(String) | сжатие |
| `ts` | DateTime64(3) | время; второй в `ORDER BY` |
| `event_date` | Date | партиция по дню |

`PARTITION BY toYYYYMMDD(event_date)` · `ORDER BY (drone_id, ts)` · `TTL event_date + INTERVAL 30 DAY DELETE`

**ORDER BY `(drone_id, ts)`:** запрос «один дрон за период» отсекает гранулы по `drone_id`.

#### `order_events`

| Колонка | Тип | Зачем |
|---|---|---|
| `order_id` | String | сквозной ключ воронки |
| `event_type` | LowCardinality(String) | `OrderCreated`, `OrderStatusChanged`, … |
| `status` | LowCardinality(String) | `created`, `delivered`, `failed`, … |
| `user_id` | Nullable(String) | на создании |
| `pickup_parking_id` | Nullable(String) | топ паркингов, join с `parkings_dim` |
| `weight_g` | Nullable(Int32) | на создании |
| `drone_id` | Nullable(String) | после назначения |
| `ts`, `event_date` | DateTime64 / Date | время и партиция |

`ORDER BY (order_id, ts)` — события одного заказа рядом на диске.

#### `drone_events`

| Колонка | Тип | Зачем |
|---|---|---|
| `drone_id` | String | фильтр по дрону |
| `event_type` | LowCardinality(String) | `delivered`, `mission_failed`, … |
| `order_id` | Nullable(String) | связь с заказом |
| `payload` | String | сырой JSON для `JSONExtract*` |
| `ts`, `event_date` | DateTime64 / Date | время и партиция |

`ORDER BY (drone_id, ts)` — failure rate и duration из `payload`.

#### `parkings_dim`

| Колонка | Тип | Зачем |
|---|---|---|
| `id` | String | join с `pickup_parking_id` |
| `name` | String | отчёты |
| `city_zone` | LowCardinality(String) | join с `weather_events` |
| `pos_x`, `pos_y` | Float64 | карта |

`ORDER BY id` — точечный lookup; объём маленький.

#### `weather_events`

| Колонка | Тип | Зачем |
|---|---|---|
| `city_zone` | LowCardinality(String) | ключ join |
| `temp_c`, `wind_ms`, `precipitation_mm` | Float32 | фичи ML |
| `ts`, `event_date` | DateTime / Date | почасовой join |

`ORDER BY (city_zone, ts)` — ingest без Kafka ([модуль 9](#модуль-9-clickhouse-аналитическое-хранилище-событий)).

#### `demand_hourly_agg` (модуль 10)

Пишет PySpark; ключ витрины `(pickup_parking_id, hour)`.

### Health SQL — быстрая диагностика

```sql
-- 1. Строки в целевых таблицах
SELECT 'drone_telemetry' AS t, count() FROM drone_telemetry
UNION ALL SELECT 'order_events', count() FROM order_events
UNION ALL SELECT 'drone_events', count() FROM drone_events
UNION ALL SELECT 'weather_events', count() FROM weather_events
UNION ALL SELECT 'parkings_dim', count() FROM parkings_dim;

-- 2. Kafka consumers: lag, ошибки
SELECT
    table,
    consumer_id,
    assignments.topic,
    assignments.partition_id,
    assignments.current_offset,
    num_messages_read,
    last_exception
FROM system.kafka_consumers
ORDER BY table, consumer_id;

-- 3. Parts по таблицам (merge health)
SELECT
    table,
    count() AS parts,
    sum(rows) AS rows,
    formatReadableSize(sum(bytes_on_disk)) AS disk
FROM system.parts
WHERE active AND database = currentDatabase()
GROUP BY table
ORDER BY parts DESC;

-- 4. Свежесть телеметрии
SELECT max(ts) AS last_telemetry FROM drone_telemetry;

-- 5. Дубликаты order_events (at-least-once)
SELECT order_id, event_type, count() AS c
FROM order_events
WHERE event_date = today()
GROUP BY order_id, event_type
HAVING c > 1
LIMIT 20;
```

| Проверка | Ожидание |
|---|---|
| `system.kafka_consumers.last_exception` | пусто |
| `num_messages_read` под нагрузкой | растёт |
| `order_events` по `event_type` | есть created и статусы |
| `parkings_dim` | ≥ числа паркингов в Postgres seed |
| `weather_events` | ≥ 1 строка на `city_zone` перед модулем 10 |

### TTL

Только `drone_telemetry`: `TTL event_date + INTERVAL 30 DAY DELETE`.

---
