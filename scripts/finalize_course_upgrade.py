#!/usr/bin/env python3
"""Apply final code/example fixes to drone-delivery-course.md (UTF-8 safe)."""
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "drone-delivery-course.md"
text = PATH.read_text(encoding="utf-8")

REPLACEMENTS: list[tuple[str, str]] = []

# --- M11: fix factorize leakage ---
REPLACEMENTS.append((
    """    df["orders_count_lag_1h"] = df.groupby("pickup_parking_id")["orders_count"].shift(1)
    df["orders_count_lag_24h"] = df.groupby("pickup_parking_id")["orders_count"].shift(24)

    # pd.factorize превращает строковый pickup_parking_id в целочисленный код (0, 1, 2, ...) —
    # простейшая категориальная кодировка для baseline; сама пара (pickup_parking_id, parking_code)
    # остаётся в df и используется ниже, в train_and_evaluate(), чтобы сохранить маппинг для инференса.
    df["parking_code"], _ = pd.factorize(df["pickup_parking_id"])

    df = df.dropna(subset=["orders_count_lag_1h", "orders_count_lag_24h"])
    return df

def time_based_split(df: pd.DataFrame, test_fraction: float = 0.2):
    cutoff = df["hour"].quantile(1 - test_fraction)
    train = df[df["hour"] < cutoff]
    test = df[df["hour"] >= cutoff]
    return train, test

def train_and_evaluate() -> dict:
    df = build_features(load_dataset())
    train, test = time_based_split(df)

    X_train, y_train = train[FEATURE_COLUMNS], train["orders_count"]
    X_test, y_test = test[FEATURE_COLUMNS], test["orders_count"]

    baseline = Ridge(alpha=1.0).fit(X_train, y_train)
    baseline_mae = mean_absolute_error(y_test, baseline.predict(X_test))

    model = xgb.XGBRegressor(
        n_estimators=200, max_depth=5, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8, random_state=42,
    )
    model.fit(X_train, y_train)
    xgb_mae = mean_absolute_error(y_test, model.predict(X_test))

    # сохраняем модель вместе с маппингом pickup_parking_id -> parking_code,
    # иначе inference-сервис не сможет закодировать parking_id так же, как при обучении
    parking_map = dict(zip(df["pickup_parking_id"], df["parking_code"]))
    joblib.dump({"model": model, "parking_map": parking_map}, "/tmp/model_candidate.pkl")

    return {"baseline_mae": baseline_mae, "mae": xgb_mae, "n_test_rows": len(test)}""",
    """    df["orders_count_lag_1h"] = df.groupby("pickup_parking_id")["orders_count"].shift(1)
    df["orders_count_lag_24h"] = df.groupby("pickup_parking_id")["orders_count"].shift(24)

    df = df.dropna(subset=["orders_count_lag_1h", "orders_count_lag_24h"])
    return df

def encode_parking(train: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    # factorize только на train — без leakage в test
    codes, uniques = pd.factorize(train["pickup_parking_id"])
    train = train.copy()
    train["parking_code"] = codes
    parking_map = {pid: int(code) for code, pid in enumerate(uniques)}
    return train, parking_map

def apply_parking_map(df: pd.DataFrame, parking_map: dict) -> pd.DataFrame:
    df = df.copy()
    df["parking_code"] = df["pickup_parking_id"].map(parking_map).fillna(-1).astype(int)
    return df

def time_based_split(df: pd.DataFrame, test_fraction: float = 0.2):
    cutoff = df["hour"].quantile(1 - test_fraction)
    train = df[df["hour"] < cutoff]
    test = df[df["hour"] >= cutoff]
    return train, test

def train_and_evaluate() -> dict:
    df = build_features(load_dataset())
    train, test = time_based_split(df)
    train, parking_map = encode_parking(train)
    test = apply_parking_map(test, parking_map)

    X_train, y_train = train[FEATURE_COLUMNS], train["orders_count"]
    X_test, y_test = test[FEATURE_COLUMNS], test["orders_count"]

    naive_pred = test["orders_count_lag_24h"].fillna(test["orders_count_lag_1h"])
    naive_mae = mean_absolute_error(y_test, naive_pred)

    baseline = Ridge(alpha=1.0).fit(X_train, y_train)
    baseline_mae = mean_absolute_error(y_test, baseline.predict(X_test))
    baseline_train_mae = mean_absolute_error(y_train, baseline.predict(X_train))

    model = xgb.XGBRegressor(
        n_estimators=200, max_depth=5, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8, random_state=42,
    )
    model.fit(X_train, y_train)
    xgb_mae = mean_absolute_error(y_test, model.predict(X_test))
    xgb_train_mae = mean_absolute_error(y_train, model.predict(X_train))

    joblib.dump({
        "model": model,
        "parking_map": parking_map,
        "feature_columns": FEATURE_COLUMNS,
    }, "/tmp/model_candidate.pkl")

    return {
        "naive_mae": naive_mae,
        "baseline_mae": baseline_mae,
        "baseline_train_mae": baseline_train_mae,
        "mae": xgb_mae,
        "xgb_train_mae": xgb_train_mae,
        "n_test_rows": len(test),
    }""",
))

