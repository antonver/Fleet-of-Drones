#!/usr/bin/env python3
"""Insert theory depth blocks into drone-delivery-course.md (one-time upgrade)."""
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "drone-delivery-course.md"
text = PATH.read_text(encoding="utf-8")

INSERTIONS = [
    (
        "### Пример (как читать этот курс)",
        r"""
#### Согласованность: что видит пользователь

Между `202 Accepted` и `assigned` в UI проходит **2–10 секунд** — это нормально. Клиент поллит **Postgres**, а не Kafka. **Eventual consistency:** UI может показывать `created`, пока Dispatcher уже назначил дрон — разные слои с разной задержкой.

| Источник | Для чего | Модель |
|---|---|---|
| Postgres `orders.status` | UI клиента | strong в Backend |
| Kafka `orders.v1` | работа Dispatcher | ordered per `order_id` |
| Registry Dispatcher | кто idle сейчас | strong в одном процессе |
| ClickHouse | аналитика, ML | eventual |

#### At-least-once и outbox (до модуля 4)

`POST /orders` → **одна TX**: order + outbox + stock → commit → relay → Kafka. Дубликаты неизбежны (at-least-once) → **идемпотентный consumer** + `event_id`.

#### Failure modes (happy path)

| Сбой | Симптом | Что делать |
|---|---|---|
| relay упал | событие в outbox | relay после рестарта |
| gRPC disconnect | нет телеметрии | drone offline event |
| consumer lag | UI отстаёт | метрика lag (M13) |
| duplicate event | два OrderCreated | skip по `order_id` |

#### Kafka — ментальная модель

Log (не очередь), partition = порядок внутри ключа, consumer group = параллелизм, **lag** = отставание Dispatcher.

#### gRPC bidi — зачем

Долгоживущий канал команд + телеметрия ~2 Hz; REST polling не масштабируется на N дронов.

#### K8s preview

Pod / Service / Ingress; liveness vs readiness; StatefulSet для identity дрона.

#### Контрольные вопросы

1. Почему Backend не зовёт дрон напрямую? 2. Источник правды статуса в UI? 3. Зачем outbox? 4. Зачем ключ `order_id`? 5. Почему телеметрия не в Postgres?

""",
    ),
    (
        "## Модуль 1.",
        None,
    ),
]