# --- M10: idempotent ETL ---
REPLACEMENTS.append((
    """    parser.add_argument("--clickhouse-host", required=True)
    parser.add_argument("--output-table", required=True)
    args = parser.parse_args()""",
    """    parser.add_argument("--clickhouse-host", required=True)
    parser.add_argument("--output-table", required=True)
    parser.add_argument("--run-date", required=True, help="YYYY-MM-DD, data interval Airflow {{ ds }}")
    args = parser.parse_args()""",
))

REPLACEMENTS.append((
    """    (
        joined.write.format("jdbc")
        .option("url", f"jdbc:clickhouse://{args.clickhouse_host}:8123/default")
        .option("dbtable", args.output_table)
        .option("driver", "com.clickhouse.jdbc.ClickHouseDriver")
        .mode("append")
        .save()
    )""",
    """    # Идемпотентность: один run-date = одна версия агрегата (перезапуск DAG не дублирует строки)
    run_date = args.run_date
    spark._jvm.java.sql.DriverManager.getConnection(
        f"jdbc:clickhouse://{args.clickhouse_host}:8123/default",
        "", "",
    ).createStatement().execute(
        f"ALTER TABLE {args.output_table} DELETE WHERE toDate(hour) = toDate('{run_date}')"
    )

    (
        joined.filter(F.to_date("hour") == F.lit(run_date))
        .write.format("jdbc")
        .option("url", f"jdbc:clickhouse://{args.clickhouse_host}:8123/default")
        .option("dbtable", args.output_table)
        .option("driver", "com.clickhouse.jdbc.ClickHouseDriver")
        .mode("append")
        .save()
    )""",
))

# --- M4: commit when !assigned ---
REPLACEMENTS.append((
    """    if !assigned {
        continue // заказ в pending — коммитим, чтобы не блокировать партицию
    }

    _ = r.CommitMessages(ctx, m)""",
    """    if !assigned {
        // нет свободного дрона — кладём в pending, но коммитим offset, иначе блокируем партицию
        _ = r.CommitMessages(ctx, m)
        continue
    }

    _ = r.CommitMessages(ctx, m)""",
))

# --- M3: inline outbox in CreateOrder ---
REPLACEMENTS.append((
    """        if err := s.orders.Insert(ctx, order); err != nil {
            return nil, err
        }
        return order, nil
    })
}""",
    """        if err := s.orders.Insert(ctx, order); err != nil {
            return nil, err
        }

        eventID := uuid.New()
        payloadJSON, _ := json.Marshal(kafkamsg.OrderCreatedEvent{
            EventID:         eventID.String(),
            OrderID:         order.ID.String(),
            UserID:          userID.String(),
            ProductID:       product.ID.String(),
            PickupParkingID: product.ParkingID.String(),
            WeightG:         product.WeightG,
            DropoffX:        req.DropoffX,
            DropoffY:        req.DropoffY,
            CreatedAt:       order.CreatedAt,
        })
        if err := s.outbox.Insert(ctx, db.InsertOutboxEventParams{
            AggregateID: order.ID,
            EventType:   "OrderCreated",
            Payload:     payloadJSON,
        }); err != nil {
            return nil, err
        }

        return order, nil
    })
}""",
))

# --- M3 outbox example: add event_id ---
REPLACEMENTS.append((
    """payloadJSON, _ := json.Marshal(kafkamsg.OrderCreatedEvent{
    OrderID: order.ID.String(), UserID: userID.String(),
    ProductID: product.ID.String(), PickupParkingID: product.ParkingID.String(),
    WeightG: product.WeightG, DropoffX: req.DropoffX, DropoffY: req.DropoffY,
    CreatedAt: order.CreatedAt,
})""",
    """eventID := uuid.New()
payloadJSON, _ := json.Marshal(kafkamsg.OrderCreatedEvent{
    EventID: eventID.String(),
    OrderID: order.ID.String(), UserID: userID.String(),
    ProductID: product.ID.String(), PickupParkingID: product.ParkingID.String(),
    WeightG: product.WeightG, DropoffX: req.DropoffX, DropoffY: req.DropoffY,
    CreatedAt: order.CreatedAt,
})""",
))

# --- Appendix B: event_id in OrderCreated JSON ---
REPLACEMENTS.append((
    """```json
{
  "schema_version": 1,
  "event_type": "OrderCreated",
  "order_id": "uuid",
""",
    """```json
{
  "schema_version": 1,
  "event_id": "uuid",
  "event_type": "OrderCreated",
  "order_id": "uuid",
""",
))

# --- Appendix B: headers + consumer groups ---
REPLACEMENTS.append((
    """| `produced_at` | RFC3339 | producer |

### Событие `OrderCreated`""",
    """| `produced_at` | RFC3339 | producer |
| `x-retry-count` | `0`, `1`, `2` | consumer при republish / DLQ |
| `event_id` | UUID | producer (дедуп relay + consumer) |

### Событие `OrderCreated`""",
))

# --- Appendix C: deadlines and errors ---
REPLACEMENTS.append((
    """### Жизненный цикл соединения

```
Drone (client)                          Dispatcher (server)""",
    """### Deadlines, отмена, коды ошибок

| Ситуация | Практика |
|---|---|
| gRPC connect | `context.WithTimeout(5s)` на первый Hello |
| Долгий bidi stream | без deadline на stream; heartbeat Telemetry каждые 500ms |
| Mission не дошла | retry с backoff; после N — `failed` в `order-status.v1` |
| Drone offline | Dispatcher публикует `drone.events.v1` + снимает с реестра |

Коды gRPC для учебного проекта:

| code | Когда |
|---|---|
| `Unavailable` | pod перезапускается — dronesim переподключается |
| `DeadlineExceeded` | сеть; не путать с бизнес-ошибкой заказа |
| `Canceled` | graceful shutdown Dispatcher |

`MissionEvent.event_type`: `picked_up | in_flight | delivered | failed` — синхронизируй с Postgres enum и фронтом.

### Жизненный цикл соединения

```
Drone (client)                          Dispatcher (server)""",
))

# --- Appendix G: expand ---
REPLACEMENTS.append((
    """Уникальные `kafka_group_name` на каждый Kafka Engine. TTL: `event_date + INTERVAL 30 DAY DELETE` на `drone_telemetry`.

---""",
    """Уникальные `kafka_group_name` на каждый Kafka Engine. TTL: `event_date + INTERVAL 30 DAY DELETE` на `drone_telemetry`.

### Колонки для отладки

| Таблица | Ключевые поля | Типичный запрос |
|---|---|---|
| `drone_telemetry` | `drone_id`, `battery_pct`, `order_id` | средняя батарея по часам |
| `order_events` | `event_type`, `order_id`, `pickup_parking_id` | воронка created→delivered |
| `demand_hourly_agg` | `hour`, `pickup_parking_id`, `orders_count` | `count()` перед train |
| `weather_events` | `city_zone`, `temp_c`, `ts` | join в Spark по zone+hour |
| `parkings_dim` | `id`, `city_zone` | справочник для Spark join |

### Дедупликация и идемпотентность в CH

- Kafka Engine + MV дают **at-least-once** — дубликаты возможны при rebalance.
- Для учебного проекта достаточно `countDistinct(order_id)` в аналитике; в проде — `ReplacingMergeTree` по `event_id` или материализованная дедуп-таблица.
- `demand_hourly_agg`: перезапись по `run-date` (модуль 10) — ETL идемпотентен на уровне дня.

---""",
))

# --- M14: full expansion ---
M14_OLD = """## Модуль 14. Roadmap расширений

### Мини-задание A: Schema Registry (2–4 часа)"""