# Module-specific: insert before first ### Пример after each module header
MODULE_BLOCKS = {
    1: """
#### Docker: слои, сети, тома

**Слои:** каждая строка Dockerfile = слой с кэшем. `go.mod` → `go mod download` → `COPY .` — осознанный порядок. Команды: `docker history`, `.dockerignore`.

**Сети:** хост (`localhost:5432`) → compose-сеть (`postgres:5432`) → kind (`kind-registry:5000`). Таблица «откуда подключаюсь × hostname:port».

**Тома:** compose `pgdata` vs K8s PVC; `compose down -v` удаляет данные.

#### Kind vs прод

| | Kind | EKS/GKE |
|---|---|---|
| Манифесты | те же API | те же |
| LoadBalancer | Ingress/NodePort | cloud LB |
| Storage | local-path | EBS/GD |

#### Почему монорепо

`proto/` — один контракт; `deploy/` — единая точка правды; атомарные изменения API. Три `go.mod` — независимые релизы сервисов.

#### Ежедневный workflow (режим A)

`make compose-up` → `go run` backend → `make infra-check`. Kind не трогаем до M8.

#### Чеклист «понял теорию»

- [ ] Объясняю три сети: хост / compose / kind
- [ ] Знаю разницу image vs container vs layer
- [ ] Понимаю, зачем `deploy/` отдельно от кода

""",
    2: """
#### JWT: внутренности и угрозы

Токен = `header.payload.signature` (base64url). Проверяй `SigningMethodHMAC` — защита от alg:none. **AuthN** (кто ты) vs **AuthZ** (что можно) — JWT даёт identity; `403` через `RequireRole("admin")`.

#### Middleware chain

`Logging → Recover → Auth` — порядок важен. Panic recovery обязателен.

#### bcrypt и security

Constant-time compare; лимит 72 байта пароля; rate-limit на login; refresh через `crypto/rand`; reuse detection при ротации.

#### Транзакция refresh

`BEGIN` → SELECT refresh FOR UPDATE → revoke old → INSERT new → COMMIT.

#### Тестирование (обязательно)

```go
func TestLogin_WrongPassword(t *testing.T) {
    h := NewAuthHandler(fakeRepo, tokenSvc)
    rr := httptest.NewRecorder()
    req := httptest.NewRequest(http.MethodPost, "/auth/login", strings.NewReader(`{"email":"a@b.c","password":"wrong"}`))
    h.ServeHTTP(rr, req)
    if rr.Code != http.StatusUnauthorized { t.Fatalf("got %d", rr.Code) }
}
```

#### Чеклист «понял теорию»

- [ ] Декодирую JWT payload вручную
- [ ] Пишу table-driven тест хендлера с fake repo
- [ ] Объясняю, почему refresh в транзакции

""",
    3: """
#### Инварианты домена

| Сущность | Инвариант |
|---|---|
| Product | `stock_qty >= 0`, `weight_g > 0` |
| Order | `pickup_parking_id` = снимок склада; dropoff ∈ [0,100]² |
| Drone | Backend в M3 только читает |

`pickup_parking_id` денормализован **намеренно** — снимок на момент заказа.

#### FSM заказа (Backend в M3)

| From | To | Действие |
|---|---|---|
| — | `created` | POST /orders |
| `created`,`queued` | `cancelled` | POST /cancel + return stock |

#### CRUD read-path

`GET /parkings` — без TX, без outbox. Паттерн: sqlc List → repo → handler → JSON.

#### DB constraints

```sql
stock_qty INT NOT NULL CHECK (stock_qty >= 0),
status TEXT NOT NULL CHECK (status IN ('created','queued',...))
```

#### Cursor pagination

`cursor = base64(created_at|id)`; `WHERE (created_at, id) < ($ts, $id)`.

> **Канонический `CreateOrder`:** в одной TX — idempotency check → `GetForUpdate` product → validate coords → decrement → insert order → **insert outbox** → insert idempotency key. Пример в задании п.2–3 — полный; урезанный фрагмент выше только для чтения flow.

#### Чеклист «понял теорию»

- [ ] Outbox в той же TX, что order
- [ ] Могу реализовать List без копирования CreateOrder
- [ ] Знаю, кто инициирует `created → queued` (M4 consumer)

""",
    4: """
#### Rebalance consumer group

При падении consumer до commit — rebalance отдаёт партицию другому → **дубликат** (at-least-once). Практика: 2 реплики Dispatcher, `kafka-consumer-groups.sh --describe`.

#### Exactly-once: реальность

Producer idempotence ≠ EOS end-to-end. Курс: **at-least-once + идемпотентность** по `order_id` / `event_id`.

#### Schema evolution

| Изменение | Безопасно? |
|---|---|
| optional поле | да |
| смена типа | нет → новый топик `.v2` |

В payload **`event_id`** (UUID outbox) — dedup.

#### Когда НЕ Kafka

Request/response с немедленным ответом → REST. Мало подписчиков → Redis/Celery. Низкая латентность <10ms → не Kafka.

#### Consumer `!assigned` — стратегия A

Commit + `EnqueuePending` — не блокировать партицию. Идемпотентность по `order_id` обязательна.

#### Чеклист «понял теорию»

- [ ] Объясняю lag и rebalance
- [ ] Знаю три источника дубликатов
- [ ] Могу назвать, когда Kafka — overkill

""",
    5: """
#### TOCTOU и `ReserveBestDrone`

`FindDrone` + отдельный `MarkAssigned` = гонка. **Атомарно:** выбор + `MarkAssigned` под одним `Lock`, или optimistic retry на `ErrDroneNotIdle`.

#### `assignedOrders` + `pendingIDs`

| Map | Ключ | Значение |
|---|---|---|
| assignedOrders | order_id | drone_id |
| pendingIDs | order_id | struct{} |

Повторный `OrderCreated` → skip, commit offset.

#### Матрица отказов

| # | Сбой | Mitigation |
|---|---|---|
| 1 | gRPC fail после assign | `MarkIdle` compensate |
| 2 | Publish OK, commit fail | идемпотентность |
| 3 | 2 Dispatcher без Redis | split-brain — антипаттерн |

#### Backpressure

`pending_depth` + метрика; event-driven `RetryAll` на `MarkIdle`, не только ticker 2s.

#### CAP: три истины

Postgres (strong UI) vs registry (strong local) vs Kafka (eventual). При ошибке Publish — **fail assign**, не commit.

#### Чеклист «понял теорию»

- [ ] Pending ≠ Kafka topic
- [ ] Объясняю TOCTOU
- [ ] Знаю, почему 2 реплики без Redis — плохо

""",
    6: """
#### Стек: TCP → HTTP/2 → gRPC frame → protobuf

Один `Connect` RPC = один HTTP/2 stream. `io.EOF` в `Recv` = peer закрыл stream.

#### Protobuf wire (минимум)

Tag = (field_number << 3) | wire_type. **Нельзя** менять тип поля с тем же номером.

#### Deadlines

`context.WithTimeout` на Dial; `stream.Context().Done()` в reader. `time.After` в SendMission ≠ gRPC deadline.

#### Два уровня ошибок

| Уровень | Пример | Retry? |
|---|---|---|
| RPC failed | InvalidArgument | нет |
| Stream broken | Unavailable | да + backoff |
| Business | MissionEvent failed | обработать в FSM |

#### Proto evolution

`reserved` для удалённых полей; `drone.v2` при breaking change.

#### Чеклист «понял теорию»

- [ ] Объясняю bidi vs unary
- [ ] Знаю, зачем keepalive
- [ ] Различаю RPC error и MissionEvent failed

""",
    7: """
#### FSM design (не только switch)

Таблица `(state, event, guard) → (next, actions)`. `low_battery` в диаграмме — guard → `failed` + `returning`, не отдельный долгий status.

#### Fixed timestep

`dt = 500ms` фиксирован; `step = speed * dt`. Epsilon 0.5m — иначе дискретный шаг не «попадёт» в точку.

#### Координаты

Плоскость XY в метрах, origin (0,0), согласована с SVG `viewBox 0 0 100 100` и seed.

#### Телеметрия: trade-offs

| Hz | UI | Storage |
|---|---|---|
| 2 | MVP курса | баланс |
| 10 | плавно | ×5 |

Warning 15% (event) vs fail 10% (mission) — разные пороги.

#### Тестирование симулятора

Table-driven FSM tests; injectable ticker; property: battery не растёт в полёте.

#### Чеклист «понял теорию»

- [ ] Таблица illegal transitions
- [ ] Один table-driven тест FSM
- [ ] Объясняю continuous vs discrete events

""",
    8: """
#### Reconciliation loop

`kubectl apply` → apiserver → etcd → controllers → kubelet. **Ты не создаёшь Pod** — ReplicaSet создаёт.

#### Service discovery

`backend.drone-delivery.svc.cluster.local` → ClusterIP → Endpoints (только Ready) → Pod IP.

```bash
kubectl get endpointslices -n drone-delivery -l kubernetes.io/service-name=backend
kubectl run -it --rm debug --image=busybox --restart=Never -- nslookup backend.drone-delivery.svc.cluster.local
```

#### Rolling update

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }
imagePullPolicy: Always  # для :dev в local registry
```

#### Debug runbook

| Симптом | Команда |
|---|---|
| CrashLoopBackOff | `kubectl logs --previous` |
| ImagePullBackOff | `kubectl describe pod` |
| Service dead | `kubectl get endpoints` |

#### Helm vs Kustomize

Kustomize — наши сервисы; Helm — Strimzi, Airflow, Prometheus.

#### Чеклист «понял теорию»

- [ ] DNS → Service → Pod
- [ ] Liveness vs readiness
- [ ] Пароль только в Secret, не ConfigMap

""",
    9: """
#### At-least-once и дубликаты

Kafka Engine → at-least-once → возможны дубли. `event_id` + `ReplacingMergeTree` или `argMax` в запросах.

#### Быстрые запросы

Фильтр по `event_date`; `PREWHERE` для селективных условий; `EXPLAIN indexes = 1`.

#### Granules

~8192 строк; min/max по ORDER BY — пропуск granules при фильтре.

#### Postgres vs ClickHouse

| Вопрос | Postgres | CH |
|---|---|---|
| UPDATE статуса | ✓ | ✗ |
| Агрегат за месяц | ✗ | ✓ |
| Point lookup UI | ✓ | не цель |

#### Чеклист «понял теорию»

- [ ] Объясняю Kafka Engine → MV → MergeTree
- [ ] Знаю, почему дубли в CH — норма при at-least-once
- [ ] Пишу запрос с фильтром по партиции

""",
    10: """
#### Scheduling и data interval

DAG run за `2026-07-14` обрабатывает **данные за интервал** (не «сейчас»). В Pod: `--run-date {{ ds }}`. `catchup=False`; `max_active_runs=1`.

#### Идемпотентный load

Перед append: `ALTER TABLE demand_hourly_agg DELETE WHERE toDate(hour) = '{{ ds }}'`. Два trigger подряд → `count(*)` не растёт.

#### Spark execution

Transformations (lazy) vs Actions (`write`, `count`). Shuffle при `groupBy` — смотри `.explain()`. `broadcast(parkings_dim)` если мало.

#### DQ task

После spark: `assert row_count > 0`, `dup_count == 0`.

#### Чеклист «понял теорию»

- [ ] За какой день считает run с logical_date
- [ ] Почему append без delete опасен
- [ ] Где в плане Exchange (shuffle)

""",
    11: """
#### Горизонт прогноза

Предсказываем `orders_count` для часа **H**, фичи доступны **до** начала H (лаги < H).

#### Naive baselines (обязательны)

1. naive-24h: ŷ = lag_24h  2. Ridge  3. XGBoost — сравни MAE; если XGBoost ≈ naive — не усложняй.

#### Bias–variance

Сравни `MAE_train` vs `MAE_test`; разрыв = переобучение.

#### Leakage checklist

- time split only
- **`factorize` / `parking_map` только на train** после split
- train на факт погоде, inference на прогнозе — осознанный skew

#### Production ML

Pre-publish gate: не публикуй, если MAE хуже текущей на 5%. Мониторинг actual vs predicted.

> **Исправь код:** `parking_map` и `factorize` строй **после** `time_based_split`, только из train.

#### Чеклист «понял теорию»

- [ ] Таблица naive / Ridge / XGBoost MAE
- [ ] Объясняю train/serve контракт фич
- [ ] Знаю, когда Ridge достаточно

""",
    12: """
#### Как React думает об UI

Событие → setState / Query invalidation → re-render. Правила хуков.

| Задача | Инструмент |
|---|---|
| Форма | useState |
| API read | useQuery |
| API write | **useMutation** |
| Auth глобально | useContext + AuthProvider |

#### Loading / error / empty

```tsx
if (isLoading) return <Skeleton />;
if (isError) return <ErrorPanel error={error} onRetry={refetch} />;
```

#### Poll vs push

| | Poll | WebSocket |
|---|---|---|
| Задержка | 1–2s | мгновенно |
| Backend | REST есть | новый endpoint |

MVP polлит **Postgres status**, не Kafka.

#### Ошибки API

Парси `{ error: { code, message } }` из модуля 0. `out_of_stock` → toast у товара.

#### a11y минимум

`<label htmlFor>`, `aria-live="polite"` на статусе заказа.

#### Чеклист «понял теорию»

- [ ] AuthProvider + useAuth
- [ ] useMutation для createOrder
- [ ] Logout → queryClient.clear()

""",
    13: """
#### SLI, SLO, error budget

| Сервис | SLI | SLO |
|---|---|---|
| Backend | доля 2xx на POST /orders | 99.5% / 30d |
| Dispatcher | p95 assign latency | < 2s |

Алерт на **нарушение SLO**, не на CPU > 80%.

#### Alert design

Symptom-based; `for: 5m`; runbook в annotations; избегай alert fatigue.

```yaml
- alert: KafkaConsumerLagHigh
  expr: kafka_consumergroup_lag{topic="orders.v1"} > 500
  for: 5m
  annotations:
    runbook: "kubectl logs deploy/dispatcher; check connected_drones"
```

#### Incident workflow

1. Grafana lag/RPS 2. pending_queue 3. logs по trace_id 4. (stretch) Jaeger 5. гипотеза → фикс

#### trace_id в логах — обязательно

Каждый лог цепочки order → Kafka → dispatcher с `trace_id`.

#### Чеклист «понял теорию»

- [ ] 2 PrometheusRule с runbook
- [ ] RED на HTTP entrypoints
- [ ] Прошёл учебный инцидент вручную

""",
}

def insert_before_primer(module_num: int, block: str) -> None:
    global text
    header = f"## Модуль {module_num}."
    start = text.find(header)
    if start == -1:
        raise SystemExit(f"Module {module_num} not found")
    end = text.find("\n## ", start + 1)
    if end == -1:
        end = len(text)
    section = text[start:end]
    marker = "### Пример"
    idx = section.find(marker)
    if idx == -1:
        raise SystemExit(f"No ### Пример in module {module_num}")
    insert_at = start + idx
    if block.strip() in text[start:end]:
        print(f"Module {module_num}: already has block, skip")
        return
    text = text[:insert_at] + block + "\n" + text[insert_at:]
    print(f"Module {module_num}: inserted {len(block)} chars")

# M0 special
m0_marker = "### Пример (как читать этот курс)"
m0_block = INSERTIONS[0][1]
if m0_block.strip() not in text:
    pos = text.find(m0_marker)
    if pos == -1:
        raise SystemExit("M0 marker not found")
    text = text[:pos] + m0_block + "\n" + text[pos:]
    print("Module 0: inserted")

for mod, block in MODULE_BLOCKS.items():
    insert_before_primer(mod, block)

# Fix M0 airflow DAG line
text = text.replace(
    "`extract_raw_events → spark_aggregate → load_to_clickhouse → train_model → publish_model`",
    "`read_ch_tables → spark_aggregate → load_demand_hourly_agg → train_model → publish_model`",
)

PATH.write_text(text, encoding="utf-8")
print(f"Done. Lines: {len(text.splitlines())}")