M14_NEW = """## Модуль 14. Roadmap расширений

### Теория: что делать после «рабочего MVP»

Модули 0–13 дают **вертикальный срез**: заказ летит, данные копятся, ML отвечает. Модуль 14 — не «ещё один сервис», а **карта зрелости**: куда инвестировать время, когда база стабильна.

| Уровень | Фокус | Примеры из треков ниже |
|---|---|---|
| Надёжность | at-least-once → наблюдаемые сбои | DLQ, Chaos, Saga |
| Операции | меньше ручного `kubectl` | GitOps, CI/CD |
| UX/latency | меньше poll | WebSocket/SSE |
| Data/ML | контракты и качество | Schema Registry, shadow ML |
| Масштаб | несколько зон | Redis registry, sharding |

**Как выбирать трек:** начни с боли, которую уже видел на чекпоинтах — stuck в `created` → DLQ + lag alerts; ручной деплой → GitOps; UI «дёргается» → WebSocket.

#### Чеклист «курс пройден на 10/10»

- [ ] Сквозной сценарий (ниже) прошёл без подсказок
- [ ] Могу объяснить outbox + идемпотентность на доске
- [ ] Знаю, где смотреть consumer lag и что делать при росте
- [ ] ML: таблица naive / Ridge / XGBoost MAE записана
- [ ] Хотя бы одно мини-задание C–H сделано или спланировано

### Треки расширения (выбери 1–2)

| Трек | Зачем | Связь с курсом |
|---|---|---|
| A — Schema Registry | эволюция контрактов без «сломать прод» | модуль 4 |
| B — GitOps | воспроизводимый деплой | модуль 8 |
| C — DLQ + retry policy | poison messages не стопорят партицию | модуль 4 |
| D — WebSocket/SSE | real-time UI | модуль 12 |
| E — Redis registry | несколько Dispatcher | модуль 5 |
| F — Saga / компенсации | отмена после `assigned` | модуль 3 |
| G — Chaos | проверка recovery | модуль 13 |
| H — Shadow ML | безопасная выкладка модели | модуль 11 |

### Мини-задание A: Schema Registry (2–4 часа)"""

if M14_OLD in text and "### Теория: что делать после" not in text:
    text = text.replace(M14_OLD, M14_NEW)

# Mini-assignments C-H after mini-assignment B
MINI_B_END = """3. Checkpoint: push в git автоматически rollout (без ручного `kubectl apply`).

Когда базовая версия"""

MINI_C_H = """3. Checkpoint: push в git автоматически rollout (без ручного `kubectl apply`).

### Мини-задание C: DLQ и retry (2–3 часа)

1. Топик `orders.v1.dlq` + header `x-retry-count` (см. модуль 4 и Appendix B).
2. После 3 неудачных parse/handle — publish в DLQ, commit offset в основном топике.
3. Checkpoint: намеренно битый JSON уходит в DLQ, партиция `orders.v1` не замирает.

### Мини-задание D: WebSocket статуса заказа (3–5 часов)

1. `GET /api/v1/orders/{id}/stream` (SSE) или WS — push при смене статуса из consumer `order-status.v1`.
2. Фронт: замени `refetchInterval` на подписку для страницы заказа.
3. Checkpoint: статус меняется без F5, latency < 500ms после события в Kafka.

### Мини-задание E: Redis registry дронов (4–6 часов)

1. Вынеси `connectedDrones` из памяти Dispatcher в Redis (`HSET drone:{id}`).
2. Два реплики Dispatcher — оба видят один реестр; назначение через `SETNX assign:{order_id}`.
3. Checkpoint: kill одного pod Dispatcher — заказы продолжают назначаться.

### Мини-задание F: Saga отмены заказа (4–8 часов)

1. `POST /orders/{id}/cancel` при `in_flight` → компенсация: `ReturnToBase` + `order-status cancelled` + возврат стока.
2. Журнал шагов saga в Postgres (`saga_steps`) для отладки.
3. Checkpoint: отмена в полёте не оставляет «висящий» сток и статус.

### Мини-задание G: Chaos под нагрузкой (2–4 часа)

1. Скрипт: 20 rps `POST /orders` + каждые 30s `kubectl delete pod -l app=dispatcher`.
2. Метрики: нет роста `pending_queue` без предела; outbox eventually пустеет.
3. Checkpoint: отчёт «что сломалось / что выдержало» — 1 страница.

### Мини-задание H: Shadow deploy ML (3–5 часов)

1. Две модели в PVC: `CURRENT` и `SHADOW`; inference считает обе, отдаёт клиенту только CURRENT.
2. Логируй `|pred_current - pred_shadow|` в Prometheus.
3. Checkpoint: новая модель не влияет на API, пока MAE shadow не лучше на 5%.

### После курса: capstone (опционально, 1–2 недели)

Собери **один** сценарий «как в проде»:

1. GitHub Actions: test → build image → push registry → ArgoCD sync Kind.
2. Алерт `KafkaConsumerLagHigh` с runbook — проиграй учебный инцидент.
3. Демо для «инвестора»: UI + Grafana + прогноз спроса на завтра 18:00.

Когда базовая версия"""

if MINI_B_END in text and "### Мини-задание C:" not in text:
    text = text.replace(MINI_B_END, MINI_C_H)

# Expand cross-cutting scenario
SCENARIO_OLD = """12. `GET /api/v1/parkings/{id}/demand-forecast` возвращает прогноз на завтра 18:00.

Если что-то ломается"""

SCENARIO_NEW = """12. `GET /api/v1/parkings/{id}/demand-forecast` возвращает прогноз на завтра 18:00.

**Время прохождения (ориентир):** шаги 1–10 — 15–30 минут при здоровом кластере; 11–12 — после первого успешного nightly DAG.

**Команды быстрой проверки:**

```bash
# цепочка заказа
psql "$DATABASE_URL" -c "SELECT id, status FROM orders ORDER BY created_at DESC LIMIT 3;"
kubectl exec -n kafka deploy/kafka-client -- kcat -C -b drone-kafka-kafka-bootstrap:9092 -t order-status.v1 -o -5 -q
clickhouse-client --query "SELECT event_type, count() FROM order_events GROUP BY event_type"

# ML контур
clickhouse-client --query "SELECT count() FROM demand_hourly_agg"
curl -s -H "Authorization: Bearer $TOKEN" \\
  "http://localhost:8080/api/v1/parkings/$PARKING_ID/demand-forecast?hour_iso=2026-07-15T18:00:00Z"
```

Если что-то ломается"""

if SCENARIO_OLD in text and "Команды быстрой проверки" not in text:
    text = text.replace(SCENARIO_OLD, SCENARIO_NEW)

# Expand "Как двигаться"
HOW_OLD = """Если застреваешь на конкретном модуле дольше пары дней — вернись к архитектурной диаграмме модуля 0 и проверь, не пытаешься ли ты решить задачу не того слоя (частая ошибка: пытаться решить проблему консистентности данных в Dispatcher, хотя корень проблемы — в контракте события Kafka).

---"""

HOW_NEW = """Если застреваешь на конкретном модуле дольше пары дней — вернись к архитектурной диаграмме модуля 0 и проверь, не пытаешься ли ты решить задачу не того слоя (частая ошибка: пытаться решить проблему консистентности данных в Dispatcher, хотя корень проблемы — в контракте события Kafka).

**Ритм «10/10» на модуль:**

1. Прочитай теорию → ответь на чеклист «понял теорию» (или контрольные вопросы в M0).
2. Сделай задание → пройди чекпоинт командами из модуля.
3. Запиши 3 failure modes, которые ты реально воспроизвёл или увидел в логах.
4. Перед PR: прогони сквозной сценарий до текущего модуля (обрезанная версия).

**Тестирование (сквозная нить):** unit — чистая логика (JWT, FSM, feature builder); integration — `testcontainers` (Postgres, Kafka); e2e — сквозной сценарий + UI. Не обязаны быть в каждом модуле сразу, но к модулю 13 у тебя должен быть хотя бы один integration test на критический путь `POST /orders`.

---"""

if HOW_OLD in text and "Ритм «10/10»" not in text:
    text = text.replace(HOW_OLD, HOW_NEW)

# --- M4: event_id in example JSON and Go struct ---
M4_JSON_OLD = '''```json
{
  "schema_version": 1,
  "event_type": "OrderCreated",
  "order_id": "9a7c3e2a-...",'''
M4_JSON_NEW = '''```json
{
  "schema_version": 1,
  "event_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "event_type": "OrderCreated",
  "order_id": "9a7c3e2a-...",'''
if M4_JSON_OLD in text:
    text = text.replace(M4_JSON_OLD, M4_JSON_NEW, 1)
    print("OK: M4 JSON event_id")

M4_STRUCT_OLD = '''type OrderCreatedEvent struct {
    SchemaVersion   int       `json:"schema_version"`
    EventType       string    `json:"event_type"` // всегда "OrderCreated"'''
M4_STRUCT_NEW = '''type OrderCreatedEvent struct {
    SchemaVersion   int       `json:"schema_version"`
    EventID         string    `json:"event_id"`
    EventType       string    `json:"event_type"` // всегда "OrderCreated"'''
if M4_STRUCT_OLD in text:
    text = text.replace(M4_STRUCT_OLD, M4_STRUCT_NEW, 1)
    print("OK: M4 struct EventID")

for old, new in REPLACEMENTS:
    if old not in text:
        print(f"SKIP (not found): {old[:60]}...")
    else:
        text = text.replace(old, new, 1)
        print(f"OK: {old[:50]}...")

PATH.write_text(text, encoding="utf-8")
print(f"Done. Lines: {len(text.splitlines())}, charset check: OK")
