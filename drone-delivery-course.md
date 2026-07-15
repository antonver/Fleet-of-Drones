# DroneDelivery: курс по построению распределённой системы доставки дронами

> **Формат каждого урока:** Теория → Пример (похожий, но не копируй слепо) → Задание (этап проекта) → Чекпоинт (команды, которые доказывают, что ты сделал правильно) → Частые ошибки.
>
> **Принцип курса:** ты не должен гуглить «как написать gRPC endpoint» или «как поднять Kafka в Kind» — всё есть здесь. Если чего-то нет — это баг курса, а не твоя задача.
>
> **Стек:** Go 1.23+ (backend, dispatcher, dronesim), React 18 + Vite + TypeScript, PostgreSQL 16, Redis 7 (кэш, rate-limit, опционально реестр дронов), Kafka 3.7 (Strimzi), gRPC + protobuf, Kubernetes Kind, ClickHouse (Altinity Operator), Apache Airflow 2.x, PySpark 3.5, XGBoost/scikit-learn, Prometheus/Grafana/Jaeger.
>
> **Оценка времени:** 8–14 недель при 10–15 часах в неделю. Модули 0–7 — обязательный «операционный» контур (заказ реально летит). Модули 8–13 — продакшен-обвязка и data/ML.
>
> **Интерактивный трекер:** `cd course-ui && npm install && npm run dev` → [http://localhost:5173](http://localhost:5173)

---

## Оглавление

### Часть I — Фундамент
- [ ] [Перед началом: инструменты, глоссарий, локальная разработка](#перед-началом-инструменты-глоссарий-локальная-разработка)
- [ ] [Модуль 0. Архитектура системы и roadmap](#модуль-0-архитектура-системы-и-roadmap)
- [ ] [Модуль 1. Инфраструктура: Kind, Docker, CI-скелет](#модуль-1-инфраструктура-kind-docker-структура-репозитория)

### Часть II — Операционный контур (заказ летит)
- [ ] [Модуль 2. Backend API: аутентификация и пользователи](#модуль-2-backend-api-go-аутентификация-и-пользователи)
- [ ] [Модуль 3. Backend API: паркинги, дроны, товары, заказы](#модуль-3-backend-api-go-паркинги-дроны-товары-заказы)
- [ ] [Модуль 4. Kafka: событийная шина](#модуль-4-kafka-событийная-шина-заказов)
- [ ] [Модуль 5. Dispatcher: назначение дронов](#модуль-5-dispatcher-service-назначение-дронов-заказам)
- [ ] [Модуль 6. gRPC Dispatcher ↔ Drone](#модуль-6-grpc-протокол-dispatcher--drone)
- [ ] [Модуль 7. Drone Simulator: физика и FSM](#модуль-7-drone-simulator-service-физика-батарея-состояние)

### Часть III — Продакшен и data
- [ ] [Модуль 8. Kubernetes: полный деплой в Kind](#модуль-8-kubernetes-деплой-всей-системы-в-kind)
- [ ] [Модуль 9. ClickHouse: OLAP и Kafka Engine](#модуль-9-clickhouse-аналитическое-хранилище-событий)
- [ ] [Модуль 10. Airflow + PySpark: ночной ETL](#модуль-10-airflow--pyspark-ночной-etl)
- [ ] [Модуль 11. ML: прогноз спроса и ETA](#модуль-11-ml-прогноз-спроса-на-основе-погоды-и-истории-заказов)
- [ ] [Модуль 12. Frontend React](#модуль-12-frontend-react-личный-кабинет-клиента-и-дашборд-диспетчера)
- [ ] [Модуль 13. Observability](#модуль-13-observability-prometheus-grafana-трейсинг)
- [ ] [Модуль 14. Roadmap расширений](#модуль-14-roadmap-расширений)
  - [ ] [Мини-задание: Gin — перепиши роутер на Gin](#мини-задание-gin-перепиши-роутер-на-gin)

### Справочники (держи открытыми во время работы)
- [ ] [Приложение: миграция с FleetOfDrones](#приложение-миграция-с-fleetofdrones)
- [ ] [Приложение A. Полный каталог REST API](#приложение-a-полный-каталог-rest-api)
- [ ] [Приложение B. Kafka: топики, события, заголовки](#приложение-b-kafka-топики-события-заголовки)
- [ ] [Приложение C. gRPC: все сообщения и сценарии](#приложение-c-grpc-все-сообщения-и-сценарии)
- [ ] [Приложение D. Переменные окружения](#приложение-d-переменные-окружения)
- [ ] [Приложение E. Схема Postgres (итоговая)](#приложение-e-схема-postgres-итоговая)
- [ ] [Приложение F. Что именно слать в Kafka от дронов](#приложение-f-что-именно-слать-в-kafka-от-дронов)
- [ ] [Приложение G. ClickHouse: итоговая схема](#приложение-g-clickhouse-итоговая-схема)
- [ ] [Приложение I. Seed-данные и сиды](#приложение-i-seed-данные-и-сиды)

---

## Перед началом: инструменты, глоссарий, локальная разработка

### Что установить (версии зафиксированы — не «последняя», а совместимая)

| Инструмент | Минимальная версия | Зачем |
|---|---|---|
| Docker Desktop / colima | Docker 24+ | образы, Kind, testcontainers |
| kind | 0.24+ | локальный Kubernetes |
| kubectl | 1.29+ | управление кластером |
| helm | 3.14+ | Kafka, Airflow, Prometheus |
| go | 1.23+ | все Go-сервисы |
| node + pnpm | Node 20, pnpm 9 | фронтенд |
| protoc + плагины | protoc 25+, `protoc-gen-go`, `protoc-gen-go-grpc` | gRPC |
| goose или golang-migrate | любая свежая | миграции SQL |
| sqlc | 1.27+ | генерация Go из SQL |
| kcat (kafkacat) | опционально | отладка Kafka без кода |
| grpcurl | опционально | отладка gRPC без кода |

Установка protoc-плагинов Go:

```bash
go install google.golang.org/protobuf/cmd/protoc-gen-go@latest
go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@latest
export PATH="$PATH:$(go env GOPATH)/bin"
```
### Глоссарий (читай один раз, возвращайся при необходимости)

- **Parking (паркинг)** — точка на карте: стоянка дронов и мини-склад товаров. У паркинга есть координаты `(pos_x, pos_y)` и `capacity`.
- **Dispatcher (диспетчерская)** — сервис, который *в реальном времени* назначает дронов на заказы и держит gRPC-связь с дронами. Не хранит пользователей.
- **Backend API** — единственная точка входа для клиентов (REST). Владеет Postgres: users, orders, products.
- **Outbox** — таблица в Postgres + фоновый relay: гарантирует, что событие в Kafka не потеряется при сбое после commit в БД.
- **Consumer group** — группа воркеров Kafka, которые делят партиции топика. Dispatcher = одна группа на `orders.v1`.
- **OLTP vs OLAP** — Postgres для транзакций (мало строк, много UPDATE); ClickHouse для аналитики (миллионы строк, только INSERT/SELECT агрегатов).
- **Bidi stream (gRPC)** — одно долгоживущее соединение: дрон шлёт телеметрию, диспетчер шлёт команды — в обе стороны одновременно.
- **FSM (finite state machine)** — конечный автомат дрона: `idle → flying → delivered → charging`.

### Go для Pythonista (читай, если Go — новый язык)

Ты уже знаешь Python/FastAPI — вот прямые аналоги в Go. **Возвращайся сюда**, если в коде модуля встретится конструкция, которая кажется магией — почти всегда она разобрана именно здесь.

| Go | Python (примерно) | Зачем в курсе |
|---|---|---|
| `defer f()` | `try/finally` или `@contextmanager` | закрыть `rows.Close()`, `tx.Rollback()` |
| `if err != nil { return err }` | `except` / явная проверка | **нет исключений** — ошибка = значение |
| `interface` | `typing.Protocol` | `user.Repository` — мокаешь в тестах |
| `goroutine` + `chan` | `asyncio.create_task` + `Queue` | relay outbox, gRPC read/write loops |
| `http.Handler` middleware | FastAPI `Depends` / Starlette middleware | JWT, rate-limit, metrics |
| struct tags `` `json:"order_id"` `` | Pydantic `Field(alias=...)` | сериализация REST/Kafka JSON |
| `func (a *Assigner) Foo()` (pointer receiver) | метод класса, который мутирует `self` | `MarkAssigned` меняет реестр «на месте» |
| `func (p Point) Foo()` (value receiver) | метод, который получает **копию** | безопасно для маленьких read-only структур (`Point`) |
| zero value (`""`, `0`, `false`, `nil` для указателей/слайсов/map/chan) | `None` — но неявный, без исключения | забыл проинициализировать поле → тихий баг, не `AttributeError` |
| `context.Context` | нет прямого аналога; ближе к `asyncio` cancellation + explicit `request.state` | таймауты, graceful shutdown, передача `trace_id` |
| `fmt.Errorf("...: %w", err)` + `errors.Is/As` | `raise ... from err` (chained exception) | не терять исходную причину ошибки при возврате наверх |
| struct embedding (`type Foo struct { Bar }`) | наследование/mixin без явного `super()` | `UnimplementedDroneLinkServer` в gRPC-сервере |
| `select { case <-ch1: ... case <-ch2: }` | нет точного аналога; как `asyncio.wait()` по нескольким awaitables | ждать «что первое случится»: тик таймера, команда, отмена контекста |
| `switch x { case a: ...; case b: ... }` | `if/elif` (в Go **не нужен** `break` — не проваливается в следующий `case`, в отличие от C) | FSM-переходы, роутинг по типу |
| `sync.Mutex` / `sync.RWMutex` | `threading.Lock` (в asyncio почти не нужен — один event loop) | защита `map[droneID]*DroneState` от гонок при параллельных горутинах |
| `sync.WaitGroup` | `asyncio.gather(...)` / ожидание N задач | ждать завершения нескольких горутин перед выходом |
| `iota` | `enum.auto()` | автонумерация констант (в этом курсе почти не используем — статусы у нас **строки**, чтобы совпадать с JSON) |

Мини-пример `defer` + `err`:

```go
rows, err := db.Query(ctx, "SELECT ...")
if err != nil {  // проверка ошибки
    return err
}
defer rows.Close()  // отложенный вызов при выходе из функции
```
#### Pointer vs value receiver — когда метод видит "оригинал", а когда "копию"

```go
type Counter struct{ n int }

func (c *Counter) Inc() { c.n++ }      // *Counter — мутирует оригинал (как self в Python)
func (c Counter) Value() int { return c.n } // Counter — получает копию, безопасно для чтения
```
Правило для курса: если метод **меняет** состояние структуры (реестр дронов, счётчики, FSM) — пиши pointer receiver (`*T`). Если метод только **читает** маленькую структуру (`Point`, `Mission`) — можно value receiver. Смешивать оба стиля на одном типе — плохой стиль (везде выбирай один).

#### Zero value вместо `None`

В Go у переменной **всегда** есть значение, даже если ты его не задал — нет аналога `NameError`/`AttributeError` за необъявленное поле:

```go
var d Drone         // все поля = zero value: id="", batteryPct=0, mission=nil (указатель!), commandsCh=nil (канал!)
fmt.Println(d.State)
```
Ловушка: zero value для **указателя, слайса, map и канала** — это `nil`, и если забыть их инициализировать (`make(...)` / `&Foo{}`), обращение к ним может тихо "не работать" (для map/slice чтение из `nil` безопасно и просто ничего не находит) либо **паниковать** (запись в `nil` map, отправка в `nil` канал блокируется навечно). Именно поэтому в `main.go` мы явно создаём `make(chan ..., N)` и `map[string]*DroneState{}`, а не оставляем их zero-value.

#### `context.Context` — что это и зачем передаётся первым аргументом

В Python у тебя нет прямого аналога: ближе всего — явная передача deadline/cancellation-токена через все вызовы вручную (то, что `asyncio` частично скрывает). В Go это делают явно: `context.Context` — это объект, который прокидывается по всей цепочке вызовов (HTTP-хендлер → сервис → репозиторий → SQL-запрос) и переносит три вещи:

1. **Дедлайн/таймаут** — `context.WithTimeout(ctx, 3*time.Second)`: если время вышло, `ctx.Done()` закрывается, и все, кто слушает `<-ctx.Done()` (или передают `ctx` в `db.Query`), обязаны прервать работу.
2. **Отмену** — при разрыве HTTP-соединения клиентом или при graceful shutdown (`signal.Notify` + `<-quit` в `main.go`) контекст отменяется, и это распространяется вниз по всем вызовам, которые его приняли.
3. **Значения "поперёк" вызовов** (`context.WithValue`) — например, `user_id` после JWT-мидлвара, `trace_id` для трейсинга. Используй **только** для сквозных метаданных запроса, не для обычных параметров функции (иначе сигнатуры становятся нечитаемыми — если параметр важен для логики, передавай его явно).

Почему `ctx` всегда **первый** параметр функции — это чистая конвенция Go (аналог того, что `self` в Python всегда первый), линтеры (`go vet`) её проверяют.

#### Error wrapping: `%w` и `errors.Is`/`errors.As`

В Python при повторном `raise` ты обычно делаешь `raise NewError(...) from original` — Python сохраняет цепочку и печатает traceback. В Go нет исключений и трейсбека — если просто вернуть `errors.New("failed")`, ты потеряешь исходную ошибку. Решение — **error wrapping**:

```go
if err != nil {  // проверка ошибки
    return fmt.Errorf("product lookup: %w", err)  // %w оборачивает err, не теряя его
}
```
`%w` (в отличие от `%v`/`%s`) сохраняет ссылку на исходную ошибку внутри новой. Дальше по стеку вызовов можно проверить конкретную причину, не парся текст:

```go
if errors.Is(err, sql.ErrNoRows) {  // это именно «не найдено», а не любая другая ошибка БД

}
```
Правило курса: **всегда `%w`**, когда оборачиваешь ошибку для добавления контекста ("что делали, когда упало"), и **никогда** не форматируй ошибку в обычную строку (`%v`), если вызывающий код может захотеть проверить её тип.

#### `select` — ждём, что случится первым

Единственная Go-конструкция без прямого аналога в Python: `select` слушает **несколько** каналов одновременно и выполняет `case`, который сработал первым (если несколько готовы одновременно — Go выбирает случайный):

```go
select {  // единственная Go-конструкция без прямого аналога в Python
case <-ctx.Done():        // отмена/таймаут — пришло раньше
    return
case ev := <-eventsCh:    // событие пришло раньше
    handle(ev)
case <-ticker.C:           // сработал таймер — раньше остальных
    doPeriodicWork()
}
```
Ближайшая Python-интуиция — `asyncio.wait([task1, task2, task3], return_when=FIRST_COMPLETED)`, но в Go это встроенная языковая конструкция, а не функция библиотеки, и она используется почти в каждом долгоживущем `for { select {...} }`-цикле в этом курсе (relay, retry-loop, дрон-actor).

#### `switch` без `break` и struct embedding

Go `switch` **не** проваливается в следующий `case` (в отличие от C/JS) — `break` не нужен, он неявный:

```go
switch status {
case "idle":

case "flying_to_pickup", "flying_to_dropoff":

default:

}
```
Struct embedding — способ "подмешать" методы одного типа в другой без наследования в OOP-смысле:

```go
type droneLinkServer struct {
    dronepb.UnimplementedDroneLinkServer  // embedding: даёт «заглушки» всех методов интерфейса
    reg *registry.Registry
}
```
`UnimplementedDroneLinkServer` — сгенерированный protoc код с пустыми реализациями всех RPC-методов сервиса. Embedding даёт `droneLinkServer` эти методы "бесплатно" (как если бы ты унаследовал от базового класса) — тебе остаётся переопределить только `Connect`, который реально нужен. Если в будущем в `.proto` добавят новый RPC, код не перестанет компилироваться (за счёт заглушки), просто новый метод будет возвращать `Unimplemented` — это специально придумано для совместимости при эволюции API.

#### `sync.Mutex` / `sync.RWMutex` — защита общей памяти между горутинами

В Python (даже с потоками) GIL сильно снижает риск гонок на простых операциях, а в `asyncio` весь код выполняется в одном потоке — гонок почти нет "из коробки". В Go горутины — это реальный параллелизм на нескольких ядрах, и `map`, доступная из нескольких горутин без защиты, — это гонка данных (`go test -race` её найдёт, а в проде — случайная паника или порча данных).

`sync.RWMutex` — мьютекс с двумя видами блокировки: `RLock()`/`RUnlock()` — "я читаю, пусть другие читатели тоже заходят, но писателей не пускать", `Lock()`/`Unlock()` — "я пишу, вообще никого не пускать". Используй `RWMutex` вместо обычного `Mutex`, когда читателей значительно больше, чем писателей (как в реестре дронов Dispatcher: `FindDrone` читает часто, `MarkAssigned` пишет редко):

```go
a.mu.RLock()         // разрешает параллельное чтение другим RLock-ерам
defer a.mu.RUnlock() // снимется даже если ниже будет return из середины функции

```
Правило: **всегда** `defer mu.Unlock()` сразу после `Lock()` (или `RUnlock()` после `RLock()`) — так блокировка гарантированно снимется при любом пути выхода из функции, включая панику.

### Python / ML-инструменты (модули 10–11)

| Инструмент | Версия | Зачем |
|---|---|---|
| Python | 3.11+ | Airflow, Spark jobs, ML |
| venv / uv | любой | изоляция зависимостей |
| FastAPI + uvicorn | свежие | inference-сервис |
| xgboost, scikit-learn | 2.x / 1.5+ | обучение модели |
| PySpark | 3.5 | ночной ETL |
| clickhouse-connect | 0.7+ | чтение агрегатов из CH |

### Два режима разработки (важно!)

**Режим A — «быстрый цикл» (модули 2–7):** `docker compose` на машине, без Kind. Kafka/Postgres/Redis в compose, Go-сервисы запускаешь `go run` из IDE. Kind подключаешь с модуля 8.

**Режим B — «как в проде» (модули 8+):** всё в Kind, образы в локальном registry `localhost:5001`.

Файл `deploy/compose/docker-compose.dev.yaml` — создай сразу в модуле 1:

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: drone
      POSTGRES_PASSWORD: drone
      POSTGRES_DB: drone
    ports: ["5432:5432"]
    volumes: ["pgdata:/var/lib/postgresql/data"]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

  kafka:
    image: bitnami/kafka:3.7
    ports: ["9092:9092"]
    environment:
      KAFKA_CFG_NODE_ID: 0
      KAFKA_CFG_PROCESS_ROLES: controller,broker
      KAFKA_CFG_LISTENERS: PLAINTEXT://:9092,CONTROLLER://:9093
      KAFKA_CFG_LISTENER_SECURITY_PROTOCOL_MAP: CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT
      KAFKA_CFG_CONTROLLER_QUORUM_VOTERS: 0@kafka:9093
      KAFKA_CFG_CONTROLLER_LISTENER_NAMES: CONTROLLER
      KAFKA_CFG_AUTO_CREATE_TOPICS_ENABLE: "true"

volumes:
  pgdata:
```
Запуск: `docker compose -f deploy/compose/docker-compose.dev.yaml up -d`

Проверка: `psql postgres://drone:drone@localhost:5432/drone -c 'SELECT 1'`

### Единый формат ошибок REST API (используй во всех модулях)

Все ошибки Backend API возвращают JSON:

```json
{
  "error": {
    "code": "out_of_stock",
    "message": "Product is not available",
    "details": {}
  }
}
```
Коды HTTP и `error.code`:

| HTTP | code | Когда |
|---|---|---|
| 400 | `invalid_body` | JSON не парсится / валидация |
| 401 | `unauthorized` / `invalid_credentials` / `invalid_token` | auth |
| 403 | `forbidden` | роль не подходит |
| 404 | `not_found` | сущность не найдена |
| 409 | `conflict` | дубликат email, гонка |
| 422 | `out_of_stock` | нет товара |
| 429 | `rate_limited` | Redis rate limit |
| 500 | `internal_error` | неожиданное |

Хелпер (положи в `internal/httpapi/response.go` и используй везде):

```go
type errorBody struct {
    Error struct {
        Code    string `json:"code"`
        Message string `json:"message"`
    } `json:"error"`
}

func writeError(w http.ResponseWriter, status int, code, msg string) {
    w.Header().Set("Content-Type", "application/json")
    w.WriteHeader(status)
    var b errorBody
    b.Error.Code = code
    b.Error.Message = msg
    _ = json.NewEncoder(w).Encode(b)
}

func writeJSON(w http.ResponseWriter, status int, v any) {
    w.Header().Set("Content-Type", "application/json")
    w.WriteHeader(status)
    _ = json.NewEncoder(w).Encode(v)
}
```
### Composition root: как выглядит `main.go` Backend (образец для всех Go-сервисов)

Каждый Go-сервис собирается в `cmd/<name>/main.go` — это **единственное** место, где создаются конкретные реализации (Postgres, Kafka, HTTP). Внутренние пакеты зависят от интерфейсов.

```go
package main

import (
    "context"
    "log/slog"
    "net/http"
    "os"
    "os/signal"
    "syscall"
    "time"

    "drone-delivery/backend/internal/config"
    "drone-delivery/backend/internal/httpapi"
    "drone-delivery/backend/internal/storage/postgres"
)

func main() {
    cfg := config.Load()  // читает env: DATABASE_URL, JWT_SECRET, KAFKA_BROKERS...
    logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))

    ctx := context.Background()
    db, err := postgres.NewPool(ctx, cfg.DatabaseURL)
    if err != nil {  // проверка ошибки
        logger.Error("db connect", "err", err)
        os.Exit(1)
    }
    defer db.Close()  // отложенный вызов при выходе из функции

    userRepo := postgres.NewUserRepo(db)

    mux := httpapi.NewRouter(httpapi.Deps{
        Logger:    logger,
        Users:     userRepo,
        JWTSecret: cfg.JWTSecret,
    })

    srv := &http.Server{
        Addr:         ":8080",
        Handler:      mux,
        ReadTimeout:  10 * time.Second,
        WriteTimeout: 30 * time.Second,
    }

    go func() {
        logger.Info("listening", "addr", srv.Addr)
        if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
            logger.Error("server", "err", err)
            os.Exit(1)
        }
    }()

    quit := make(chan os.Signal, 1)
    signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
    <-quit

    shutdownCtx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
    defer cancel()  // отложенный вызов при выходе из функции
    _ = srv.Shutdown(shutdownCtx)
}
```
Роутер с версионированием (`internal/httpapi/router.go`):

```go
func NewRouter(d Deps) http.Handler {
    mux := http.NewServeMux()

    mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, r *http
        w.WriteHeader(http.StatusOK)
        _, _ = w.Write([]byte("ok")
    })

    auth := &AuthHandler{users: d.Users, tokens: d.Tokens, log: d.Logger}
    mux.HandleFunc("POST /api/v1/auth/
    mux.HandleFunc("POST /api/v1/au


    protected := http.NewServeMux()
    protected.HandleFunc("GET /api/v1/
    mux.Handle("/api/v1/users/", AuthMiddleware(d.TokenVerifier

    return mux // НЕ оборачивай весь mux в AuthMiddleware — иначе /healthz и /auth/* сломаются
}
```
> **Нюанс Go 1.22+:** `ServeMux` поддерживает метод+путь (`"GET /path"`). Используй это — не тяни chi/gin, пока не упрёшься в лимиты.

> **`/readyz` (Приложение A):** реализуй по тому же образцу, что `/healthz`, но проверяй реальную готовность зависимостей — например, `db.Ping(ctx)` и что Kafka producer подключён. `/healthz` отвечает `ok`, если сам процесс жив (liveness); `/readyz` — если он готов принимать трафик (readiness). Разница важна для Kubernetes: при неудачном `/readyz` под просто не получает трафик, а при неудачном `/healthz` Kubernetes его перезапускает.

---

## Модуль 0. Архитектура системы и roadmap

### Теория

Прежде чем писать код, нужно зафиксировать **границы сервисов** (bounded contexts) и **контракты между ними**. Это единственный способ не утонуть, когда у тебя 6+ независимых сервисов на разных языках и с разными хранилищами. Правило: каждый сервис **владеет своими данными** (Backend — Postgres с users/orders; Dispatcher — in-memory реестр дронов; ClickHouse — аналитика). Другие сервисы читают чужие данные только через API или события Kafka — **никогда** напрямую через чужую БД. Фраза «database-per-service» в учебном проекте означает именно это разделение ответственности, а не обязательно отдельный Postgres на каждый микросервис.

Ниже — целевая архитектура курса. Сверь её со своей исходной схемой: если границы совпадают — отлично; если нет — следуй контрактам курса (Kafka-топики, REST, gRPC), чтобы модули стыковались без сюрпризов.

*Схема:* клиент → Ingress → Backend → Postgres/Kafka/Redis → Dispatcher → дроны → ClickHouse/Airflow/ML.
```
                                   ┌─────────────────┐
                                   │   React SPA      │
                                   └────────┬─────────┘
                                            │ HTTPS
                                   ┌────────▼─────────┐
                                   │  Ingress (nginx)  │
                                   └────────┬─────────┘
                                            │
                         ┌──────────────────▼───────────────────┐
                         │        API Gateway / Backend (Go)      │
                         │  auth, users, orders, parkings, drones │
                         │              (REST + JWT)              │
                         └───┬───────────────┬──────────────┬────┘
                             │               │              │
                       ┌─────▼────┐   ┌──────▼──────┐  ┌────▼─────┐
                       │ Postgres │   │ Kafka topic │  │  Redis    │
                       │ (users,  │   │ orders.v1   │  │ (rate-lim,│
                       │  orders, │   └──────┬──────┘  │  cache)   │
                       │  drones) │          │          └──────────┘
                       └──────────┘          │
                                     ┌────────▼─────────┐
                                     │ Dispatcher Service │
                                     │  (consumer group)  │
                                     └────────┬───────────┘
                                              │ gRPC (bidi stream)
                                    ┌─────────▼──────────┐
                                    │  Drone Simulator(s) │
                                    │  (per-drone state)  │
                                    └────────────────────┘
                                              │
                                     (телеметрия только по gRPC)
                                              │
                                     ┌────────▼─────────┐
                                     │  Dispatcher       │
                                     │  → Kafka produce  │
                                     └────────┬───────────┘
                                              │
                                     ┌────────▼─────────┐
                                     │  Kafka topics      │
                                     │  drone.telemetry.v1│
                                     │  drone.events.v1   │
                                     └────────┬───────────┘
                                              │
                          ┌───────────────────┼────────────────────┐
                          │                   │                    │
                 ┌────────▼───────┐   ┌───────▼───────┐   ┌────────▼────────┐
                 │ ClickHouse       │   │ Airflow +      │   │ (опц.) live      │
                 │ (сырые события,  │   │ PySpark ночной │   │ дашборд по WS/SSE │
                 │  быстрые OLAP-   │   │ ETL → агрегаты │   │                  │
                 │  запросы)        │   │ в ClickHouse   │   └──────────────────┘
                 └──────────────────┘   └───────┬────────┘
                                                 │
                                         ┌───────▼────────┐
                                         │  ML training     │
                                         │  (Airflow task)   │
                                         │  → модель в S3/PV │
                                         └───────┬────────┘
                                                 │
                                         ┌───────▼────────┐
                                         │  ML Inference    │
                                         │  service (Go/py, │
                                         │  REST), спрос,   │
                                         │  ETA              │
                                         └──────────────────┘
```

Ключевые архитектурные решения, которые мы примем и будем обосновывать по ходу курса:

1. **Backend API не общается с дронами напрямую.** Он публикует событие `OrderCreated` в Kafka и возвращает клиенту `202 Accepted` с `order_id`. Дальше статус заказа клиент узнаёт через `GET /api/v1/orders/{id}` (poll) или WebSocket (расширение).
2. **Dispatcher — единственный сервис, который говорит с дронами по gRPC.** Он читает Kafka, содержит in-memory (или Redis-backed) реестр дронов и паркингов, решает, какой дрон летит, и держит gRPC bidirectional stream с каждым активным дроном.
3. **Drone Simulator — это один процесс = один дрон** (или пул горутин на процесс, но логически drone — это actor). Это даёт тебе естественный шаблон Actor Model, важный урок сам по себе.
4. **Kafka — общая шина, а не только "для статистики".** Ты правильно почувствовал, что дублировать очередь и Kafka — плохая идея. Решение: у нас **одна Kafka**, топики разделены по смыслу (`orders.v1`, `drone.telemetry.v1`, `drone.commands.v1` — опционально). Dispatcher — это consumer группы `orders.v1`. "Очередь заказов" — это и есть Kafka-топик с ключом `order_id` (для сохранения порядка по конкретному заказу).
5. **ClickHouse хранит сырые телеметрические события** (позиция, батарея, статус) — вставка пачками (батчами) напрямую из Kafka через `Kafka Engine` или через отдельный consumer. **Postgres хранит текущее состояние** (мало данных, много обновлений). Это классический паттерн **OLTP (Postgres) + OLAP (ClickHouse)**.
6. **Airflow не тренирует модель "как-то"** — у него чёткий DAG: `extract_raw_events → spark_aggregate → load_to_clickhouse → train_model → publish_model`.

### Владение данными (кто пишет, кто читает)

| Данные | Владелец (write) | Читатели | Как |
|---|---|---|---|
| users, orders, products, parkings (OLTP) | Backend API | Frontend, Dispatcher (read-only init) | REST |
| outbox_events | Backend API | outbox relay | Postgres |
| Реестр дронов (runtime) | Dispatcher | Dispatcher | in-memory / Redis (stretch) |
| Kafka `orders.v1` | Backend (relay) | Dispatcher, ClickHouse Engine | события |
| Kafka `order-status.v1` | Dispatcher | Backend consumer | события |
| Kafka `drone.telemetry.v1` | **Dispatcher** | ClickHouse Engine | события |
| Kafka `drone.events.v1` | Dispatcher | ClickHouse, Dispatcher | события |
| `drone_telemetry`, `order_events` (OLAP) | ClickHouse MV | Airflow, Grafana, ML | SQL |

### Happy path (8 шагов — держи как чеклист)

*Happy path:* POST заказа → outbox/Kafka → назначение дрона → телеметрия → delivered в UI.
```
Клиент → POST /api/v1/orders → Backend (tx: order + outbox)
    → outbox relay → Kafka orders.v1
    → Dispatcher FindDrone → gRPC Mission
    → Kafka order-status.v1 (assigned) → Backend обновляет Postgres
    → Drone FSM летит, Telemetry по gRPC → Dispatcher → Kafka telemetry
    → MissionEvent delivered → order-status → Postgres delivered
    → Frontend поллинг видит «Доставлено»
```

### Eventual consistency (превью)

Статус заказа в Postgres и факт полёта дрона **сходятся не мгновенно**: Backend коммитит `created`, Dispatcher назначает дрон асинхронно, статусы приходят обратно через `order-status.v1`. Это нормальный **eventual consistency** — владелец данных (`orders` в Backend) обновляется только из своих consumer'ов, а не прямым вызовом чужого сервиса. Подробно — в [модуле 3](#модуль-3-backend-api-go-паркинги-дроны-товары-заказы) и [модуле 4](#модуль-4-kafka-событийная-шина-заказов).

### Kafka (превью)

Kafka — общая шина между Backend, Dispatcher и ClickHouse: outbox relay публикует `orders.v1`, Dispatcher отвечает в `order-status.v1` и телеметрию. Топики, партиции, consumer groups и outbox-паттерн — в [модуле 4](#модуль-4-kafka-событийная-шина-заказов).

### Roadmap: что работает после каждого модуля

| После модуля | Что ты можешь продемонстрировать |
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
| 13 | Grafana: consumer lag, RPS, число дронов |

Дополнительные идеи курса (rate-limit, idempotency, timeline, ML, погода, Kafka от Dispatcher) разобраны в модулях [2](#модуль-2-backend-api-go-аутентификация-и-пользователи)–[3](#модуль-3-backend-api-go-паркинги-дроны-товары-заказы), [5](#модуль-5-dispatcher-service-назначение-дронов-заказам)–[6](#модуль-6-grpc-протокол-dispatcher--drone), [9](#модуль-9-clickhouse-аналитическое-хранилище-событий)–[11](#модуль-11-ml-прогноз-спроса-на-основе-погоды-и-истории-заказов). Миграция с scaffold `FleetOfDrones` — в [приложении](#приложение-миграция-с-fleetofdrones).


### Пример (как читать этот курс)

Каждый следующий модуль будет содержать код одного сервиса. Мы будем идти **вертикальным срезом**: сначала простейший end-to-end путь (пользователь → заказ → dispatcher видит его в логах), а потом наращивать глубину (gRPC, симуляция полёта, Kafka аналитика, ML). Так ты всегда сможешь запустить систему и увидеть результат, а не сидеть 3 недели без единого рабочего прогона.

### Задание

1. Создай Git-репозиторий `drone-delivery` с такой структурой (пока просто папки с `.gitkeep`):

*Структура:* монорепо — отдельный каталог под каждый сервис, deploy и proto.
```
drone-delivery/
├── backend/
├── dispatcher/
├── dronesim/
├── frontend/
├── ml/
├── deploy/
│   ├── k8s/
│   └── kind/
├── proto/
└── docs/
    └── architecture.md
```

2. Напиши в `docs/architecture.md` **своими словами** (не копируя это описание), что делает каждый сервис и какие данные он единолично контролирует. Это упражнение критично: если ты не можешь объяснить границу ответственности сервиса в двух предложениях — граница проведена неправильно.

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

---

## Модуль 1. Инфраструктура: Kind, Docker, структура репозитория

### Режим A vs B (прочитай до Kind)

**Режим A (модули 2–7):** `docker compose` поднимает Postgres, Redis, Kafka на localhost. Go-сервисы запускаешь `go run ./cmd/...` из IDE. Kind **не нужен** — быстрый цикл «написал → перезапустил».

**Режим B (модуль 8+):** всё в Kind, образы в локальном registry `localhost:5001`, Ingress `drone.local`. Это «как в проде», но медленнее на итерацию.

В модуле 1 подними **и compose, и Kind** (инфраструктурный фундамент), но **деплой сервисов в K8s** откладывай до модуля 8. Модули 2–7 проверяй через `localhost:8080` и `localhost:9092`.

### Теория

**После этого модуля ты сможешь:** поднять локальную инфраструктуру: `docker compose` (Postgres/Redis/Kafka) и Kind-кластер с registry.

**Kind (Kubernetes IN Docker)** запускает узлы Kubernetes как Docker-контейнеры на твоей машине. Это не "маленький Kubernetes" — это настоящий control plane (etcd, kube-apiserver, scheduler) внутри контейнеров. Для нашего курса это важно: ты научишься реальным Kubernetes-паттернам (Deployment, Service, Ingress, ConfigMap, Secret, StatefulSet для Kafka/Postgres), которые 1-в-1 переносятся на управляемый кластер (EKS/GKE) в проде.

Три вещи, которые обычно ломают новичкам локальный Kind-кластер:
- **Образы нужно грузить руками** (`kind load docker-image`), т.к. Kind не видит твой локальный Docker registry по умолчанию — если ты не поднял свой локальный registry.
- **Ingress требует контроллер** (мы поставим `ingress-nginx`) — сам по себе объект `Ingress` ничего не делает.
- **StatefulSet для Kafka/Postgres/ClickHouse нужен PersistentVolume** — в Kind по умолчанию есть `local-path-provisioner`, этого достаточно для обучения.

### Пример

`deploy/kind/kind-config.yaml` — конфиг кластера с проброшенными портами для Ingress:

```yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
name: drone-delivery
containerdConfigPatches: # зеркало registry: без него придётся kind load docker-image на каждый билд
  - |-
    [plugins."io.containerd.grpc.v1.cri".registry.mirrors."localhost:5001"]
      endpoint = ["http://kind-registry:5000"]
nodes:
  - role: control-plane
    kubeadmConfigPatches:
      - |
        kind: InitConfiguration
        nodeRegistration:
          kubeletExtraArgs:
            node-labels: "ingress-ready=true"
    extraPortMappings:
      - containerPort: 80
        hostPort: 8080 # снаружи :8080 → внутри кластера nginx Ingress слушает :80
        protocol: TCP
      - containerPort: 443
        hostPort: 8443
        protocol: TCP
  - role: worker
  - role: worker
```

> **Registry + Kind:** после `docker run ... kind-registry` подключи его к сети `kind` (`docker network connect kind kind-registry`). Патч `containerdConfigPatches` выше говорит узлам Kind тянуть образы с `localhost:5001` через зеркало `kind-registry:5000` — без этого придётся каждый раз `kind load docker-image`.

Создание кластера и установка Ingress-контроллера:

```bash
kind create cluster --config deploy/kind/kind-config.yaml # Kind = Kubernetes в Docker; конфиг задаёт порты и зеркало registry
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml
kubectl wait --namespace ingress-nginx \
  --for=condition=ready pod \
  --selector=app.kubernetes.io/component=controller \
  --timeout=120s
```

Локальный registry, чтобы не гонять `kind load` руками на каждый билд (рекомендую сразу):

```bash
docker run -d --restart=always -p 5001:5000 --name kind-registry registry:2 # локальный registry на :5001 — Kind тянет образы через containerd mirror
docker network connect kind kind-registry
```

Тогда образы собираются как `localhost:5001/backend:dev`, пушатся `docker push`, и в манифестах указывается `localhost:5001/backend:dev` — Kind видит их через сеть `kind`.

Пример `Dockerfile` для Go-сервиса (multi-stage, маленький образ — пригодится для всех трёх Go-сервисов):

```dockerfile
FROM golang:1.23-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./ # копируем файлы зависимостей — кэш слоёв
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 GOOS=linux go build -o /out/app ./cmd/server
FROM gcr.io/distroless/static-debian12
COPY --from=build /out/app /app
ENTRYPOINT ["/app"]
```

### Задание

1. Установи `kind`, `kubectl`, `docker`, `helm`.
2. Создай `deploy/compose/docker-compose.dev.yaml` (из раздела «Перед началом») и подними стек: `make compose-up` или `docker compose -f deploy/compose/docker-compose.dev.yaml up -d`.
3. Создай кластер Kind по конфигу выше, подними `ingress-nginx`, подними локальный registry на `localhost:5001`.
4. Проверь: `kubectl get nodes` — 1 control-plane + 2 worker; `psql ... -c 'SELECT 1'` — Postgres отвечает.
5. **Hello-world Go** (проверка toolchain до реальных сервисов):

```bash
mkdir -p /tmp/drone-hello && cd /tmp/drone-hello
go mod init example.com/hello
printf 'package main\nimport "fmt"\nfunc main() { fmt.Println("drone-delivery infra ok") }\n' > main.go
go run .
```

6. Собери любой Docker-образ, запушь в `localhost:5001`, задеплой тестовый Pod (`kubectl run`) и проверь логи — health-check инфраструктуры перед модулями 2+.

### Makefile (создай в корне репозитория)

```makefile
REGISTRY ?= localhost:5001 # локальный registry Kind — образы пушим сюда, не в Docker Hub
TAG ?= dev
NS ?= drone-delivery
.PHONY: cluster-up cluster-down build-backend compose-up compose-down infra-check
cluster-up:
	kind create cluster --config deploy/kind/kind-config.yaml
	kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml
	kubectl wait --namespace ingress-nginx --for=condition=ready pod --selector=app.kubernetes.io/component=controller --timeout=120s
	kubectl create namespace $(NS) --dry-run=client -o yaml | kubectl apply -f -
cluster-down:
	kind delete cluster --name drone-delivery
compose-up:
	docker compose -f deploy/compose/docker-compose.dev.yaml up -d
compose-down:
	docker compose -f deploy/compose/docker-compose.dev.yaml down
infra-check:
	@echo "=== compose ===" && docker compose -f deploy/compose/docker-compose.dev.yaml ps
	@echo "=== kind ===" && kind get clusters
	@echo "=== nodes ===" && kubectl get nodes 2>/dev/null || true
	@echo "=== registry ===" && curl -s http://localhost:5001/v2/_catalog | head -c 200 || echo "registry not up"
build-backend:
	docker build -t $(REGISTRY)/backend:$(TAG) -f backend/Dockerfile backend
	docker push $(REGISTRY)/backend:$(TAG)
# deploy-dev: раскомментируй в модуле 8, когда появятся k8s-манифесты
# deploy-dev:
# 	kubectl apply -k deploy/k8s/base
# 	kubectl rollout status deployment/backend -n $(NS) --timeout=120s
```

### Чекпоинт модуля 1

```bash
make infra-check
kind get clusters          # drone-delivery
kubectl get nodes          # 3 nodes Ready
docker compose -f deploy/compose/docker-compose.dev.yaml ps  # postgres, kafka, redis Up
psql postgres://drone:drone@localhost:5432/drone -c 'SELECT 1'
```

### Частые ошибки

| Симптом | Причина | Решение |
|---|---|---|
| `ImagePullBackOff` в Kind | образ не в registry / нет `containerdConfigPatches` | `docker push localhost:5001/...`, проверь kind-config |
| Ingress не открывается на :8080 | не дождался ingress-nginx Ready | `kubectl wait ... ingress-nginx` |
| Postgres connection refused | compose не поднят | `make compose-up` |
| `kind-registry` не виден из кластера | не подключён к сети `kind` | `docker network connect kind kind-registry` |

---

## Модуль 2. Backend API (Go): аутентификация и пользователи

### Теория

**После этого модуля ты сможешь:** зарегистрироваться, залогиниться и получить JWT.

- **Redis** — rate-limit на `POST /api/v1/orders` (защита от спама) и кэш каталога товаров TTL 30s.

Backend API — это классический слоистый Go-сервис. Рекомендуемая структура (упрощённый "clean architecture", без излишней абстракции — для учебного проекта 3-4 слоя достаточно):

*Структура:* слои backend — cmd (composition root), internal по доменам, migrations.
```
backend/
├── cmd/server/main.go
├── internal/
│   ├── config/
│   ├── httpapi/
│   ├── auth/
│   ├── user/
│   ├── order/
│   ├── storage/postgres/
│   └── kafka/
├── migrations/
├── go.mod
└── Dockerfile
```

Ключевая идея: `internal/user` объявляет **интерфейс** `Repository`, а `internal/storage/postgres` его **реализует**. HTTP-хендлер зависит только от интерфейса. Это даёт тебе тестируемость (мокаешь Repository) и возможность заменить Postgres на что-то другое без переписывания бизнес-логики — на практике ты вряд ли будешь менять БД, но дисциплина важна для роста как инженера.

Аутентификация: используем JWT (access token, короткий TTL ~15 мин) + refresh token (хранится в Postgres, TTL недели, ротируется). Пароли — `bcrypt` с cost 10-12. Никогда не храни пароль в чистом виде и никогда не клади в JWT ничего чувствительного (JWT payload не зашифрован, только подписан).

#### Почему stdlib net/http, а не Gin/chi

Курс намеренно использует **только стандартную библиотеку** `net/http` + `http.NewServeMux()` (Go 1.22+), без Gin/chi/Echo.

- **Причина 1 — учим основы.** Фреймворк скрывает, как `http.Handler`, `http.ResponseWriter`, `*http.Request`, middleware-обёртки и контекст работают под капотом. Stdlib заставляет тебя это понять — а это переносится на ЛЮБОЙ фреймворк и на сам Go.
- **Причина 2 — Go 1.22+ ServeMux уже достаточен.** Поддержка метод+путь (`"POST /api/v1/auth/login"`), path params (`/orders/{id}`), группировка через sub-mux. Для учебного проекта CRUD+auth этого хватает с запасом.
- **Причина 3 — меньше зависимостей = меньше сюрпризов.** Gin добавляет `Context`, свой binding, свой error-handling. На курсе ты и так учишь pgx, Kafka, gRPC, K8s — ещё один слой абстракции тут только мешает.
- **Когда ПЕРЕХОДИТЬ на Gin/chi:** (а) много boilerplate в middleware-цепочках; (б) нужен удобный binding/validation из коробки; (в) команда уже знает фреймворк и stdlib становится «тормозом». Для прод-проекта среднего размера chi (близок к stdlib) или Gin — нормальный выбор. Это не «правильно/неправильно», а trade-off.

| | stdlib net/http | Gin | chi |
|---|---|---|---|
| Зависимости | 0 | 1 | 1 |
| Middleware | ручные обёртки | встроенные | встроенные |
| Binding/Validation | вручную | `ShouldBindJSON` | вручную + lib |
| Path params | Go 1.22+ `/{id}` | `:id` | `{id}` |
| Учит основам Go | да | частично | да |

#### Как учить код с курса

- Не заучивай каждую строку — пойми паттерн, напиши по памяти, сравни с образцом.
- Для boilerplate (`main.go`, роутер) — скопируй один раз, дальше меняй под свои эндпоинты.
- Для бизнес-логики (`CreateOrder`, JWT) — читай построчно, объясняй вслух, перепиши без подглядывания.

> Если хочешь попробовать Gin — мини-задание в [Модуле 14](#мини-задание-gin-перепиши-роутер-на-gin).

### Пример

SQL-миграция пользователей (`migrations/0001_users.sql`, синтаксис goose):

```sql
-- +goose Up
CREATE TABLE users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(), -- UUID генерирует Postgres — не нужно uuid.New() в INSERT
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL, -- в Postgres только bcrypt-хэш — plain password никогда не сохраняем
    full_name     TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'customer', -- customer | dispatcher_admin | admin
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE refresh_tokens (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE, -- при удалении user каскадно чистим связанные refresh_tokens
    token_hash TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked    BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- +goose Down
DROP TABLE refresh_tokens;
DROP TABLE users;
```

Эндпоинты аутентификации:

| Метод | Путь | Тело запроса | Ответ | Код |
|---|---|---|---|---|
| POST | `/api/v1/auth/register` | `{"email","password","full_name"}` | `{"id","email","full_name"}` | 201 |
| POST | `/api/v1/auth/login` | `{"email","password"}` | `{"access_token","refresh_token","expires_in"}` | 200 |
| POST | `/api/v1/auth/refresh` | `{"refresh_token"}` | `{"access_token","expires_in"}` | 200 |
| POST | `/api/v1/auth/logout` | `{"refresh_token"}` | `{}` | 204 |
| GET | `/api/v1/users/me` | — (Authorization: Bearer) | `{"id","email","full_name","role"}` | 200 |

Интерфейс репозитория (`internal/user/repository.go`):

```go
type User struct {
    ID           uuid.UUID
    Email        string
    PasswordHash string
    FullName     string
    Role         string
}
type Repository interface {
    GetByEmail(ctx context.Context, email string) (*User, error) // ctx — дедлайн/отмена запроса; прокидывай из r.Context()
    Create(ctx context.Context, email, passwordHash, fullName string) (*User, error)
}
var ErrNotFound = errors.New("user: not found") // возвращай именно эту ошибку, когда строки нет — на неё сверяется мок и хендлер логина
```

Реализация `Repository` через `pgx/v5` (`internal/storage/postgres/pool.go` и `user_repo.go`) — именно так создаётся пул соединений и выполняются запросы, без этого `main.go` из раздела «Перед началом» не собрать:

```go
package postgres
import (
    "context"
    "github.com/jackc/pgx/v5/pgxpool"
)
// NewPool — единственное место, где создаётся реальное соединение с Postgres.
func NewPool(ctx context.Context, databaseURL string) (*pgxpool.Pool, error) {
    return pgxpool.New(ctx, databaseURL) // pgxpool сам управляет пулом соединений, здоровьем, ретраями коннекта
}
```

```go
package postgres
import (
    "context"
    "errors"
    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
    "drone-delivery/backend/internal/user"
)
type UserRepo struct {
    db *pgxpool.Pool
}
func NewUserRepo(db *pgxpool.Pool) *UserRepo {
    return &UserRepo{db: db}
}
func (r *UserRepo) GetByEmail(ctx context.Context, email string) (*user.User, error) { // ctx — дедлайн/отмена запроса; прокидывай из r.Context()
    var u user.User
    err := r.db.QueryRow(ctx,
        `SELECT id, email, password_hash, full_name, role FROM users WHERE email = $1`,
        email,
    ).Scan(&u.ID, &u.Email, &u.PasswordHash, &u.FullName, &u.Role)
    if err != nil {
        if errors.Is(err, pgx.ErrNoRows) { // pgx.ErrNoRows — аналог sql.ErrNoRows для pgx/v5
            return nil, user.ErrNotFound
        }
        return nil, err
    }
    return &u, nil
}
func (r *UserRepo) Create(ctx context.Context, email, passwordHash, fullName string) (*user.User, error) {
    u := &user.User{Email: email, PasswordHash: passwordHash, FullName: fullName, Role: "customer"}
    err := r.db.QueryRow(ctx,
        `INSERT INTO users (email, password_hash, full_name) VALUES ($1, $2, $3)
         RETURNING id, role`,
        email, passwordHash, fullName,
    ).Scan(&u.ID, &u.Role)
    if err != nil {
        return nil, err // уникальный индекс users.email нарушен -> хендлер Register сам маппит в 409 conflict
    }
    return u, nil
}
```

> `db.QueryRow(ctx, sql, args...).Scan(&dst...)` — основной паттерн pgx: одна строка результата сканируется по позиции полей в `SELECT`/`RETURNING`, порядок в `Scan` должен точно совпадать с порядком колонок в запросе. Для нескольких строк используй `db.Query` + `rows.Next()` + `rows.Scan(...)` + `defer rows.Close()` (см. пример в «Go для Pythonista»).

Пример хендлера регистрации (`internal/httpapi/auth_handler.go`):

```go
func (h *AuthHandler) Register(w http.ResponseWriter, r *http.Request) {
    var req struct {
        Email    string `json:"email"`
        Password string `json:"password"`
        FullName string `json:"full_name"`
    }
    if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
        writeError(w, http.StatusBadRequest, "invalid_body", "invalid JSON")
        return
    }
    hash, err := bcrypt.GenerateFromPassword([]byte(req.Password), bcrypt.DefaultCost)
    if err != nil {
        writeError(w, http.StatusInternalServerError, "internal_error", "hash failed")
        return
    }
    user, err := h.users.Create(r.Context(), req.Email, string(hash), req.FullName)
    if err != nil {
        writeError(w, http.StatusConflict, "conflict", "email already exists")
        return
    }
    writeJSON(w, http.StatusCreated, map[string]any{
        "id": user.ID, "email": user.Email, "full_name": user.FullName,
    })
}
```

Пример хендлера логина (упрощённо):

```go
type loginRequest struct {
    Email    string `json:"email"`
    Password string `json:"password"`
}
type loginResponse struct {
    AccessToken  string `json:"access_token"`
    RefreshToken string `json:"refresh_token"`
    ExpiresIn    int    `json:"expires_in"`
}
func (h *AuthHandler) Login(w http.ResponseWriter, r *http.Request) {
    var req loginRequest
    if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
        writeError(w, http.StatusBadRequest, "invalid_body")
        return
    }
    user, err := h.users.GetByEmail(r.Context(), req.Email)
    if err != nil {
        writeError(w, http.StatusUnauthorized, "invalid_credentials")
        return
    }
    if err := bcrypt.CompareHashAndPassword([]byte(user.PasswordHash), []byte(req.Password)); err != nil { // сравниваем bcrypt-хэш из БД с введённым паролем, не plain text
        writeError(w, http.StatusUnauthorized, "invalid_credentials")
        return
    }
    access, err := h.tokens.NewAccessToken(user.ID, user.Role)
    if err != nil {
        writeError(w, http.StatusInternalServerError, "token_error")
        return
    }
    refresh, err := h.tokens.NewRefreshToken(r.Context(), user.ID)
    if err != nil {
        writeError(w, http.StatusInternalServerError, "token_error")
        return
    }
    writeJSON(w, http.StatusOK, loginResponse{
        AccessToken:  access,
        RefreshToken: refresh,
        ExpiresIn:    900,
    })
}
```

Middleware проверки JWT (упрощённо):

```go
func AuthMiddleware(verifier *auth.TokenVerifier) func(http.Handler) http.Handler {
    return func(next http.Handler) http.Handler {
        return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
            header := r.Header.Get("Authorization")
            token, ok := strings.CutPrefix(header, "Bearer ") // Authorization: отрезаем префикс Bearer перед разбором JWT
            if !ok {
                writeError(w, http.StatusUnauthorized, "missing_token")
                return
            }
            claims, err := verifier.Verify(token)
            if err != nil {
                writeError(w, http.StatusUnauthorized, "invalid_token", "token invalid or expired")
                return
            }
            ctx := context.WithValue(r.Context(), ctxUserIDKey, claims.UserID)
            ctx = context.WithValue(ctx, ctxUserRoleKey, claims.Role)
            next.ServeHTTP(w, r.WithContext(ctx))
        })
    }
}
```

`auth.TokenVerifier` — обёртка над `jwt.ParseWithClaims`: проверяет подпись HS256, `exp`, возвращает `AccessClaims`.

Ключи `ctxUserIDKey`/`ctxUserRoleKey` для `context.WithValue` — объяви их как **собственный неэкспортируемый тип**, а не как обычные строки:

```go
type ctxKey int
const (
    ctxUserIDKey ctxKey = iota
    ctxUserRoleKey
)
```

Почему не просто `"user_id"` (строка)? Если два разных пакета случайно используют одинаковую строку-ключ для `context.WithValue`, они молча затрут значения друг друга — `context.Context` внутри устроен как связный список пар "ключ-значение", и сравнение ключей идёт через `==`, а строки с одинаковым содержимым всегда равны. Уникальный тип `ctxKey`, объявленный внутри одного пакета, гарантирует, что твой ключ не совпадёт ни с чьим чужим — это тот редкий случай, где `iota` в курсе всё-таки уместен: сами числовые значения нам не важны, важна только уникальность типа. Достаём значение так: `userID, ok := ctx.Value(ctxUserIDKey).(string)` — `.(string)` это **type assertion** (аналог `isinstance`-проверки в Python, но с приведением типа; `ok` вернёт `false`, если значения нет или тип не совпал, вместо паники).

### Refresh flow (outline, ~15 строк логики)

1. Клиент шлёт `POST /api/v1/auth/refresh` с `{"refresh_token":"..."}`.
2. Хэшируешь токен, ищешь строку в `refresh_tokens` где `token_hash` совпадает, `revoked=false`, `expires_at > now()`.
3. Если не найдено → `401 invalid_token`.
4. В **одной транзакции**: `UPDATE refresh_tokens SET revoked=true WHERE id=$1`; вставляешь новый refresh с новым hash; генерируешь новый access JWT.
5. Ответ `200 {"access_token":"...","expires_in":900}` — refresh в теле **не** ротируешь в ответе, если используешь cookie-only refresh (опционально).
6. `POST /api/v1/auth/logout` — `revoked=true` для переданного refresh.

### Мок-репозиторий для unit-тестов

```go
type fakeUserRepo struct {
    users map[string]*user.User
}
func (f *fakeUserRepo) GetByEmail(ctx context.Context, email string) (*user.User, error) { // ctx — дедлайн/отмена запроса; прокидывай из r.Context()
    u, ok := f.users[email]
    if !ok {
        return nil, user.ErrNotFound
    }
    return u, nil
}
```

В тесте `Login`: положи пользователя с `bcrypt`-хэшем, вызови хендлер через `httptest`, проверь `200` и непустой `access_token`.

### Задание

1. Подними Postgres (`make compose-up` или `docker run ... postgres:16`), примени миграции.
2. Реализуй `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/users/me` с реальным bcrypt и JWT (`github.com/golang-jwt/jwt/v5`, `golang.org/x/crypto/bcrypt`, `github.com/jackc/pgx/v5`).
3. Напиши `POST /api/v1/auth/refresh` с ротацией refresh-токена (старый — `revoked=true`, выдаётся новый).
4. Напиши 3–4 unit-теста на хендлеры с мок-репозиторием (`user.Repository`).
5. *(Stretch, модуль 8)* Задеплой сервис + Postgres в Kind. Для модулей 2–7 достаточно `go run ./cmd/server` + compose.

### Чекпоинт (команды — скопируй и выполни)

```bash
# 1. Регистрация
curl -s -X POST http://localhost:8080/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"test@example.com","password":"secret123","full_name":"Test User"}' | jq
# 2. Логин — сохрани access_token
TOKEN=$(curl -s -X POST http://localhost:8080/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"test@example.com","password":"secret123"}' | jq -r .access_token)
# 3. Профиль
curl -s http://localhost:8080/api/v1/users/me \
  -H "Authorization: Bearer $TOKEN" | jq
# 4. Unit-тесты
go test ./internal/httpapi/... -count=1
```

Ожидаемый результат: регистрация → 201, логин → `access_token` не пустой, `/users/me` → твой email, тесты зелёные.

### sqlc: как не писать SQL вручную в каждом хендлере

1. Положи запросы в `backend/sql/queries/users.sql`:

```sql
-- name: GetUserByEmail :one
SELECT id, email, password_hash, full_name, role, created_at
FROM users WHERE email = $1;
-- name: CreateUser :one
INSERT INTO users (email, password_hash, full_name)
VALUES ($1, $2, $3)
RETURNING id, email, full_name, role, created_at;
```

2. `backend/sqlc.yaml`:

```yaml
version: "2"
sql:
  - engine: postgresql
    queries: sql/queries
    schema: migrations
    gen:
      go:
        package: db
        out: internal/db
        sql_package: pgx/v5
```

3. `sqlc generate` → используй `db.Queries` в repository.

### JWT: что именно кладём в claims

```go
type AccessClaims struct {
    UserID string `json:"uid"`
    Role   string `json:"role"`
    jwt.RegisteredClaims
}
func NewAccessToken(secret []byte, userID, role string, ttl time.Duration) (string, error) {
    claims := AccessClaims{
        UserID: userID,
        Role:   role,
        RegisteredClaims: jwt.RegisteredClaims{
            Subject:   userID,
            ExpiresAt: jwt.NewNumericDate(time.Now().Add(ttl)),
            IssuedAt:  jwt.NewNumericDate(time.Now()),
        },
    }
    return jwt.NewWithClaims(jwt.SigningMethodHS256, claims).SignedString(secret) // access token — короткий TTL (~15 мин); refresh хранится отдельно в Postgres
}
```

**Не клади в JWT:** email, password hash, PII сверх необходимого. JWT читается любым, кто перехватил токен.

### Частые ошибки

| Симптом | Причина | Решение |
|---|---|---|
| `invalid_credentials` при верном пароле | сравниваешь plain text вместо bcrypt | `bcrypt.CompareHashAndPassword` |
| 401 на `/users/me` | забыли `Bearer ` в заголовке | `Authorization: Bearer <token>` |
| миграции не применяются | goose ищет не ту папку | `goose -dir migrations postgres "$DATABASE_URL" up` |
| connection refused к Postgres | compose не поднят / неверный host | в compose host = `localhost`, в k8s = `postgres.drone-delivery.svc` |

---

## Модуль 3. Backend API (Go): паркинги, дроны, товары, заказы

### Теория

**После этого модуля ты сможешь:** создать заказ в Postgres — сток уменьшится.

- **Idempotency-Key** на создание заказа — защита от double-submit на фронте.
- **Timeline заказа** — массив переходов статусов для UI (храни в `order_status_history` или собирай из Kafka).

Это ядро домена. Введём сущности:

- **Parking** — физическая точка (координаты x/y на условной карте города), имеет ёмкость (сколько дронов/товаров помещается).
- **Product** — товар, лежит на конкретном Parking (по сути "склад = паркинг").
- **Order** — статусы синхронизированы с Kafka `order-status.v1` и UI: `created | queued | assigned | picked_up | in_flight | delivered | failed | cancelled` (см. Appendix B/E).
- **Drone** — принадлежит диспетчерской (Dispatcher Zone), имеет `battery_pct`, `status` (`idle | charging | assigned | flying_to_pickup | flying_to_dropoff | returning | broken`), текущий `parking_id`.

Важное архитектурное решение: **Backend API не двигает дроны и не назначает их заказам.** Он только:
1. Валидирует заказ (товар есть в наличии на паркинге, у пользователя есть баланс/адрес и т.д.);
2. Сохраняет `Order` в статусе `created` в Postgres;
3. Публикует событие `OrderCreated` в Kafka (модуль 4);
4. Дальше статус заказа обновляется асинхронно — либо Dispatcher пишет напрямую в Postgres через тот же repository (если это один бинарник — нет, у нас разные сервисы), либо (правильно, т.к. у нас микросервисы) Dispatcher публикует `OrderStatusChanged` обратно в Kafka, а отдельный маленький consumer внутри Backend API слушает этот топик и обновляет статус в своей БД.

Это важный урок паттерна **CQRS-lite / event-driven state sync**: сервис-владелец данных (`Order` в Postgres принадлежит Backend API) обновляется не прямым вызовом от другого сервиса, а через событие, которое сам Backend API потребляет. Это сохраняет инкапсуляцию: только Backend API пишет в свою таблицу `orders`.

### Пример

Миграция (`migrations/0002_domain.sql`):

```sql
-- +goose Up
CREATE TABLE parkings (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name       TEXT NOT NULL,
    pos_x      DOUBLE PRECISION NOT NULL,
    pos_y      DOUBLE PRECISION NOT NULL,
    capacity   INT NOT NULL
);

CREATE TABLE drones (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    serial       TEXT NOT NULL UNIQUE,
    status       TEXT NOT NULL DEFAULT 'idle',
    battery_pct  SMALLINT NOT NULL DEFAULT 100,
    parking_id   UUID REFERENCES parkings(id),
    max_payload_g INT NOT NULL DEFAULT 2000,
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE products (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        TEXT NOT NULL,
    weight_g    INT NOT NULL,
    parking_id  UUID NOT NULL REFERENCES parkings(id),
    stock_qty   INT NOT NULL DEFAULT 0
);

CREATE TABLE orders (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id            UUID NOT NULL REFERENCES users(id),
    product_id         UUID NOT NULL REFERENCES products(id),
    pickup_parking_id  UUID NOT NULL REFERENCES parkings(id),
    dropoff_x          DOUBLE PRECISION NOT NULL,
    dropoff_y          DOUBLE PRECISION NOT NULL,
    status             TEXT NOT NULL DEFAULT 'created',
    assigned_drone_id  UUID REFERENCES drones(id),
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_orders_status ON orders(status);
-- +goose Down
DROP TABLE orders; DROP TABLE products; DROP TABLE drones; DROP TABLE parkings;
```

Эндпоинты:

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/v1/parkings` | список паркингов (для карты на фронте) |
| GET | `/api/v1/parkings/{id}/products` | товары на конкретном паркинге |
| POST | `/api/v1/orders` | создать заказ |
| GET | `/api/v1/orders/{id}` | статус заказа |
| GET | `/api/v1/orders` | заказы текущего пользователя (пагинация `?cursor=&limit=`) |
| GET | `/api/v1/admin/drones` | (роль admin/dispatcher_admin) список дронов и их статус |

`POST /api/v1/orders` — самый важный эндпоинт этого модуля:

Запрос:
```json
{
  "product_id": "b3f1...",
  "dropoff_x": 12.4,
  "dropoff_y": 55.1
}
```

Ответ `202 Accepted`:
```json
{
  "order_id": "9a7c...",
  "status": "created"
}
```

Обработчик (упрощённо, показываю бизнес-валидацию + транзакцию):

```go
var ErrOutOfStock = errors.New("order: product out of stock") // возвращай именно эту ошибку — хендлер CreateOrder мапит её на 422 out_of_stock

func (s *OrderService) CreateOrder(ctx context.Context, userID uuid.UUID, req CreateOrderRequest) (*Order, error) {
    return s.txm.WithTx(ctx, func(ctx context.Context) (*Order, error) {  // одна Postgres-транзакция: сток + order + outbox
        product, err := s.products.GetForUpdate(ctx, req.ProductID) // SELECT ... FOR UPDATE
        if err != nil {
            return nil, fmt.Errorf("product lookup: %w", err)
        }
        if product.StockQty <= 0 {
            return nil, ErrOutOfStock  // верни именно эту ошибку — хендлер мапит на 422 out_of_stock
        }

        order := &Order{
            ID:               uuid.New(),
            UserID:           userID,
            ProductID:        product.ID,
            PickupParkingID:  product.ParkingID,
            DropoffX:         req.DropoffX,
            DropoffY:         req.DropoffY,
            Status:           StatusCreated,
        }

        if err := s.products.DecrementStock(ctx, product.ID, 1); err != nil {  // декремент стока внутри той же tx, что INSERT order
            return nil, err
        }
        if err := s.orders.Insert(ctx, order); err != nil {
            return nil, err
        }
        return order, nil
    })
}
```

После успешной вставки — **не** публикуй в Kafka напрямую из хендлера (см. outbox ниже). Устаревший пример прямой публикации (только для понимания dual-write):

```go
// НЕ ДЕЛАЙ ТАК В ФИНАЛЬНОЙ ВЕРСИИ — только иллюстрация dual-write:
_ = s.kafkaProducer.PublishOrderCreated(ctx, kafkamsg.OrderCreatedEvent{  // НЕ ДЕЛАЙ ТАК — dual-write: заказ в БД, Kafka может упасть
    OrderID:         order.ID.String(),
    UserID:          order.UserID.String(),
    ProductID:       order.ProductID.String(),
    PickupParkingID: order.PickupParkingID.String(),
    WeightG:         product.WeightG,
    DropoffX:        order.DropoffX,
    DropoffY:        order.DropoffY,
    CreatedAt:       order.CreatedAt,
})
```

(Это создаёт классическую проблему "dual write" — заказ уже сохранён в Postgres, а публикация в Kafka может упасть. Реши это в задании ниже через **outbox pattern**.)

### Задание

1. Реализуй миграции и CRUD-эндпоинты из таблицы выше.
2. Реализуй `POST /api/v1/orders` с транзакцией, декрементом стока и **идемпотентностью** (`idempotency_key` + уникальный индекс `(user_id, idempotency_key)`).
3. **Внедри Outbox Pattern** (модуль 3 = outbox + **mock/stub publisher**; реальный Kafka — модуль 4):
   - В **одной Postgres-транзакции**: `INSERT orders` + `INSERT outbox_events` + декремент стока.
   - Relay-горутина читает `published_at IS NULL` и вызывает интерфейс `EventPublisher` (в M3 — заглушка, логирующая JSON; в M4 — `kafka.Writer`).
   - **Atomicity** = order + outbox в одной tx. Доставка в Kafka — **асинхронная, at-least-once** (relay может отправить дважды при сбое после publish — consumer обязан быть идемпотентным).
4. Заполни БД сид-данными: 3–5 паркингов, 10–15 товаров, 5–10 дронов (`cmd/seed/main.go` или SQL).
5. Интеграционный тест (`testcontainers-go`): сток уменьшился, заказ создан, строка в `outbox_events`.

### Три сбоя dual-write (запомни)

| Сбой | Что происходит | Outbox решает? |
|---|---|---|
| 1. Postgres commit OK, Kafka fail | заказ есть, события нет | ✅ relay дочитает outbox |
| 2. Kafka OK, Postgres rollback | событие есть, заказа нет | ✅ outbox только после commit tx |
| 3. Kafka OK, mark published fail | дубликат при retry | ⚠️ at-least-once → идемпотентный consumer |

### Python-аналогия (если приходишь из Celery)

- `on_commit(lambda: celery.send_task(...))` после Django ORM commit ≈ outbox, но без гарантии если процесс упал между commit и task.
- Таблица `outbox_events` ≈ явная очередь «что ещё не ушло в брокер»; relay ≈ Celery beat/worker, который поллит таблицу.

### Outbox: полная схема и relay (пиши именно так)

Миграция `migrations/0003_outbox.sql`:

```sql
-- +goose Up
CREATE TABLE outbox_events (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    aggregate_id  UUID NOT NULL,
    event_type    TEXT NOT NULL,
    payload       JSONB NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at  TIMESTAMPTZ  -- NULL = ещё не ушло в Kafka; relay поллит эти строки
);
CREATE INDEX idx_outbox_unpublished ON outbox_events (created_at)
    WHERE published_at IS NULL;  -- partial index — быстрый poll неопубликованных событий

-- +goose Down
DROP TABLE outbox_events;
```

В той же транзакции, что и `INSERT INTO orders`:

```go
payloadJSON, _ := json.Marshal(kafkamsg.OrderCreatedEvent{
    OrderID: order.ID.String(), UserID: userID.String(),
    ProductID: product.ID.String(), PickupParkingID: product.ParkingID.String(),
    WeightG: product.WeightG, DropoffX: req.DropoffX, DropoffY: req.DropoffY,
    CreatedAt: order.CreatedAt,
})
_, err = qtx.InsertOutboxEvent(ctx, db.InsertOutboxEventParams{  // outbox в той же tx — при commit оба или ни одного
    AggregateID: order.ID,
    EventType:   "OrderCreated",
    Payload:     payloadJSON,
})
```

### sqlc: доменные запросы (`backend/sql/queries/domain.sql`)

```sql
-- name: GetProductForUpdate :one
SELECT id, name, weight_g, parking_id, stock_qty FROM products
WHERE id = $1 FOR UPDATE;  -- блокировка строки товара — без неё два заказа съедят один сток

-- name: DecrementProductStock :exec
UPDATE products SET stock_qty = stock_qty - 1 WHERE id = $1 AND stock_qty > 0;  -- защита от ухода стока в минус при гонке

-- name: InsertOrder :one
INSERT INTO orders (user_id, product_id, pickup_parking_id, dropoff_x, dropoff_y, status)
VALUES ($1, $2, $3, $4, $5, 'created')
RETURNING id, user_id, product_id, pickup_parking_id, dropoff_x, dropoff_y, status, created_at;

-- name: InsertOutboxEvent :exec
INSERT INTO outbox_events (aggregate_id, event_type, payload)  -- в той же транзакции, что INSERT orders
VALUES ($1, $2, $3);
```

> **Именование:** в Postgres и proto везде `battery_pct` (не `battery_level`).

Relay-горутина (`internal/outbox/relay.go`):

```go
func (r *Relay) Run(ctx context.Context) {
    ticker := time.NewTicker(200 * time.Millisecond)
    defer ticker.Stop()
    for {
        select {
        case <-ctx.Done():
            return
        case <-ticker.C:
            if err := r.publishBatch(ctx, 50); err != nil {
                r.log.Error("outbox publish", "err", err)
            }
        }
    }
}

func (r *Relay) publishBatch(ctx context.Context, limit int) error {
    events, err := r.repo.FetchUnpublished(ctx, limit)  // только строки с published_at IS NULL
    if err != nil {
        return err
    }
    for _, ev := range events {
        if err := r.producer.Publish(ctx, ev); err != nil {  // сначала Kafka — при сбое после ack возможен дубликат (at-least-once)
            return err // не помечаем published — retry на следующем тике
        }
        if err := r.repo.MarkPublished(ctx, ev.ID); err != nil {  // помечаем только после успешного publish
            return err
        }
    }
    return nil
}
```

### Полная спецификация `POST /api/v1/orders`

**Авторизация:** `Bearer` обязателен, роль `customer`.

**Request:**
```json
{
  "product_id": "550e8400-e29b-41d4-a716-446655440000",
  "dropoff_x": 12.4,
  "dropoff_y": 55.1,
  "idempotency_key": "client-generated-uuid-v4"
}
```

| Поле | Тип | Правила |
|---|---|---|
| `product_id` | UUID | существует, `stock_qty > 0` |
| `dropoff_x`, `dropoff_y` | float | в пределах карты (например 0–100) |
| `idempotency_key` | string, опционально | если повтор — вернуть тот же заказ, не создавать дубликат |

**Response 202:**
```json
{
  "order_id": "9a7c3e2a-...",
  "status": "created",
  "product_id": "...",
  "pickup_parking_id": "...",
  "estimated_wait_minutes": null
}
```

**Ошибки:** `404 not_found` (товар), `422 out_of_stock`, `400 invalid_body`.

**Бизнес-правила (реализуй явно):**
1. Декремент `stock_qty` только в транзакции с созданием заказа.
2. `pickup_parking_id` берётся из `products.parking_id` — клиент не выбирает склад (упрощение MVP).
3. Вес заказа = `products.weight_g` — понадобится Dispatcher для проверки `max_payload_g`.

### Чекпоинт

```bash
# после seed
curl -s http://localhost:8080/api/v1/parkings | jq '.[0].id'  # PARKING_ID
curl -s "http://localhost:8080/api/v1/parkings/$PARKING_ID/products" | jq '.[0].id'  # PRODUCT_ID

curl -s -X POST http://localhost:8080/api/v1/orders \
  -H "Authorization: Bearer $TOKEN" \  # заголовок Authorization с JWT
  -H 'Content-Type: application/json' \  # заголовок Content-Type JSON
  -d "{\"product_id\":\"$PRODUCT_ID\",\"dropoff_x\":20,\"dropoff_y\":30}" | jq  # тело JSON заказа

# в Postgres:
psql "$DATABASE_URL" -c "SELECT status, product_id FROM orders ORDER BY created_at DESC LIMIT 1;"
psql "$DATABASE_URL" -c "SELECT event_type, published_at IS NOT NULL AS published FROM outbox_events ORDER BY created_at DESC LIMIT 1;" # проверка: событие записано и relay опубликовал
```
### Частые ошибки

- **Двойной заказ при double-click:** нет `idempotency_key` — добавь уникальный индекс `(user_id, idempotency_key)`.
- **Сток ушёл в минус:** забыл `SELECT ... FOR UPDATE` на строку product.
- **Outbox публикуется, заказа нет:** публикация вне транзакции — relay должен читать только committed rows (нормально), но insert outbox должен быть *внутри* той же tx, что order.

---

## Модуль 4. Kafka: событийная шина заказов

### Теория

**После этого модуля ты сможешь:** увидеть событие заказа в Kafka `orders.v1` через outbox relay.

Ты задавал вопрос "очередь vs Kafka, или всё в одном" — вот развёрнутый ответ. Kafka — это **распределённый commit log**, а не классическая очередь (RabbitMQ/SQS). Ключевые отличия, которые важны для дизайна:

- Сообщения **не удаляются** после чтения — они хранятся retention-период (например, 7 дней), и несколько независимых consumer groups могут читать один и тот же топик независимо (Dispatcher читает `orders.v1` для назначения; **ClickHouse Kafka Engine** читает тот же топик для аналитики — отдельный Go consumer для CH не нужен).
- **Партиционирование**: топик `orders.v1` делим на N партиций (например 6). Ключ сообщения — `order_id`. Kafka гарантирует порядок сообщений **внутри партиции**, поэтому если для одного заказа будет несколько событий (`OrderCreated`, потом гипотетически `OrderCancelled`), они попадут в одну партицию и будут обработаны по порядку.
- **Consumer group** = логический "воркер-пул". Dispatcher можно масштабировать до N реплик (N ≤ число партиций), Kafka сама распределит партиции между инстансами — это твой встроенный load-balancing и at-least-once delivery.

Топики, которые нам понадобятся на курсе:

| Топик | Партиции | Ключ | Producer | Consumer(s) |
|---|---|---|---|---|
| `orders.v1` | 6 | `order_id` | Backend API (через outbox relay) | Dispatcher; ClickHouse Kafka Engine |
| `order-status.v1` | 6 | `order_id` | Dispatcher | Backend API (обновляет статус в Postgres) |
| `drone.telemetry.v1` | 12 | `drone_id` | **Dispatcher** (из gRPC телеметрии) | ClickHouse Kafka Engine |
| `drone.events.v1` | 6 | `drone_id` | Dispatcher | ClickHouse Kafka Engine, Dispatcher (реестр) |

### Если ты из Python (Celery / RabbitMQ)

| Kafka | Celery / RabbitMQ |
|---|---|
| Topic | Exchange + routing key |
| Partition | очередь с ordering внутри |
| Consumer group | несколько воркеров на одну очередь |
| Retention log | сообщения не исчезают после ack |
| Outbox relay | `on_commit` + task — но outbox надёжнее при crash |

Формат сообщений — **JSON + `schema_version`** на старте (Avro — опциональный апгрейд).

### Пример

Событие `OrderCreated` (JSON-контракт, `orders.v1`):

```json
{
  "schema_version": 1,
  "event_type": "OrderCreated",
  "order_id": "uuid",
  "user_id": "uuid",
  "product_id": "uuid",
  "pickup_parking_id": "uuid",
  "weight_g": 450,
  "dropoff_x": 12.4,
  "dropoff_y": 55.1,
  "created_at": "2026-07-14T10:15:00Z"
}
```

> Контракт **идентичен** [Приложению B](#событие-ordercreated-ordersv1) — не дублируй поля в другом порядке.

Go-структура, из которой этот JSON генерируется (`backend/internal/kafkamsg/events.go`) — **обязательно объявляй её явно**, поля и `json`-теги должны совпадать с контрактом 1-в-1:

```go
package kafkamsg

import "tim

type OrderCreatedEvent struct {
    SchemaVersion   int       `json:"schema_version"`
    EventType       string    `json:"event_type"` // всегда "OrderCreated"
    OrderID         string    `json:"order_id"`
    UserID          string    `json:"user_id"`
    ProductID       string    `json:"product_id"`
    PickupParkingID string    `json:"pickup_parking_id"`
    WeightG         int       `json:"weight_g"`
    DropoffX        float64   `json:"dropoff_x"`
    DropoffY        float64   `json:"dropoff_y"`
    CreatedAt       time.Time `json:"created_at"`
}
```

> **Почему поля Go в `PascalCase`, а JSON — в `snake_case`:** `json.Marshal`/`Unmarshal` смотрят на struct-тег `` `json:"..."` ``, а не на имя поля Go (имена Go-полей обязаны начинаться с большой буквы, если ты хочешь, чтобы `encoding/json` их видел вообще — маленькая буква = поле неэкспортируемое, пакет `encoding/json` его игнорирует). Без тега `json.Marshal` возьмёт имя поля как есть (`OrderID`), и контракт не совпадёт с Приложением B — тег обязателен на каждом поле.
>
> **Почему у Dispatcher (модуль 5) своя копия этой структуры, а не общий пакет:** Backend и Dispatcher — разные Go-модули (разные `go.mod`, разные бинарники, возможно разные репозитории в проде), и они **не должны** зависеть от внутренних пакетов друг друга — это нарушило бы границы сервисов из модуля 0. Поэтому каждый сервис объявляет свою версию `OrderCreatedEvent` с идентичными `json`-тегами — это нормальная практика в микросервисах без общей схемы (апгрейд — Avro/Protobuf + Schema Registry, см. модуль 14). Раз имена полей и типы должны совпадать вручную, любое расхождение здесь — частый источник багов; сверяйся с Приложением B при любом изменении контракта.

Producer wrapper на Go (`github.com/segmentio/kafka-go` — проще для обучения, чем `confluent-kafka-go`, т.к. чистый Go без cgo):

```go
type Producer struct {
    writer *kafka.Writer
}

func NewProducer(brokers []string, topic string) *Producer {
    return &Producer{
        writer: &kafka.Writer{
            Addr:         kafka.TCP(brokers...),
            Topic:        topic,
            Balancer:     &kafka.Hash{}, // хэш по ключу -> консистентная партиция
            RequiredAcks: kafka.RequireAll, // ack от всех in-sync реплик — надёжность
            BatchTimeout: 10 * time.Millisecond,
        },
    }
}

func (p *Producer) PublishOrderCreated(ctx context.Context, ev kafkamsg.OrderCreatedEvent) error {
    payload, err := json.Marshal(ev)
    if err != nil {
        return err
    }
    return p.writer.WriteMessages(ctx, kafka.Message{
        Key:   []byte(ev.OrderID),  // ключ партиции = order_id — порядок событий заказа
        Value: payload,
        Headers: []kafka.Header{
            {Key: "event_type", Value: []byte("OrderCreated")},
        },
    })
}
```

Consumer со стороны Dispatcher (важно: **manual commit** после успешной обработки, чтобы не потерять сообщение при падении):

```go
r := kafka.NewReader(kafka.ReaderConfig{
    Brokers:     []string{"kafka:9092"},
    GroupID:     "dispatcher-group",
    Topic:       "orders.v1",
    MinBytes:    1,
    MaxBytes:    10e6,
    StartOffset: kafka.LastOffset, // новая consumer group — только новые сообщения; для отладки один раз: FirstOffset
})

for {
    m, err := r.FetchMessage(ctx) // не автокоммит
    if err != nil {
        log.Printf("fetch error: %v", err)
        continue
    }

    var ev kafkamsg.OrderCreatedEvent // тип объявлен в Dispatcher (своя копия контракта, см. модуль 4 выше)
    if err := json.Unmarshal(m.Value, &ev); err != nil {
        retries := parseRetryHeader(m.Headers) // см. DLQ ниже
        if retries >= 3 {
            publishToDLQ(ctx, m) // orders.v1.dlq
            _ = r.CommitMessages(ctx, m) // poison — убираем из основного топика
        } else {
            republishWithRetryCount(ctx, m, retries+1) // или sleep + не коммитить
        }
        continue
    }

    if assigned, err := dispatcher.TryAssign(ctx, ev); err != nil {  // идемпотентно: повторный OrderCreated не должен назначить второй раз
        log.Printf("handling failed, will retry: %v", err)
        continue // НЕ коммитим
    }
    if !assigned {
        continue // заказ в pending — коммитим, чтобы не блокировать партицию
    }

    _ = r.CommitMessages(ctx, m)
}
```

### Идемпотентность consumer

- **Dispatcher:** `TryAssign` / consumer — если заказ уже `assigned` в реестре, skip.
- **Backend `order-status`:** не откатывай `delivered` к `assigned` (сравни порядок статусов).
- **Outbox relay:** `published_at` + уникальный `event_id` в payload при at-least-once.

Деплой Kafka в Kind проще всего через Helm-чарт **Strimzi**:

```bash
kubectl create namespace kafka
kubectl apply -f 'https://strimzi.io/install/latest?namespace=kafka' -n kafka
kubectl apply -f - <<EOF
apiVersion: kafka.strimzi.io/v1beta2
kind: Kafka
metadata:
  name: drone-kafka
  namespace: kafka  # пространство имён drone-delivery
spec:
  kafka:
    version: 3.7.0
    replicas: 1
    listeners:
      - name: plain
        port: 9092
        type: internal
        tls: false
    config:
      offsets.topic.replication.factor: 1
      transaction.state.log.replication.factor: 1
      transaction.state.log.min.isr: 1
      default.replication.factor: 1
      min.insync.replicas: 1
    storage:
      type: ephemeral
  zookeeper:
    replicas: 1
    storage:
      type: ephemeral
EOF
```
### Задание

#### 4A — Compose + реальный Kafka (обязательно)

1. Используй Kafka из `docker-compose.dev.yaml` (`localhost:9092`).
2. Создай топики вручную или с `KAFKA_CFG_AUTO_CREATE_TOPICS_ENABLE=true`: `orders.v1`, `order-status.v1`, `drone.telemetry.v1`, `drone.events.v1`, `orders.v1.dlq`.
3. Подключи outbox-relay к реальному `kafka.Writer`; при ошибке брокера — **фиксированный retry** на следующем тике relay (200ms), без обязательного exponential backoff.
4. Debug-consumer / `kcat`: после `POST /api/v1/orders` видишь `OrderCreated` с `user_id` и `weight_g`.
5. DLQ: poison message после 3 неудачных parse → `orders.v1.dlq`.

#### 4B — Strimzi в Kind (опционально, модуль 8)

1. Задеплой Strimzi, создай `KafkaTopic` CR с партициями из таблицы.
2. Переключи `KAFKA_BROKERS` на bootstrap внутри кластера.

*(Апгрейд)* Schema Registry + Avro для `OrderCreated` — до модуля 9.

### Создание топиков (Strimzi KafkaTopic)

`deploy/k8s/kafka/orders-topic.yaml`:

```yaml
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: orders.v1
  namespace: kafka
  labels:
    strimzi.io/cluster: drone-kafka
spec:
  partitions: 6 # 6 партиций orders.v1 — ключ order_id
  replicas: 1
  config:
    retention.ms: 604800000 # 7 дней — можно переиграть consumer group с начала
```

Примени аналогично для `order-status.v1`, `drone.telemetry.v1`, `drone.events.v1`, `orders.v1.dlq`.

### Backend consumer `order-status.v1` (замыкает цикл для UI)

Файл `backend/internal/kafka/order_status_consumer.go` — отдельная горутина в `main.go`:

```go
func (c *OrderStatusConsumer) Run(ctx context.Context) {
    r := kafka.NewReader(kafka.ReaderConfig{
        Brokers: c.brokers, GroupID: "backend-order-status", Topic: "order-status.v1",  // отдельная consumer group — не мешает Dispatcher
    })
    defer r.Close()
    for {
        m, err := r.FetchMessage(ctx)  // ручной fetch — offset коммитим сами, не автокоммит
        if err != nil {
            if ctx.Err() != nil { return }
            c.log.Error("fetch", "err", err)
            continue
        }
        if err := c.handle(ctx, m.Value); err != nil {
            c.log.Error("handle", "err", err)
            continue // не коммитим — retry
        }
        _ = r.CommitMessages(ctx, m)
    }
}
```

### Чекпоинт Kafka

```bash
# после POST /api/v1/orders
kcat -b localhost:9092 -t orders.v1 -C -o beginning -e | jq '.user_id, .weight_g' # debug: OrderCreated с user_id и weight_g

# relay опубликовал — published_at не NULL
psql "$DATABASE_URL" -c "SELECT published_at IS NOT NULL FROM outbox_events ORDER BY created_at DESC LIMIT 1;"  # outbox опубликован в Kafka

# consumer lag (Strimzi / compose)
# kubectl exec ... kafka-consumer-groups.sh --describe --group dispatcher-group
```
### Частые ошибки

| Симптом | Причина | Решение |
|---|---|---|
| Пустой топик после заказа | relay не подключён / stub в M3 | M4: реальный `kafka.Writer` |
| Дубликаты `OrderCreated` | at-least-once relay | идемпотентность в Dispatcher |
| Consumer читает старые заказы | `StartOffset: FirstOffset` | `LastOffset` для prod-like |
| Сразу commit на parse error | как в старом примере | DLQ после N retries |
| `weight_g` отсутствует | payload outbox неполный | сверь с Appendix B |

---

## Модуль 5. Dispatcher Service: назначение дронов заказам

### Теория

**После этого модуля ты сможешь:** получить статус заказа `assigned` в Postgres через `order-status.v1`.

- **Dispatcher пишет в Kafka** (`order-status.v1`, `drone.telemetry.v1`, `drone.events.v1`) — единый формат событий и контроль доступа.

Dispatcher — мозг операционной части системы. Его обязанности:

1. Читать `orders.v1`, для каждого `OrderCreated` найти подходящий свободный дрон на `pickup_parking_id` (или ближайшем паркинге с наличием) с батареей ≥ порога и грузоподъёмностью ≥ веса товара.
2. Держать **in-memory реестр дронов** (`map[droneID]*DroneState`), синхронизированный через gRPC-соединения (модуль 6) — это твой "source of truth по факту", а Postgres в Backend API — это "источник правды для UI/истории", которые синхронизируются событиями.
3. При назначении: перевести дрон в `assigned`, отправить дрону gRPC-команду "лети туда-то", опубликовать `OrderStatusChanged{status: assigned}` в `order-status.v1`.
4. Слушать телеметрию дрона (через тот же gRPC stream) и по мере пролёта этапов публиковать дальнейшие статусы (`picked_up`, `in_flight`, `delivered`).
5. Если дронов нет — заказ в `pending`; **фиксированный ticker** (каждые 2 с) пересматривает очередь (не exponential backoff на уровне Kafka — это отдельная тема).

Важный архитектурный нюанс: **раз Dispatcher хранит состояние в памяти, он должен быть либо единственным экземпляром на "зону", либо состояние должно быть в общем сторе (Redis)**. Для учебного проекта возьмём подход "1 dispatcher = 1 зона города" (sharding по географии), это реалистично и учит партиционированию ответственности. Если хочешь параллелизм из коробки — вынеси реестр дронов в Redis (`HSET drone:{id} status ... battery ...`) с TTL и optimistic locking (`WATCH`/`MULTI` или Lua-скрипт) — это отдельное усложнение, делаем его в задании как stretch-goal.

Планировщик на старте — **жадный выбор самого заряженного** idle-дрона на `pickup_parking_id` (MVP; distance-based — stretch).

### Пример

Структура Dispatcher:

```
dispatcher/
├── cmd/dispatcher/main.go
├── internal/
│   ├── registry/           # in-memory реестр дронов и паркингов
│   ├── assign/             # алгоритм назначения
│   ├── kafkaconsumer/
│   ├── kafkaproducer/
│   └── dronelink/           # gRPC клиент/сервер к дронам (модуль 6)
```
### Go ↔ Python (мост для модуля 5)

| Go | Python asyncio |
|---|---|
| `sync.RWMutex` | `asyncio.Lock` (редко нужен в actor) |
| `select { case <-ticker.C:` | `asyncio.wait_for` / `sleep` в loop |
| `map[string]*DroneState` | `dict[str, DroneState]` |
| `for _, d := range` | `for d in registry.values()` |
| `chan` | `asyncio.Queue` |

### Сигнатуры (заготовки)

```go
type PendingQueue interface {
    Enqueue(ev kafkamsg.OrderCreatedEvent)
    RetryAll(try func(ev kafkamsg.OrderCreatedEvent) (remove bool))
}

type Registry interface {
    ByParking(parkingID string) []*DroneState
    MarkAssigned(droneID, orderID string) error  // атомарно помечаем дрон занятым до SendMission
    MarkIdle(droneID string)
}
```
Алгоритм назначения — **highest battery** среди idle на паркинге. `a.mu` — это `sync.RWMutex`: несколько горутин (обработчики Kafka-сообщений, retry-loop, HTTP-хендлер `/admin/drones`) могут одновременно читать реестр дронов, поэтому используем `RLock`, а не полный `Lock` — см. разбор `sync.RWMutex` в «Go для Pythonista», если конструкция новая:

```go
func (a *Assigner) FindDrone(order OrderCreatedEvent, weightG int) (*DroneState, bool) {
    a.mu.RLock()  // RWMutex: читатели (Kafka, retry, HTTP) не блокируют друг друга
    defer a.mu.RUnlock()

    var best *DroneState  // переменная
    for _, d := range a.registry.ByParking(order.PickupParkingID) {
        if d.Status != StatusIdle {
            continue
        }
        if d.BatteryPct < a.minBatteryPct { // например, 25%
            continue
        }
        if d.MaxPayloadG < weightG {
            continue
        }
        if best == nil || d.BatteryPct > best.BatteryPct {
            best = d // highest battery among idle drones on parking
        }
    }
    return best, best != nil
}
```
Структура события `OrderStatusChanged`, которое Dispatcher публикует в `order-status.v1` (`dispatcher/internal/kafkamsg/events.go`, контракт идентичен [Приложению B](#событие-orderstatuschanged-order-statusv1)):

```go
type OrderStatusChanged struct {
    SchemaVersion int    `json:"schema_version"`
    EventType     string `json:"event_type"` // всегда "OrderStatusChanged"
    OrderID       string `json:"order_id"`
    Status        string `json:"status"` // assigned|picked_up|in_flight|delivered|failed|cancelled
    DroneID       string `json:"drone_id"`
    Detail        string `json:"detail"`
    ChangedAt     string `json:"changed_at"` // RFC3339; в коде ниже опущено для краткости — задай перед Publish
}
```
Обработчик события `OrderCreated` — разделяем «попытка назначить» и «ошибка инфраструктуры»:

```go
// TryAssign возвращает: assigned=true если дрон назначен и status опубликован;
// assigned=false, err=nil если дронов нет (заказ ушёл в pending);
// err!=nil при сбое Kafka/gRPC — не коммитить offset.
func (d *Dispatcher) TryAssign(ctx context.Context, ev kafkamsg.OrderCreatedEvent) (assigned bool, err error) {
    drone, ok := d.assigner.FindDrone(ev, ev.WeightG)  // вес из события — сверяем с max_payload_g дрона
    if !ok {
        d.pending.Enqueue(ev)  // дронов нет — в очередь pending, err=nil (не poison)
        return false, nil
    }

    if err := d.registry.MarkAssigned(drone.ID, ev.OrderID); err != nil {  // атомарно помечаем дрон занятым до SendMission
        return false, fmt.Errorf("mark assigned: %w", err)
    }

    mission := dronepb.Mission{ /* ... */ }

    if err := d.droneLink.SendMission(drone.ID, mission); err != nil {
        d.registry.MarkIdle(drone.ID)  // откат реестра при сбое gRPC/Kafka publish
        return false, fmt.Errorf("send mission: %w", err)
    }

    if err := d.statusPublisher.Publish(ctx, kafkamsg.OrderStatusChanged{
        OrderID: ev.OrderID, Status: "assigned", DroneID: drone.ID,
    }); err != nil {
        d.registry.MarkIdle(drone.ID)  // откат реестра при сбое gRPC/Kafka publish
        return false, err
    }
    return true, nil
}
```
Фоновый retry pending (только **удаляем из pending при assigned=true**):

```go
func (d *Dispatcher) RetryLoop(ctx context.Context) {
    t := time.NewTicker(2 * time.Second)
    defer t.Stop()
    for {
        select {
        case <-ctx.Done():
            return
        case <-t.C:
            d.pending.RetryAll(func(ev kafkamsg.OrderCreatedEvent) bool {
                assigned, err := d.TryAssign(ctx, ev)  // идемпотентно: повторный OrderCreated не должен назначить второй раз
                if err != nil {
                    d.log.Error("retry assign", "order_id", ev
                    return false // оставляем в pending
                }
                return assigned // remove only when assigned
            })
        }
    }
}
```
### Фазы: что работает когда

| Фаза | Модули | gRPC | Kafka telemetry | Postgres status |
|---|---|---|---|---|
| Сейчас (M5) | 5 | stub/log | — | via order-status.v1 |
| M6–7 | 6–7 | реальный stream | Dispatcher→Kafka | end-to-end |
| M8+ | 8+ | K8s DNS | ClickHouse Engine | + Ingress |

### Задание

1. Реализуй in-memory реестр дронов (загружается стартово из Backend API через `GET /api/v1/admin/drones` — да, здесь единственный раз Dispatcher читает данные напрямую из Backend API по HTTP, это нормально: это read-only "инициализация состояния", а не владение данными).
2. Реализуй `FindDrone` и обработку `OrderCreated` (пока без реального gRPC — просто логируй "назначил дрон X на заказ Y", gRPC добавим в модуле 6-7).
3. Реализуй очередь ожидания (`pending`) и retry-loop.
4. Опубликуй `order-status.v1` и напиши в Backend API маленький consumer, который слушает этот топик и обновляет `orders.status` в Postgres (замкни цикл: заказ создан → видно в БД как `assigned`).
5. Стресс-тест: 3 дрона, 20 заказов через `hey`/`k6` — часть уходит в `pending` и назначается по тикеру retry, пока дроны не освободятся (модуль 7).

### Чекпоинт

```bash
# после POST /api/v1/orders
psql "$DATABASE_URL" -c "SELECT status FROM orders ORDER BY created_at DESC LIMIT 5;"  # статусы последних заказов
kcat -b localhost:9092 -t order-status.v1 -C -o -5 -e | jq .status # статусы assigned/delivered от Dispatcher
```
### Частые ошибки

| Симптом | Причина |
|---|---|
| Заказы навсегда в pending | `RetryAll` удаляет при `err==nil` без `assigned` |
| Двойное назначение | нет `MarkAssigned` атомарно |
| `weight_g` mismatch | не читаешь из `OrderCreated` |

---

## Модуль 6. gRPC-протокол Dispatcher ↔ Drone

### Теория

**После этого модуля ты сможешь:** держать gRPC bidi-stream между Dispatcher и дроном.

- **Дрон — только gRPC**, без прямой записи в Kafka: телеметрия идёт в Dispatcher, который публикует в топики (безопасность и единый контракт).

Ты выбрал gRPC для коммуникации Dispatcher↔Drone — это правильный выбор: связь долгоживущая, двунаправленная (дрон должен и получать команды, и постоянно слать телеметрию), и внутри кластера (сервис-сервис), где нет смысла платить накладные расходы REST/JSON.

Используем **bidirectional streaming RPC**: дрон открывает один stream к Dispatcher при старте и держит его открытым всё время жизни. По stream в одну сторону — команды (`Mission`, `ReturnToBase`, `Ack`), в другую — `Telemetry` и `MissionEvent` (`picked_up` / `delivered` / `failed`).

Почему один bidi-stream, а не два отдельных unary RPC ("отправить команду" + "получить телеметрию")? Потому что: (а) unary-RPC для непрерывной телеметрии means открывать/закрывать соединение на каждое сообщение — дорого; (б) bidi-stream даёт естественный "актор" на дрон — один горутина на чтение, одна на запись, простая модель конкурентности.

Discovery: дрон подключается **к Dispatcher** (dial-out). **Drone Simulator — gRPC client, Dispatcher — gRPC server.** В режиме A (модули 6–7): `DISPATCHER_ADDR=localhost:50051`. K8s Service — с модуля 8.

### Типы RPC в gRPC (шпаргалка)

| Тип | Пример | В курсе |
|---|---|---|
| Unary | `Ping` | опционально в proto |
| Server stream | сервер шлёт много | не используем |
| Client stream | клиент шлёт много | не используем |
| **Bidi stream** | `Connect` | **основной** — телеметрия + команды |

### Protobuf: field numbers и oneof

- Номера полей (`string drone_id = 1`) **никогда не переиспользуй** после релиза — только добавляй новые.
- `oneof payload` — в Go генерируется как интерфейс-обёртка (`DroneMessage_Telemetry`, `DroneMessage_Hello`).
- Сообщения в stream: `Telemetry` (не `TelemetryUpdate`), команды: `Mission`, `ReturnToBase`, `Ack`.

### Go ↔ Python (grpcio)

| Go | Python grpcio |
|---|---|
| `grpc.NewServer()` | `grpc.server()` |
| `RegisterDroneLinkServer` | generated servicer |
| `stream.Send` / `Recv` | `yield` / `for request in iterator` |
| `keepalive.ClientParameters` | `grpc.keepalive_options` |
| `insecure.NewCredentials()` | `grpc.insecure_channel()` |

См. полный контракт в [Приложении C](#приложение-c-grpc-все-сообщения-и-сценарии).

### Пример

`proto/drone/v1/drone.proto`:

```proto
syntax = "proto3";
package drone.v1;
option go_package = "drone-delivery/proto/drone/v1;dronepb";

service DroneLink {
// Дрон открывает один bidi stream на всё время жизни
  rpc Connect(stream DroneMessage) returns (stream DispatcherMessage);  // bidi stream: один TCP на всё время жизни дрона — телеметрия и команды в обе стороны
}

message DroneMessage {
  string drone_id = 1;  // = 1 навсегда: после релиза номер поля не переиспользуют, только добавляют новые
  oneof payload {  // в wire попадает ровно одна ветка; в Go — type switch по Payload
    Hello hello = 2;
    Telemetry telemetry = 3;
    MissionEvent mission_event = 4;
  }
}

message Hello {
  string serial = 1;
  int32 max_payload_g = 2;
  string current_parking_id = 3;
}

message Telemetry {
  double pos_x = 1;
  double pos_y = 2;
  int32 battery_pct = 3;
  string status = 4;  // строковый FSM-state: idle|assigned|flying_to_pickup|flying_to_dropoff|returning|charging|broken
  int64 ts_unix_ms = 5;
}

message MissionEvent {
  string order_id = 1;
  string event_type = 2;  // picked_up|delivered|failed
  string detail = 3;
}

message DispatcherMessage {
  oneof payload {  // в wire попадает ровно одна ветка; в Go — type switch по Payload
    Mission mission = 1;
    ReturnToBase return_to_base = 2;
    Ack ack = 3;
  }
}

message Mission {
  string order_id = 1;
  double pickup_x = 2;
  double pickup_y = 3;
  double dropoff_x = 4;
  double dropoff_y = 5;
  int32 weight_g = 6;
}

message ReturnToBase {
  string parking_id = 1;
  double pos_x = 2;
  double pos_y = 3;
}

message Ack {
  string message = 1;
}
```
Генерация кода:

```bash
protoc --go_out=. --go_opt=paths=source_relative \  # codegen: Go struct + gRPC stub из .proto; руками stream не пишем
       --go-grpc_out=. --go-grpc_opt=paths=source_relative \
       proto/drone/v1/drone.proto
```
Bootstrap gRPC-сервера (Dispatcher, `cmd/dispatcher/main.go`):

```go
lis, err := net.Listen("tcp", cfg.GRPCAddr)  // :50051
grpcServer := grpc.NewServer(
    grpc.KeepaliveParams(keepalive.ServerParameters{Time: 30 * time.Second}),  // без keepalive NAT/LB рвёт idle bidi-stream ~60 с; дрон «отваливается» молча
)
dronepb.RegisterDroneLinkServer(grpcServer, droneLinkSrv)
reflection.Register(grpcServer)  // dev only: grpcurl list/describe без своего клиента
go func() { _ = grpcServer.Serve(lis) }()
```
Сервер (Dispatcher), упрощённо. `dronepb.UnimplementedDroneLinkServer` встроен через **struct embedding** — см. разбор этой конструкции в «Go для Pythonista» (раздел «Перед началом»), если непонятно, зачем это поле без имени:

```go
type droneLinkServer struct {
    dronepb.UnimplementedDroneLinkServer  // встраивание заглушки: новые RPC в proto не ломают старый бинарь до реализации метода
    reg *registry.Registry
}

func (s *droneLinkServer) Connect(stream dronepb.DroneLink_ConnectServer) error {  // bidi handler: reader и writer в разных горутинах, иначе Recv блокирует Send
// первое сообщение обязано быть Hello
    first, err := stream.Recv()  // первое сообщение — Hello; без него Dispatcher не знает drone_id и не откроет outbound
    if err != nil {
        return err
    }
    hello := first.GetHello()
    if hello == nil {
        return status.Error(codes.InvalidArgument, "expected Hello first")  // жёсткий контракт handshake; иначе в реестре висят «анонимные» stream'ы
    }
    droneID := first.DroneId
    outbound := make(chan *dronepb.DispatcherMessage, 16)  // outbound-канал: SendMission пишет сюда, writer-goroutine шлёт в stream; Recv не блокируется
    s.reg.RegisterConnection(droneID, outbound)
    defer s.reg.UnregisterConnection(droneID)

    errCh := make(chan error, 2)

    go func() {  // writer goroutine
        for msg := range outbound {  // writer goroutine: единственное место, откуда идёт stream.Send команд
            if err := stream.Send(msg); err != nil {
                errCh <- err
                return
            }
        }
    }()

    go func() {  // reader goroutine
        for {
            in, err := stream.Recv()
            if err != nil {
                errCh <- err
                return
            }
            switch p := in.Payload.(type) {
            case *dronepb.DroneMessage_Telemetry:
                s.reg.UpdateTelemetry(droneID, p.Telemetry)
            case *dronepb.DroneMessage_MissionEvent:
                s.reg.HandleMissionEvent(droneID, p.MissionEvent)
            }
        }
    }()

    return <-errCh
}
```
> **Cleanup:** при обрыве stream — `UnregisterConnection`, пометить дрон `disconnected`, вернуть активный заказ в `pending`. **Клиент** при ошибке `Recv` — exponential backoff reconnect к `DISPATCHER_ADDR`.

Отправка миссии дрону из Dispatcher (используется в модуле 5):

```go
func (l *DroneLink) SendMission(droneID string, m dronepb.Mission) error {
    ch, ok := l.reg.Connection(droneID)
    if !ok {
        return fmt.Errorf("drone %s not connected", droneID)
    }
    select {
    case ch <- &dronepb.DispatcherMessage{Payload: &dronepb.DispatcherMessage_Mission{Mission: &m}}:
        return nil
    case <-time.After(time.Second):  // таймаут на полный outbound-канал: лучше ошибка, чем вечное ожидание Mission
        return fmt.Errorf("send timeout to drone %s", droneID)
    }
}
```
### Задание

1. Опиши `.proto` (база выше + `LowBatteryWarning` или своё сообщение).
2. Сгенерируй Go-код, подними gRPC-сервер в Dispatcher на `:50051` (`go run` + compose в режиме A).
3. *(Модуль 8)* Задеплой `Service` ClusterIP в K8s — DNS `dispatcher.drone-delivery.svc.cluster.local:50051`.
4. gRPC-клиент / `dronesim`: `Hello`, затем `Telemetry` раз в секунду; сервер логирует, шлёт `Ack` раз в 5 с.
5. Подключи реальную отправку `Mission` из модуля 5.
6. Обрыв соединения: дрон `disconnected`, заказ → `pending`, клиент reconnect.

### Полный gRPC-клиент на стороне Drone Simulator

Файл `dronesim/internal/link/client.go` — дрон **всегда** инициирует соединение к Dispatcher:

```go
package link

import (
    "context"
    "io"
    "log/slog"
    "time"

    dronepb "drone-delivery/proto/drone/v1"
    "google.golang.org/grpc"
    "google.golang.org/grpc/credentials/insecure"
    "google.golang.org/grpc/keepalive"
)

type Client struct {
    droneID string
    log     *slog.Logger
    stream  dronepb.DroneLink_ConnectClient
    cmds    chan *dronepb.DispatcherMessage
}

func Dial(ctx context.Context, addr, droneID, serial, parkingID string, maxPayloadG int32) (*Client, error) {
    conn, err := grpc.DialContext(ctx, addr,
        grpc.WithTransportCredentials(insecure.NewCredentials()),
        grpc.WithKeepaliveParams(keepalive.ClientParameters{  // без keepalive NAT/LB рвёт idle bidi-stream ~60 с; дрон «отваливается» молча
            Time: 20 * time.Second, Timeout: 5 * time.Second, PermitWithoutStream: true,  // keepalive ping даже без активных RPC; важно для долгоживущего bidi Connect
        }),
    )
    if err != nil {
        return nil, err
    }

    stub := dronepb.NewDroneLinkClient(conn)
    stream, err := stub.Connect(ctx)  // дрон; gRPC client: dial-out к Dispatcher, не слушает входящие
    if err != nil {
        return nil, err
    }

    c := &Client{droneID: droneID, log: slog.Default(), stream: stream, cmds: make(chan *dronepb.DispatcherMessage, 32)}  // outbound-канал: SendMission пишет сюда, writer-goroutine шлёт в stream; Recv не блокируется

// Первое сообщение; обязательный Hello
    if err := stream.Send(&dronepb.DroneMessage{
        DroneId: droneID,
        Payload: &dronepb.DroneMessage_Hello{
            Hello: &dronepb.Hello{
                Serial: serial, MaxPayloadG: maxPayloadG, CurrentParkingId: parkingID,
            },
        },
    }); err != nil {
        return nil, err
    }

    go c.readLoop()
    return c, nil
}

func (c *Client) readLoop() {
    for {
        msg, err := c.stream.Recv()
        if err != nil {
            if err != io.EOF {
                c.log.Error("grpc recv", "err", err)
            }
            close(c.cmds)
            return
        }
        select {
        case c.cmds <- msg:
        default:
            c.log.Warn("command channel full, dropping message")
        }
    }
}

func (c *Client) Commands() <-chan *dronepb.DispatcherMessage { return c.cmds }

func (c *Client) SendTelemetry(t dronepb.Telemetry) error {
    return c.stream.Send(&dronepb.DroneMessage{
        DroneId: c.droneID,
        Payload: &dronepb.DroneMessage_Telemetry{Telemetry: &t},
    })
}

func (c *Client) SendMissionEvent(orderID, eventType, detail string) error {
    return c.stream.Send(&dronepb.DroneMessage{
        DroneId: c.droneID,
        Payload: &dronepb.DroneMessage_MissionEvent{
            MissionEvent: &dronepb.MissionEvent{
                OrderId: orderID, EventType: eventType, Detail: detail,
            },
        },
    })
}
```
### grpcurl: отладка без написания клиента

```bash
# список сервисов (нужен reflection; включи в Dispatcher)
grpcurl -plaintext dispatcher:50051 list  # нужен reflection.Register в Dispatcher; иначе list пустой

# ручной Connect невозможен как unary; для bidi нужен клиент или dronesim  # bidi stream нельзя вызвать как unary — нужен клиент (dronesim) или grpcurl с -d @  # bidi stream нельзя вызвать как unary — нужен клиент (dronesim) или grpcurl с -d @
# но можно проверить, что порт слушает:
grpcurl -plaintext dispatcher:50051 describe drone.v1.DroneLink
```
Включи gRPC reflection в Dispatcher для dev:

```go
import "google.golang.org/grpc/reflection"
reflection.Register(grpcServer)  // dev only: grpcurl list/describe без своего клиента
```
### gRPC metadata и deadlines

Dispatcher может передать `trace_id` в metadata при ответе; дрон читает при необходимости:

```go
// server interceptor (Dispatcher)
func UnaryLoggingInterceptor(ctx context.Context, req any, info *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (any, error) {
    return handler(ctx, req)
}

// для stream: при SendMission добавь deadline на уровне бизнес-логики
ctx, cancel := context.WithTimeout(ctx, 3*time.Second)
defer cancel()
```
### Чекпоинт gRPC

1. `kubectl logs deploy/dispatcher | grep Hello` — видишь регистрацию дрона.
2. Каждую секунду в логах Dispatcher — `Telemetry` с меняющимися `pos_x/pos_y`.
3. После `POST /api/v1/orders` в логах дрона — `Mission received`, статус `flying_to_pickup`.

### Частые ошибки gRPC

| Симптом | Причина |
|---|---|
| `connection refused` | Service не создан / неверный DNS `dispatcher:50051` |
| `expected Hello first` | дрон отправил Telemetry до Hello |
| stream обрывается через 60s | нет keepalive / nginx proxy timeout |
| `drone not connected` | Dispatcher не зарегистрировал outbound channel после Hello |

---

## Модуль 7. Drone Simulator Service: физика, батарея, состояние

### Теория

**После этого модуля ты сможешь:** увидеть полёт дрона, телеметрию в логах и статус `delivered`.

Каждый инстанс Drone Simulator моделирует **один дрон** как конечный автомат (state machine) + простую кинематику. Состояния:

```
idle → assigned → flying_to_pickup → picked_up → flying_to_dropoff → delivered → returning → idle
                                                                                     ↘ charging → idle
low_battery в любой момент полёта → emergency_return → charging
```
Физика намеренно простая (это симуляция, не физдвижок): дрон летит по прямой от текущей точки к целевой с постоянной скоростью `v` (м/с, конфигурируемо), каждые `tick` (например 500мс) обновляет позицию линейной интерполяцией и тратит батарею пропорционально пройденному расстоянию + фиксированный расход "на месте" (hover, если ждёт). Заряд на паркинге восстанавливается тоже линейно (например 5%/сек при "быстрой" зарядке для тестов, конфигурируемо).

Это отличный повод применить **паттерн Actor / Finite State Machine** на Go: каждый Drone — это горутина со своим `state` и каналом входящих команд (`Mission`, `ReturnToBase` — получены по gRPC от Dispatcher) плюс внутренний "тикер" физики. Никакого мьютекса на state дрона не нужно, если весь mutable state живёт **только** внутри одной горутины, а снаружи с ним общаются только через каналы — это фундаментальный урок конкурентности в Go ("не делитесь памятью, общайтесь через каналы").

Дрон отправляет `Telemetry` каждый тик и `MissionEvent` при переходах (`picked_up`, `delivered`, `failed`).

### Python asyncio аналогии

| Go drone actor | Python |
|---|---|
| `for { select {` | `while True:` + `asyncio.wait(...)` |
| `commandsCh chan any` | `asyncio.Queue` для Mission |
| `ticker.C` | `asyncio.create_task(sleep_loop())` |
| один goroutine на дрон | один `async def run_drone()` task |

### Пример

Структура:

```
dronesim/
├── cmd/dronesim/main.go   # запускает N дронов (задаётся флагом/env), либо 1 под = 1 дрон (продовый подход)
├── internal/
│   ├── fsm/                # состояние + переходы
│   ├── physics/            # move(), battery calc
│   └── link/               # gRPC клиент к Dispatcher
```
FSM-ядро (сильно упрощено, суть — один `for select` цикл на горутину):

### Таблица переходов FSM

| From | Event | To |
|---|---|---|
| `idle` | Mission | `flying_to_pickup` |
| `flying_to_pickup` | reached pickup | `flying_to_dropoff` (+ `picked_up` event) |
| `flying_to_dropoff` | reached dropoff | `returning` (+ `delivered`) |
| `flying_to_dropoff` | battery < threshold | `returning` (+ `failed`) |
| `returning` | at parking | `charging` |
| `charging` | battery ≥ 95% | `idle` |
| any flight | chaos `broken` | `broken` |

Тип `State` и его значения (объяви до `Drone` — ниже используется как тип поля `state`):

```go
type State string  // string, не iota: в Telemetry.status и Kafka уходят те же литералы, что в Приложении E

const (
    StateIdle            State = "idle"
    StateAssigned        State = "assigned"
    StateFlyingToPickup  State = "flying_to_pickup"
    StatePickedUp        State = "picked_up"
    StateFlyingToDropoff State = "flying_to_dropoff"
    StateReturning       State = "returning"
    StateCharging        State = "charging"
    StateBroken          State = "broken"
)
```
> **Почему не `iota`:** классический Go-энам через `iota` (`StateIdle = iota` → 0, 1, 2...) даёт **числа**, а нам нужны ровно те строки, что летят в gRPC `Telemetry.status` и в Kafka JSON (`"flying_to_pickup"` и т.п.) — сравни с Приложением E/B, где статусы дрона и заказа — строки. Поэтому здесь константы типизированы как `string` (`type State string`), а не `int`. `iota` в этом курсе почти не встречается именно по этой причине: почти все наши "энамы" пересекают границу сервиса через JSON/protobuf, где стабильнее и нагляднее строка, чем позиционное число.

```go
type Drone struct {
    id                  string
    state               State
    pos                 Point
    batteryPct          float64
    mission             *dronepb.Mission
    parkingPos          Point
    speedMPS            float64
    dischargePerMeter   float64
    emergencyThreshold  float64
    chargeRatePerTick   float64
    commandsCh          chan any  // единственный вход команд в actor — весь mutable state только в Run(), без mutex
    outbound            *link.Client
}

func (d *Drone) handleCommand(cmd any) {
    switch c := cmd.(type) {
    case *dronepb.Mission:
        d.mission = c
        d.state = StateFlyingToPickup  // переход idle/assigned → полёт к точке забора по событию Mission
    case *dronepb.ReturnToBase:
        d.parkingPos = Point{c.PosX, c.PosY}
        d.state = StateReturning
    default:
// log unknown
    }
}
```
### gRPC → FSM bridge (`cmd/dronesim/main.go`)

```go
go func() {
    for msg := range grpcClient.Commands() {
        switch p := msg.Payload.(type) {
        case *dronepb.DispatcherMessage_Mission:
            drone.commandsCh <- p.Mission  // мост gRPC→FSM: stream reader не трогает state напрямую
        case *dronepb.DispatcherMessage_ReturnToBase:
            drone.commandsCh <- p.ReturnToBase  // мост gRPC→FSM: stream reader не трогает state напрямую
        }
    }
}()
go drone.Run(ctx)
```
```go
func (d *Drone) Run(ctx context.Context) {
    ticker := time.NewTicker(500 * time.Millisecond)
    defer ticker.Stop()

    for {
        select {
        case <-ctx.Done():
            return

        case cmd := <-d.commandsCh:  // gRPC-bridge пишет сюда — единственная точка смены миссии/маршрута
            d.handleCommand(cmd)

        case <-ticker.C:  // физика и Telemetry — только по тику; команды Mission приходят асинхронно в другой case
            d.tick()
            d.outbound.SendTelemetry(dronepb.Telemetry{
                PosX: d.pos.X, PosY: d.pos.Y,
                BatteryPct: int32(d.batteryPct),
                Status:     string(d.state),
                TsUnixMs:   time.Now().UnixMilli(),
            })
        }
    }
}

func (d *Drone) tick() {
    switch d.state {
    case StateFlyingToPickup:
        d.moveToward(Point{d.mission.PickupX, d.mission.PickupY})
        if d.reached(Point{d.mission.PickupX, d.mission.PickupY}) {
            d.state = StatePickedUp  // промежуточный picked_up: груз на борту, следующий тик — полёт к dropoff
            d.outbound.SendMissionEvent(d.mission.OrderId, "picked_up", "")  // событие picked_up — сигнал backend через Dispatcher/Kafka, не только смена state
            d.state = StateFlyingToDropoff
        }

    case StateFlyingToDropoff:
        d.moveToward(Point{d.mission.DropoffX, d.mission.DropoffY})
        if d.batteryPct < d.emergencyThreshold {
            d.outbound.SendMissionEvent(d.mission.OrderId, "failed", "low_battery")  // аварийный переход: заказ failed, дрон разворачивается на паркинг
            d.state = StateReturning  // emergency return после low_battery
            return
        }
        if d.reached(Point{d.mission.DropoffX, d.mission.DropoffY}) {
            d.outbound.SendMissionEvent(d.mission.OrderId, "delivered", "")
            d.mission = nil
            d.state = StateReturning
        }

    case StateReturning:
        d.moveToward(d.parkingPos)
        if d.reached(d.parkingPos) {
            d.state = StateCharging  // на паркинге зарядка линейная — отделена от полёта, тик тем же select
        }

    case StateCharging:
        d.batteryPct = min(100, d.batteryPct+d.chargeRatePerTick)
        if d.batteryPct >= 95 {  // 95%; гистерезис: не дёргаем idle↔charging на границе одного процента
            d.state = StateIdle
        }
    }
}

func (d *Drone) moveToward(target Point) {
    dx, dy := target.X-d.pos.X, target.Y-d.pos.Y
    dist := math.Hypot(dx, dy)
    step := d.speedMPS * 0.5
    if step >= dist {
        d.pos = target
    } else {
        d.pos.X += dx / dist * step
        d.pos.Y += dy / dist * step
    }
    moved := math.Min(step, dist)
    d.batteryPct -= moved * d.dischargePerMeter
}
```
Деплой: каждый дрон = отдельный под с env `DRONE_ID`, `DRONE_SERIAL`, `PARKING_ID`, `DISPATCHER_ADDR=dispatcher:50051`. Проще всего управлять флотом через `StatefulSet` с `replicas: N` — каждый под получает стабильное имя `drone-sim-0`, `drone-sim-1`, ... и на старте вычисляет свой `drone_id`/`parking_id` из индекса (`hostname`). Это удобный урок: StatefulSet не только для БД, но и для "именованных воркеров".

### Задание

#### 7a — Локально (обязательно)

1. FSM + физика, `DISPATCHER_ADDR=localhost:50051`, один дрон `go run ./cmd/dronesim`.
2. Сквозной прогон: `POST /api/v1/orders` → Kafka → Mission → `delivered` в Postgres.

#### 7b — Compose (обязательно)

3. Несколько дронов: разные `DRONE_ID` / env, общий compose-стек.

#### 7c — StatefulSet в Kind (опционально, модуль 8)

4. `StatefulSet` replicas=5, стабильные имена подов.

5. *(Stretch)* Chaos: `CHAOS_PROBABILITY=0.05` → `broken` + `POST /api/v1/admin/drones/{id}/repair`.

### Чекпоинт

```bash
kubectl logs deploy/dispatcher 2>/dev/null | tail -5 | grep -i telemetry || true
psql "$DATABASE_URL" -c "SELECT status FROM orders ORDER BY updated_at DESC LIMIT 1;"
```
### Частые ошибки

| Симптом | Причина |
|---|---|
| Дрон не двигается | Mission не попала в `commandsCh` |
| `emergencyThreshold` undefined | поля struct не инициализированы в main |
| Телеметрия есть, статус stuck | `MissionEvent` не шлётся / consumer backend |
| Race на state | мутация FSM вне actor goroutine |

---

## Модуль 8. Kubernetes: деплой всей системы в Kind

### Теория

**После этого модуля ты сможешь:** пройти весь happy path через `http://drone.local:8080` в Kind.

К этому моменту у тебя уже есть отдельные куски манифестов. Модуль 8 — это про то, чтобы собрать их в целостную, воспроизводимую систему с правильными Kubernetes-примитивами:

- **ConfigMap** — некритичная конфигурация (адреса брокеров, топики, пороги батареи).
- **Secret** — пароли БД, JWT-секрет.
- **Deployment** — stateless сервисы (backend, dispatcher, frontend): реплики, rolling update.
- **StatefulSet** — Postgres (для учебного проекта — 1 реплика с PVC; в проде — Patroni/CloudNativePG), Kafka (через Strimzi CRD, уже StatefulSet под капотом), Drone Simulator (стабильная идентичность = стабильный "дрон").
- **Service** — `ClusterIP` для внутренней коммуникации (backend↔postgres, dispatcher↔kafka), headless Service для StatefulSet, где нужны стабильные DNS-имена подов.
- **Ingress** — единая точка входа для фронта и `/api` (path-based routing на backend).
- **Liveness/Readiness Probes** — обязательны для всех Deployment/StatefulSet: без них Kubernetes не может понять, готов ли под принимать трафик (особенно важно для Dispatcher — если gRPC-сервер ещё не поднялся, а Service уже шлёт туда коннекты от дронов, они будут падать).
- **Resource requests/limits** — на каждый под, иначе в общем Kind-кластере один "прожорливый" под (например Spark-джоба) выест ресурсы у критичных сервисов.
- **Kustomize** (или Helm, но для учебного проекта Kustomize проще и "нативнее") — чтобы не копипастить YAML между окружениями `dev`/`stage`.

### Пример

`deploy/k8s/base/backend-deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
  namespace: drone-delivery
spec:
  replicas: 2
  selector:
    matchLabels: { app: backend }
  template:
    metadata:
      labels: { app: backend }
    spec:
      containers:
        - name: backend
          image: localhost:5001/backend:dev
          ports: [{ containerPort: 8080 }]
          envFrom:
            - configMapRef: { name: backend-config }
            - secretRef: { name: backend-secrets }
          readinessProbe:  # пока не ready — Service не шлёт трафик; критично для dispatcher до поднятия gRPC
            httpGet: { path: /healthz, port: 8080 }
            initialDelaySeconds: 3  # readiness раньше liveness; не убиваем под, пока он ещё стартует
            periodSeconds: 5
          livenessProbe:  # kubelet перезапустит контейнер при зависшем процессе; не путать с readiness
            httpGet: { path: /healthz, port: 8080 }
            initialDelaySeconds: 10  # liveness с большей задержкой; иначе kubelet рестартит медленно стартующий backend
            periodSeconds: 10
          resources:
            requests: { cpu: "100m", memory: "128Mi" }
            limits:   { cpu: "500m", memory: "256Mi" }
---
apiVersion: v1
kind: Service
metadata:
  name: backend
  namespace: drone-delivery
spec:
  selector: { app: backend }
  ports: [{ port: 8080, targetPort: 8080 }]
```
`deploy/k8s/base/ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: drone-delivery
  namespace: drone-delivery
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /api/$2  # Ingress срезает префикс /api — backend видит /api/v1/…, не /api/api/v1
spec:
  ingressClassName: nginx
  rules:
    - host: drone.local
      http:
        paths:
          - path: /healthz
            pathType: Exact
            backend:
              service: { name: backend, port: { number: 8080 } }
          - path: /api(/|$)(.*)
            pathType: ImplementationSpecific
            backend:
              service: { name: backend, port: { number: 8080 } }
          - path: /()(.*)
            pathType: Prefix
            backend:
              service: { name: frontend, port: { number: 80 } }
```
> **Важно про `/healthz`:** это единственный REST-путь без префикса `/api/v1` (см. роутер в разделе «Перед началом» и Приложение A). Через Ingress он маршрутизируется отдельным правилом `path: /healthz` **до** правила `/api(...)`, потому что `nginx.ingress.kubernetes.io/rewrite-target: /api/$2` применяется только к путям, начинающимся с `/api` — без этого правила `curl http://drone.local:8080/healthz` попал бы на frontend, а не на backend. Не путай с `/api/v1/healthz` — такого пути в роутере нет.

`deploy/k8s/base/configmap.yaml` (K8s DNS для сервисов):

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: backend-config
  namespace: drone-delivery
data:
  HTTP_ADDR: ":8080"
  DATABASE_URL: "postgres://drone:drone@postgres:5432/drone?sslmode=disable"
  KAFKA_BROKERS: "drone-kafka-kafka-bootstrap.kafka:9092"
  REDIS_URL: "redis://redis:6379/0"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: dispatcher-config
  namespace: drone-delivery
data:
  GRPC_ADDR: ":50051"
  KAFKA_BROKERS: "drone-kafka-kafka-bootstrap.kafka:9092"
  BACKEND_URL: "http://backend:8080"
  MIN_BATTERY_PCT: "25"
```
### Порядок деплоя (один раз настроить)

1. `make cluster-up` + registry `localhost:5001` + `containerdConfigPatches`
2. Strimzi Kafka + топики
3. Postgres StatefulSet / compose в кластере
4. Backend, Dispatcher, dronesim — `docker push` + `kubectl apply -k`
5. Ingress + `/etc/hosts`: `127.0.0.1 drone.local`
6. ClickHouse (M9), Airflow (M10) — по мере прохождения модулей

> **HPA для Dispatcher:** in-memory реестр **не шарится** между репликами. HPA в учебных целях — только чтобы пройти механику; в проде сначала Redis-реестр (модуль 5 stretch), потом масштабирование.

(Добавь `127.0.0.1 drone.local` в `/etc/hosts`, обращайся через `http://drone.local:8080` с учётом проброшенных портов из `kind-config.yaml`.)

`kustomization.yaml`:

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: drone-delivery
resources:
  - backend-deployment.yaml
  - dispatcher-deployment.yaml
  - dronesim-statefulset.yaml
  - postgres-statefulset.yaml
  - frontend-deployment.yaml
  - ingress.yaml
  - configmap.yaml
  - secrets.yaml
```
### Задание

1. Переведи все манифесты из предыдущих модулей в структуру `deploy/k8s/base` + `kustomization.yaml`. Разверни всё одной командой: `kubectl apply -k deploy/k8s/base`.
2. Добавь `readinessProbe`/`livenessProbe` каждому сервису (для backend/dispatcher — HTTP `/healthz`; для Postgres — `pg_isready`; для дронов — можно TCP-probe на технический health-порт, который ты добавишь рядом с gRPC).
3. Настрой `resources.requests/limits` для всех подов — подбери значения, глядя на `kubectl top pod` под нагрузкой.
4. Настрой `HorizontalPodAutoscaler` для Dispatcher (по CPU, `minReplicas: 1 maxReplicas: 3`) — тебе не нужен реальный масштаб для обучения, но важно пройти механику: metrics-server в Kind (`kind` не ставит его по умолчанию — установи отдельно).
5. Напиши `Makefile` или `deploy/deploy.sh`: build → push `localhost:5001` → `kubectl apply -k` → `rollout status`.

### Чекпоинт

```bash
curl -s http://drone.local:8080/healthz  # правило Ingress /healthz → backend :8080/healthz (без /api/v1!)
kubectl get pods -n drone-delivery
curl -s -H "Host: drone.local" http://127.0.0.1:8080/ | head
```
### Troubleshooting

| Симптом | Смотри |
|---|---|
| 404 на `/api/v1/...` | `rewrite-target: /api/$2`, path regex |
| `ImagePullBackOff` | `docker push localhost:5001/...`, kind-config mirrors |
| Дроны не коннектятся | `DISPATCHER_ADDR=dispatcher:50051`, readiness dispatcher |
| Двойной `/api/api` | неверный rewrite — должен быть `/api/$2` |

### Частые ошибки

- Забыли `drone.local` в `/etc/hosts`.
- Ingress до того, как ingress-nginx Ready.
- HPA масштабирует Dispatcher — заказы «теряются» между репликами (ожидаемо без Redis).

---

## Модуль 9. ClickHouse: аналитическое хранилище событий

### Теория

**После этого модуля ты сможешь:** выполнить `SELECT count() FROM drone_telemetry` и получить > 0.

- **Погода через Open-Meteo** — бесплатный ingestion без API-ключей; сырые погодные события пойдут в `weather_events` для join с заказами (см. [модуль 10](#модуль-10-airflow--pyspark-ночной-etl)).

Postgres прекрасен для OLTP (много маленьких транзакций, точечные запросы по индексу), но плох для аналитики по миллионам строк телеметрии ("средний заряд батареи по всем дронам за последний час", "сколько заказов доставлено по районам за месяц") — такие запросы сканируют огромные объёмы и Postgres не оптимизирован под колоночное хранение.

**ClickHouse** — колоночная OLAP-СУБД: данные хранятся по столбцам, что даёт огромное ускорение агрегаций (`SUM`, `AVG`, `COUNT ... GROUP BY`) и отличное сжатие. Мы используем движок таблиц **MergeTree** (базовый) и **Kafka Engine** — специальную "виртуальную таблицу", которая сама читает Kafka-топик и превращает сообщения в строки, которые дальше через `MATERIALIZED VIEW` перекладываются в реальную MergeTree-таблицу. Это стандартный паттерн "ClickHouse как consumer Kafka без единой строчки кода consumer'а".

Схема данных:
- `drone_telemetry_raw` (Kafka Engine, читает `drone.telemetry.v1`) → `MATERIALIZED VIEW` → `drone_telemetry` (MergeTree, партиционирование по дню, `ORDER BY (drone_id, ts)`).
- `order_events` (аналогично из `orders.v1` + `order-status.v1`) → таблица `order_events` для аналитики воронки заказов.

Партиционирование по дню (`PARTITION BY toYYYYMMDD(ts)`) + `ORDER BY` по ключам, по которым чаще всего фильтруешь/агрегируешь — это две главные ручки настройки производительности в ClickHouse, обязательно разберись, почему `ORDER BY` — это фактически "первичный индекс" в MergeTree (сортированные на диске данные), а не просто SQL-конструкция вывода.

### Пример

Деплой ClickHouse в Kind проще всего через **ClickHouse Operator (Altinity)**:

```bash
kubectl apply -f https://raw.githubusercontent.com/Altinity/clickhouse-operator/master/deploy/operator/clickhouse-operator-install-bundle.yaml
```
```yaml
apiVersion: "clickhouse.altinity.com/v1"
kind: "ClickHouseInstallation"  # CRD Altinity Operator для ClickHouse в k8s
metadata:
  name: drone-ch
  namespace: drone-delivery
spec:
  configuration:
    clusters:
      - name: "main"
        layout: { shardsCount: 1, replicasCount: 1 }
```
SQL (`ml/clickhouse/schema.sql`) — **полная схема**:

```sql
-- === TELEMETRY (drone.telemetry.v1) === — секция схемы
CREATE TABLE IF NOT EXISTS drone_telemetry_kafka
(
    drone_id     String,
    order_id     Nullable(String),
    pos_x        Float64,
    pos_y        Float64,
    battery_pct  Int32,
    status       String,
    ts_unix_ms   Int64
)
ENGINE = Kafka  -- виртуальный consumer Kafka — CH читает топик без Go-кода
SETTINGS
    kafka_broker_list = 'drone-kafka-kafka-bootstrap.kafka:9092',
    kafka_topic_list = 'drone.telemetry.v1',
    kafka_group_name = 'clickhouse-telemetry-v1',  -- уникальная consumer group на каждый Kafka Engine
    kafka_format = 'JSONEachRow',
    kafka_num_consumers = 2,
    kafka_skip_broken_messages = 100;  -- не валить consumer на одном битом JSON

CREATE TABLE IF NOT EXISTS drone_telemetry
(
    drone_id     String,
    order_id     Nullable(String),
    pos_x        Float64,
    pos_y        Float64,
    battery_pct  Int32,
    status       LowCardinality(String),
    ts           DateTime64(3),
    event_date   Date DEFAULT toDate(ts)
)
ENGINE = MergeTree  -- колоночное хранилище: INSERT → parts на диске, фоновый merge
PARTITION BY toYYYYMMDD(event_date)  -- pruning: WHERE по дате читает только нужные партиции
ORDER BY (drone_id, ts)  -- ключ сортировки на диске → разреженный первичный индекс (≠ ORDER BY в SELECT)
TTL event_date + INTERVAL 30 DAY DELETE;  -- автоудаление старых партиций по event_date

CREATE MATERIALIZED VIEW IF NOT EXISTS drone_telemetry_mv TO drone_telemetry AS  -- триггер на INSERT в Kafka Engine → перекладка в MergeTree
SELECT
    drone_id, order_id, pos_x, pos_y, battery_pct, status,
    toDateTime64(ts_unix_ms / 1000, 3) AS ts
FROM drone_telemetry_kafka;

-- === ORDERS (orders.v1 + order-status.v1 → единая order_events) ===
CREATE TABLE IF NOT EXISTS orders_kafka
(
    raw String
) ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'drone-kafka-kafka-bootstrap.kafka:9092',
    kafka_topic_list = 'orders.v1',
    kafka_group_name = 'clickhouse-orders-v1',  -- уникальная consumer group на каждый Kafka Engine
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_skip_broken_messages = 10;  -- не валить consumer на одном битом JSON

CREATE TABLE IF NOT EXISTS order_status_kafka
(
    raw String
) ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'drone-kafka-kafka-bootstrap.kafka:9092',
    kafka_topic_list = 'order-status.v1',
    kafka_group_name = 'clickhouse-order-status-v1',  -- уникальная consumer group на каждый Kafka Engine
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_skip_broken_messages = 10;  -- не валить consumer на одном битом JSON

CREATE TABLE IF NOT EXISTS order_events
(
    order_id           String,
    event_type         LowCardinality(String),
    status             LowCardinality(String),
    user_id            Nullable(String),
    pickup_parking_id  Nullable(String),
    weight_g           Nullable(Int32),
    drone_id           Nullable(String),
    ts                 DateTime64(3),
    event_date         Date DEFAULT toDate(ts)
)
ENGINE = MergeTree  -- колоночное хранилище: INSERT → parts на диске, фоновый merge
PARTITION BY toYYYYMMDD(event_date)  -- pruning: WHERE по дате читает только нужные партиции
ORDER BY (order_id, ts);  -- ключ сортировки на диске → разреженный первичный индекс (≠ ORDER BY в SELECT)

CREATE MATERIALIZED VIEW IF NOT EXISTS order_events_from_orders_mv TO order_events AS  -- триггер на INSERT в Kafka Engine → перекладка в MergeTree
SELECT
    JSONExtractString(raw, 'order_id') AS order_id,
    JSONExtractString(raw, 'event_type') AS event_type,
    'created' AS status,
    JSONExtractString(raw, 'user_id') AS user_id,
    JSONExtractString(raw, 'pickup_parking_id') AS pickup_parking_id,
    JSONExtractInt(raw, 'weight_g') AS weight_g,
    CAST(NULL, 'Nullable(String)') AS drone_id,
    parseDateTime64BestEffort(JSONExtractString(raw, 'created_at')) AS ts
FROM orders_kafka
WHERE JSONExtractString(raw, 'event_type') = 'OrderCreated';

CREATE MATERIALIZED VIEW IF NOT EXISTS order_events_from_status_mv TO order_events AS  -- триггер на INSERT в Kafka Engine → перекладка в MergeTree
SELECT
    JSONExtractString(raw, 'order_id') AS order_id,
    JSONExtractString(raw, 'event_type') AS event_type,
    JSONExtractString(raw, 'status') AS status,
    CAST(NULL, 'Nullable(String)') AS user_id,
    CAST(NULL, 'Nullable(String)') AS pickup_parking_id,
    CAST(NULL, 'Nullable(Int32)') AS weight_g,
    JSONExtractString(raw, 'drone_id') AS drone_id,
    parseDateTime64BestEffort(JSONExtractString(raw, 'changed_at')) AS ts
FROM order_status_kafka;

-- === DRONE BUSINESS EVENTS (drone.events.v1) === — секция схемы
CREATE TABLE IF NOT EXISTS drone_events_kafka
(
    raw String
) ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'drone-kafka-kafka-bootstrap.kafka:9092',
    kafka_topic_list = 'drone.events.v1',
    kafka_group_name = 'clickhouse-drone-events-v1',  -- уникальная consumer group на каждый Kafka Engine
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_skip_broken_messages = 10;  -- не валить consumer на одном битом JSON

CREATE TABLE IF NOT EXISTS drone_events
(
    drone_id    String,
    event_type  LowCardinality(String),
    order_id    Nullable(String),
    payload     String,
    ts          DateTime64(3),
    event_date  Date DEFAULT toDate(ts)
)
ENGINE = MergeTree  -- колоночное хранилище: INSERT → parts на диске, фоновый merge
PARTITION BY toYYYYMMDD(event_date)  -- pruning: WHERE по дате читает только нужные партиции
ORDER BY (drone_id, ts);  -- ключ сортировки на диске → разреженный первичный индекс (≠ ORDER BY в SELECT)

CREATE MATERIALIZED VIEW IF NOT EXISTS drone_events_mv TO drone_events AS  -- триггер на INSERT в Kafka Engine → перекладка в MergeTree
SELECT
    JSONExtractString(raw, 'drone_id') AS drone_id,
    JSONExtractString(raw, 'event_type') AS event_type,
    nullIf(JSONExtractString(raw, 'order_id'), '') AS order_id,
    raw AS payload,
    coalesce(parseDateTime64BestEffortOrNull(JSONExtractString(raw, 'ts')), now64(3)) AS ts
FROM drone_events_kafka;

-- === PARKINGS DIM (справочник для join с погодой по city_zone, нужен PySpark-джобе модуля 10) ===
-- Это не событие из Kafka, а копия справочника из Postgres (parkings) + поле city_zone из seed (Приложение I).
-- Заполняй вручную/скриптом при сидировании: INSERT INTO parkings_dim VALUES (...);
CREATE TABLE IF NOT EXISTS parkings_dim
(
    id         String,
    name       String,
    city_zone  LowCardinality(String),
    pos_x      Float64,
    pos_y      Float64
)
ENGINE = MergeTree  -- колоночное хранилище: INSERT → parts на диске, фоновый merge
ORDER BY id;  -- ключ сортировки справочника на диске (≠ ORDER BY в SELECT)
```
> **`parkings_dim`:** PySpark-джоба модуля 10 (`aggregate_demand.py`) джойнит заказы с этой таблицей по `parkings.id == pickup_parking_id`, чтобы получить `city_zone` и объединить с погодой. Наполни её при сидировании (модуль 3/Приложение I) — например, отдельным INSERT сразу после вставки паркингов в Postgres, с теми же `id`, но полем `city_zone` (`north`, `center`, ...).

**Операционные заметки:**
- У каждого Kafka Engine — **уникальный** `kafka_group_name` (иначе конкуренция за партиции).
- `kafka_skip_broken_messages` — не валить consumer на одном битом JSON.
- Producer телеметрии — **Dispatcher** (см. Appendix F), не dronesim напрямую.

Пример аналитического запроса:

```sql
SELECT
    toStartOfHour(ts) AS hour,
    avg(battery_pct) AS avg_battery,
    count() AS telemetry_points
FROM drone_telemetry
WHERE event_date = today()
GROUP BY hour
ORDER BY hour;  -- сортировка результата запроса (это уже SQL SELECT, не DDL MergeTree)
```
### Задание

1. Задеплой ClickHouse через Altinity Operator, примени схему выше (Kafka Engine + MergeTree + Materialized View) для телеметрии и для событий заказов.
2. Погоняй систему (создай 30-50 заказов через скрипт нагрузки) и убедись, что данные реально появляются в ClickHouse: `SELECT count() FROM drone_telemetry`.
3. Напиши 3 аналитических запроса своими руками (не копируя пример): (а) среднее время доставки заказа по часам суток; (б) доля `failed` миссий к общему числу; (в) топ-3 паркинга по числу исходящих заказов за день.
4. Добавь таблицу `weather_events` (пока с фейковыми/захардкоженными данными — реальный источник появится в модуле 10-11): `city_zone, temp_c, wind_ms, precipitation_mm, ts`. Она понадобится для ML-модуля.
5. *(Stretch)* TTL уже в схеме выше (`TTL event_date + INTERVAL 30 DAY DELETE`).

### Чекпоинт

```bash
clickhouse-client --query "SELECT count() FROM drone_telemetry"  # проверка данных в CH из CLI
clickhouse-client --query "SELECT event_type, count() FROM order_events GROUP BY event_type"  # проверка данных в CH из CLI
clickhouse-client --query "SELECT count() FROM drone_events"  # проверка данных в CH из CLI
```
### Частые ошибки

| Симптом | Причина |
|---|---|
| Пустая `drone_telemetry` | JSON поля не совпадают с Kafka message |
| Дубли в CH | пересоздал MV без нового consumer group |
| `order_events` только created | не подключён `order-status.v1` engine |
| CH не читает Kafka | неверный bootstrap host в k8s |

---

## Модуль 10. Airflow + PySpark: ночной ETL

### Теория

**После этого модуля ты сможешь:** запустить ночной Airflow DAG и записать агрегаты в ClickHouse.

Зачем нам вообще Airflow, если ClickHouse уже получает данные почти в реальном времени через Kafka Engine? Разделение ответственности:

- **Kafka Engine → ClickHouse (модуль 9)** — hot path, near-real-time, для операционных дашбордов и дебага.
- **Airflow + PySpark (этот модуль)** — это "batch path": тяжёлые агрегации, join между разными источниками (телеметрия + погода + заказы), подготовка **обучающей выборки** для ML, которую нет смысла (и не нужно) считать в реальном времени. Классический паттерн batch-слоя поверх уже накопленных сырых данных (в духе Lambda-архитектуры, только без отдельного serving-слоя — у нас его роль играет ClickHouse же, но уже с агрегированными таблицами).

DAG по крону `schedule="0 23 * * *"` (как в коде ниже — **без** лишнего `extract_raw_from_clickhouse`, данные уже в CH):

```None
spark_aggregate_demand      (PySpark — читает ClickHouse)
        │
        ▼
  load → demand_hourly_agg
        │
        ▼
  train_model (stub в M10, реальный код в M11)
        │
        ▼
  publish_model (stub в M10)
```
Добавь отдельную задачу **`ingest_weather`** (PythonOperator или CronJob) — пишет в `weather_events` из Open-Meteo (см. Appendix F).

PySpark здесь работает в режиме "читаем много сырых строк из ClickHouse (через JDBC/HTTP интерфейс или экспортированный Parquet), агрегируем по времени/зоне/паркингу, пишем агрегаты обратно". Для учебного Kind-кластера поднимать полноценный YARN/standalone Spark-кластер избыточно — используем `spark.master=local[*]` внутри одного Pod (KubernetesPodOperator из Airflow), это честный PySpark-код, просто не распределённый физически — механика Spark (DataFrame API, ленивые трансформации, `.explain()`) от этого не меняется и переносится на настоящий кластер один в один.

### Пример

DAG (`ml/airflow/dags/nightly_pipeline.py`):

```python
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.cncf.kubernetes.operators.kubernetes_pod import KubernetesPodOperator
from datetime import datetime, timedelta

default_args = {
    "owner": "drone-delivery",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="nightly_pipeline",
    schedule="0 23 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    default_args=default_args,
    tags=["ml", "etl"],
) as dag:

    spark_aggregate = KubernetesPodOperator(
        task_id="spark_aggregate_demand",
        name="spark-aggregate-demand",
        namespace="drone-delivery",
        image="localhost:5001/spark-jobs:dev",
        cmds=["spark-submit"],
        arguments=[
            "/app/jobs/aggregate_demand.py",
            "--clickhouse-host", "drone-ch",
            "--output-table", "demand_hourly_agg",
            "--run-date", "{{ ds }}",  # {{ ds }} = YYYY-MM-DD data interval (не время клика Trigger в UI)
        ],
        get_logs=True,
    )

    def _train_stub(**context):
        context["ti"].xcom_push(key="metrics", value={"mae": 1.0})

    def _publish_stub(**context):
        pass

    train_model = PythonOperator(task_id="train_model", python_callable=_train_stub)
    publish_model = PythonOperator(task_id="publish_model", python_callable=_publish_stub)

    spark_aggregate >> train_model >> publish_model
```
DDL `demand_hourly_agg` (`ml/clickhouse/schema.sql`):

```sql
CREATE TABLE IF NOT EXISTS demand_hourly_agg
(
    hour DateTime,
    pickup_parking_id String,
    city_zone String,
    orders_count UInt32,
    avg_weight_g Float64,
    temp_c Nullable(Float32),
    wind_ms Nullable(Float32),
    precipitation_mm Nullable(Float32)
)
ENGINE = MergeTree  -- колоночное хранилище: INSERT → parts на диске, фоновый merge
ORDER BY (pickup_parking_id, hour);  -- ключ сортировки на диске → быстрый фильтр по паркингу+часу (≠ ORDER BY в SELECT)
```
PySpark job (`ml/spark_jobs/aggregate_demand.py`):

```python
import argparse
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

def delete_partition(spark, host: str, table: str, run_date: str) -> None:  # идемпотентность: ALTER DELETE партиции за run_date перед append
    (
        spark.read.format("jdbc")
        .option("url", f"jdbc:clickhouse://{host}:8123/default")
        .option("query", f"ALTER TABLE {table} DELETE WHERE toDate(hour) = '{run_date}'")
        .option("driver", "com.clickhouse.jdbc.ClickHouseDriver")
        .load()
    )

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--clickhouse-host", required=True)
    parser.add_argument("--output-table", required=True)
    parser.add_argument("--run-date", required=True)  # дата инкремента из Airflow {{ ds }}
    args = parser.parse_args()
    run_date = args.run_date  # run_date из CLI = {{ ds }} из Airflow

    spark = SparkSession.builder.appName("aggregate_demand").getOrCreate()

    orders = (
        spark.read.format("jdbc")
        .option("url", f"jdbc:clickhouse://{args.clickhouse_host}:8123/default")
        .option("dbtable", f"(SELECT * FROM order_events WHERE event_date = '{run_date}') AS orders")  # инкрементальный extract: только партиция за run_date
        .option("driver", "com.clickhouse.jdbc.ClickHouseDriver")
        .load()
    )

    weather = (
        spark.read.format("jdbc")
        .option("url", f"jdbc:clickhouse://{args.clickhouse_host}:8123/default")
        .option("dbtable", f"(SELECT * FROM weather_events WHERE toDate(ts) = '{run_date}') AS weather")
        .option("driver", "com.clickhouse.jdbc.ClickHouseDriver")
        .load()
    )

    orders_hourly = (
        orders
        .filter(F.col("event_type") == "OrderCreated")
        .withColumn("hour", F.date_trunc("hour", F.col("ts")))
        .groupBy("hour", "pickup_parking_id")
        .agg(F.count("*").alias("orders_count"), F.avg("weight_g").alias("avg_weight_g"))
    )

    weather_hourly = weather.withColumn("hour", F.date_trunc("hour", F.col("ts")))

    # join по hour + zone: parking_id → city_zone через справочник или колонку в seed
    parkings = (
        spark.read.format("jdbc")
        .option("url", f"jdbc:clickhouse://{args.clickhouse_host}:8123/default")
        .option("dbtable", "parkings_dim")
        .option("driver", "com.clickhouse.jdbc.ClickHouseDriver")
        .load()
    )
    orders_with_zone = orders_hourly.join(parkings, orders_hourly.pickup_parking_id == parkings.id, "left")

    joined = orders_with_zone.join(
        weather_hourly,
        (orders_with_zone.hour == weather_hourly.hour) & (orders_with_zone.city_zone == weather_hourly.city_zone),
        how="left",
    ).select(
        "hour", "pickup_parking_id", "city_zone", "orders_count", "avg_weight_g",
        "temp_c", "wind_ms", "precipitation_mm",
    )

    delete_partition(spark, args.clickhouse_host, args.output_table, run_date)  # убрать старые строки за run_date — повторный DAG run не удвоит count()

    (
        joined.write.format("jdbc")
        .option("url", f"jdbc:clickhouse://{args.clickhouse_host}:8123/default")
        .option("dbtable", args.output_table)
        .option("driver", "com.clickhouse.jdbc.ClickHouseDriver")
        .mode("append")  # append после DELETE: одна версия агрегата на run_date
        .save()
    )

if __name__ == "__main__":
    main()
```
### Задание

1. Задеплой Airflow в Kind (проще всего — официальный Helm-чарт `apache-airflow/airflow`), включи `KubernetesExecutor` (не `LocalExecutor` — так задачи реально запускаются как отдельные поды, это ближе к продовой практике и позволяет тебе продолжать использовать паттерн "1 образ = 1 джоба").
2. Собери Docker-образ `spark-jobs` с PySpark + JDBC-драйвером ClickHouse, напиши и протестируй `aggregate_demand.py` локально (`spark-submit` в докере) до подключения к Airflow.
3. Создай таблицу `demand_hourly_agg` в ClickHouse под результат джобы.
4. Собери DAG `nightly_pipeline` с задачами `spark_aggregate_demand → train_model → publish_model` (последние два — заглушки, реальный ML появится в модуле 11), проверь ручной запуск (`airflow dags trigger nightly_pipeline`) через Airflow UI.
5. Настрой алертинг на неудачу DAG (Airflow `on_failure_callback`, можно просто в лог или в заглушечный Slack-webhook) — привычка думать про эксплуатацию пайплайнов, а не только про "работает один раз локально".

---

## Модуль 11. ML: прогноз спроса на основе погоды и истории заказов

### Теория

**После этого модуля ты сможешь:** получить ответ от `/predict/demand` на основе обученной модели.

- **Два ML use-case:** (1) прогноз спроса для диспетчеров, (2) ETA для клиента на чекауте.

У тебя была верная интуиция: "на основе погоды смотреть количество заказов". Формализуем это в конкретную ML-задачу, чтобы не растекаться:

**Задача: прогноз количества заказов (`orders_count`) на следующий час для каждого паркинга, на основе погоды и истории.** Это классическая **регрессия временных рядов с внешними признаками (exogenous features)** — не пугайся термина, суть простая: обучаем модель предсказывать число, а не класс, и одна из "фич" — время (час, день недели), а другие — погода.

Зачем это нужно системе (не просто "для галочки"): предсказанный спрос по паркингу и часу используется:
1. **Внутренне (capacity planning)** — сколько дронов держать заряженными "про запас" на каждом паркинге к определённому часу (это может быть отдельный фоновый джоб, читающий прогноз и подсказывающий диспетчерам "заряжай больше дронов на паркинге X к 18:00, ожидается всплеск").
2. **Клиентам** — примерная **ETA заказа** может учитывать текущую загруженность (если на паркинге прогнозируется много заказов и мало свободных дронов — предупреждаем клиента о более долгой доставке ещё до создания заказа).

Признаки (features) для модели:
- `hour_of_day` (0-23, лучше закодировать циклически: `sin(2π·hour/24)`, `cos(2π·hour/24)` — иначе модель не поймёт, что 23 и 0 часа "рядом");
- `day_of_week` (0-6, аналогично циклически или one-hot);
- `temp_c`, `wind_ms`, `precipitation_mm` (погода);
- `pickup_parking_id` (категориальный признак — one-hot или target encoding);
- `orders_count_lag_1h`, `orders_count_lag_24h` (авторегрессионные признаки — "сколько заказов было час назад / сутки назад в это же время") — обычно самые сильные предикторы для спроса.

Модель: начни с **простого линейного baseline (Ridge regression)**, чтобы иметь метрику для сравнения, потом перейди на **Gradient Boosting (XGBoost/LightGBM)** — он лучше работает с нелинейными взаимодействиями признаков и категориальными фичами почти "из коробки". Метрика — **MAE (Mean Absolute Error)**, она интерпретируема ("в среднем ошибаемся на N заказов") в отличие от MSE.

Важный урок ML-инженерии, не только моделирования: **train/test split по времени, а не случайно** (time-based split) — иначе ты "подсматриваешь из будущего в прошлое" и получаешь неоправданно хорошие метрики, которые развалятся в проде.

### Пример

`ml/ml_training/train.py`:

```python
import numpy as np
import pandas as pd
from clickhouse_connect import get_client
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
import xgboost as xgb
import joblib

FEATURE_COLUMNS = [
    "hour_sin", "hour_cos", "dow_sin", "dow_cos",
    "parking_code",
    "temp_c", "wind_ms", "precipitation_mm",
    "orders_count_lag_1h", "orders_count_lag_24h",
]

def load_dataset() -> pd.DataFrame:
    client = get_client(host="drone-ch")
    df = client.query_df("""
        SELECT hour, pickup_parking_id, orders_count, avg_weight_g,
               temp_c, wind_ms, precipitation_mm
        FROM demand_hourly_agg
        ORDER BY pickup_parking_id, hour
    """)
    return df

def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["pickup_parking_id", "hour"]).copy()
    df["hour_of_day"] = df["hour"].dt.hour
    df["dow"] = df["hour"].dt.dayofweek

    df["hour_sin"] = np.sin(2 * np.pi * df["hour_of_day"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour_of_day"] / 24)
    df["dow_sin"] = np.sin(2 * np.pi * df["dow"] / 7)
    df["dow_cos"] = np.cos(2 * np.pi * df["dow"] / 7)

    df["orders_count_lag_1h"] = df.groupby("pickup_parking_id")["orders_count"].shift(1)
    df["orders_count_lag_24h"] = df.groupby("pickup_parking_id")["orders_count"].shift(24)
    df = df.dropna(subset=["orders_count_lag_1h", "orders_count_lag_24h"])
    return df

def encode_parking_codes(train: pd.DataFrame, test: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:  # factorize только на train — иначе утечка категорий из test
    train = train.copy()
    test = test.copy()
    train["parking_code"], uniques = pd.factorize(train["pickup_parking_id"])  # коды паркингов строим только по train
    parking_map = {pid: i for i, pid in enumerate(uniques)}
    test["parking_code"] = test["pickup_parking_id"].map(parking_map).fillna(-1).astype(int)  # test: те же коды, что на train; неизвестный паркинг → -1
    return train, test, parking_map

def time_based_split(df: pd.DataFrame, test_fraction: float = 0.2):
    cutoff = df["hour"].quantile(1 - test_fraction)
    train = df[df["hour"] < cutoff]
    test = df[df["hour"] >= cutoff]
    return train, test

def train_and_evaluate() -> dict:
    df = build_features(load_dataset())
    train, test = time_based_split(df)
    train, test, parking_map = encode_parking_codes(train, test)  # после time-based split: train → map, test через parking_map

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
    joblib.dump({"model": model, "parking_map": parking_map}, "/tmp/model_candidate.pkl")  # сохраняем parking_map рядом с моделью для inference

    return {"baseline_mae": baseline_mae, "mae": xgb_mae, "n_test_rows": len(test)}
```
`ml/ml_training/publish.py` — версионирование модели без лишней инфраструктуры (для учебного проекта — просто PVC + симлинк; апгрейд — MLflow Model Registry, отдельным заданием ниже):

```python
import shutil
import time

def publish_current_model():
    version = int(time.time())
    dst = f"/models/model_{version}.pkl"
    shutil.copy("/tmp/model_candidate.pkl", dst)
    with open("/models/CURRENT", "w") as f:
        f.write(dst)
```
Inference-сервис (маленький FastAPI, отдельный под, читает `/models/CURRENT`):

```python
from fastapi import FastAPI
import joblib

app = FastAPI()
_bundle = None
_model_path = None

def get_bundle() -> dict:
    global _bundle, _model_path
    with open("/models/CURRENT") as f:
        path = f.read().strip()
    if path != _model_path:
        _bundle = joblib.load(path)
        _model_path = path
    return _bundle

@app.get("/predict/demand")
def predict_demand(parking_id: str, hour_iso: str):
    bundle = get_bundle()
    features = build_features_for_request(parking_id, hour_iso, bundle["parking_map"])
    prediction = bundle["model"].predict([features])[0]
    return {"parking_id": parking_id, "hour": hour_iso, "predicted_orders": float(prediction)}
```
`build_features_for_request` — зеркало train (SQL + лаги):

```python
def build_features_for_request(parking_id: str, hour_iso: str, parking_map: dict) -> list[float]:
    client = get_client(host="drone-ch")
    hour = pd.Timestamp(hour_iso)
    row = client.query_df("""  # история заказов для лагов
        SELECT orders_count FROM demand_hourly_agg
        WHERE pickup_parking_id = {pid:String} AND hour < {h:DateTime}
        ORDER BY hour DESC LIMIT 24
    """, parameters={"pid": parking_id, "h": hour})  # параметризованный SQL
    # Реализуй сам. Порядок строго как в FEATURE_COLUMNS — иначе модель получит перепутанные фичи
    # и молча выдаст мусор (никакой ошибки не будет, просто плохие прогнозы).

    # 1. hour_sin / hour_cos / dow_sin / dow_cos — формулы те же, что в build_features().
    #    Вопрос к себе: чем `hour` из запроса отличается от `hour` в обучающей таблице?
    #    (подсказка: в инференсе это будущий час, у него ещё нет лагов — лаги берём из истории ниже).

    # 2. lag1 / lag24 — из `row` выше: lag_1h = последняя строка, lag_24h = 24-я с конца.
    #    Что вернуть, если истории меньше 24 часов? Выбор за тобой: 0 / среднее по паркингу /
    #    отказать в прогнозе. Обоснуй выбор в комментарии — это и есть ML-инженерия, а не код.

    # 3. temp_c / wind_ms / precip — погода. Её НЕТ в demand_hourly_agg, нужно дособрать:
    #    - определи city_zone паркинга (join с parkings_dim, как в aggregate_demand.py);
    #    - возьми из weather_events строку для этой зоны и ближайшего часа к `hour`.
    #      Подсказка по ClickHouse: ORDER BY abs(dateDiff('hour', ts, {h:DateTime})) LIMIT 1.

    # 4. parking_code — маппинг тот же, что при обучении (из bundle["parking_map"]).
    parking_code = parking_map.get(parking_id, -1)
    return [hour_sin, hour_cos, dow_sin, dow_cos, parking_code, temp_c, wind_ms, precip, lag1, lag24]
```
**Деплой inference:** отдельный Deployment, PVC `/models` shared с Airflow `publish_model`, `readinessProbe` на `/health`, ресурсы `256Mi` request.

Эндпоинт `GET /predict/demand?parking_id=...&hour_iso=...` — для диспетчеров и Backend proxy.

### Задание

1. Сгенерируй достаточно исторических данных для обучения: напиши скрипт, который "проигрывает" последние N дней синтетических заказов с разной погодой (используй реальный публичный weather API для конкретного города или просто синтетический генератор с сезонностью — дождь по вечерам, больше заказов еды в обед и т.д., чтобы модели было что находить).
2. Реализуй `train.py` как в примере, получи `baseline_mae` и `xgb_mae`, сравни их — XGBoost должен быть заметно лучше линейной модели, если в данных есть нелинейные паттерны (например, резкий скачок заказов в дождь).
3. Подключи `train_model`/`publish_model` таски из Airflow DAG (модуль 10) к реальному коду вместо заглушек.
4. Разверни inference-сервис (FastAPI) как отдельный Deployment в Kubernetes, подключи к нему `PersistentVolume`, смонтированный также в Airflow-под, где происходит `publish_model` (общий `/models`).
5. Добавь эндпоинт в Backend API `GET /api/v1/parkings/{id}/demand-forecast`, который проксирует запрос к inference-сервису — замкни цикл "ML предсказание доступно клиенту/диспетчеру".
6. (Stretch) Подключи **MLflow** для трекинга экспериментов (`mlflow.log_metric("mae", ...)`, `mlflow.log_params(...)`) и Model Registry вместо ручного симлинка `CURRENT` — это то, что реально используется в индустрии вместо самодельного версионирования.

### Синтетический генератор данных для обучения (если мало реальных заказов)

`ml/scripts/generate_synthetic_history.py` — создай 30 дней почасовых строк в `demand_hourly_agg`:

- Базовый спрос: 5–15 заказов/час на паркинг.
- **Сезонность:** обед 12–14 (+40%), вечер 18–20 (+60%).
- **Погода:** `precipitation_mm > 2` → +25% заказов (люди не хотят выходить).
- **Ветер > 12 m/s:** −30% заказов и +5% `mission_failed` в `drone.events`.

Это даёт модели реальные паттерны для обучения до того, как накопится продакшен-трафик.

### ETA для клиента (вторая модель, **stretch** — не блокирует MVP)

При `POST /orders` до commit можешь вызывать inference:

```None
ETA_min = base_distance_eta
        + queue_penalty(pending_orders, free_drones)
        + weather_penalty(wind_ms)
```
`base_distance_eta = hypot(dropoff - parking) / avg_speed / 60` минут.

Покажи в ответе 202 поле `estimated_wait_minutes` — фронт выводит «~18 мин».

### Интеграция с Backend `GET /parkings/{id}/demand-forecast`

```go
func (h *ParkingHandler) DemandForecast(w http.ResponseWriter, r *http.Request) {  // прокси Backend → ML inference /predict/demand
    parkingID := r.PathValue("id")
    hour := r.URL.Query().Get("hour_iso")
    resp, err := h.mlClient.Get(r.Context(), "/predict/demand?parking_id="+parkingID+"&hour_iso="+hour)
    // проксируй JSON как есть
}
```
---

## Модуль 12. Frontend (React): личный кабинет клиента и дашборд диспетчера

### Теория

**После этого модуля ты сможешь:** пройти заказ в UI с карты до статуса `delivered`.

Раз проект в основном backend/data, фронт делаем **достаточным, но не избыточным** — двумя простыми экранами под две роли. Фронт **не дублирует** бизнес-логику (назначение дронов, списание стока, проверка ролей на сервере) — он только отображает данные из REST API, который ты уже построил в модулях 2–3. Полный список эндпоинтов — в [Приложении A](#приложение-a-полный-каталог-rest-api); контракт аутентификации — в [Модуле 2](#модуль-2-backend-api-go-аутентификация-и-пользователи).

#### SPA — Single Page Application

В Python ты мог привыкнуть к **серверному рендерингу**: Django/Flask отдаёт готовый HTML на каждый запрос. **SPA** работает иначе:

1. Сервер (Nginx в проде, Vite dev-сервер локально) отдаёт **один** `index.html` + статические JS/CSS-бандлы.
2. React «оживает» в браузере и **сам** переключает экраны через `react-router-dom` — без полной перезагрузки страницы.
3. Данные приходят **асинхронно** через `fetch` к `/api/v1/...` (тот же backend из модуля 2).

Для нашего курса SPA — правильный выбор: два независимых UI-флоу (клиент и диспетчер), общий auth-слой, поллинг статуса заказа.

#### Ментальная модель React: рендер, хуки, где что хранить

Если ты пришёл из Django-шаблонов или FastAPI + Jinja, React сначала кажется «магией DOM». На самом деле цикл простой:

```
props/state меняются → React вызывает функцию-компонент → получает JSX → reconciler сравнивает с прошлым деревом → обновляет только изменившиеся узлы DOM
```

**Правила хуков** (нарушишь — получишь тихие баги или crash в dev):

| Правило | Смысл | Типичная ошибка в курсе |
|---|---|---|
| Вызывай хуки только на верхнем уровне | не внутри `if`, цикла, вложенной функции | `if (role) useQuery(...)` — сломает порядок хуков |
| Только в React-функциях | не в обычных `utils.ts` | `useState` внутри `api()` |
| Имена с `use` | кастомные хуки тоже подчиняются правилам | `useOrderStatus` вызывает `useQuery` — ок |

**Когда `useState`, когда TanStack Query, когда Context:**

| Инструмент | Что хранит | Примеры в drone-delivery |
|---|---|---|
| **`useState` / `useReducer`** | локальный UI state, живёт только в этом компоненте | выбранный паркинг, координаты dropoff, «режим регистрации» на форме |
| **TanStack Query** | server state — данные, которыми владеет backend | паркинги, продукты, статус заказа, список дронов |
| **Context (`AuthProvider`)** | глобальный UI/auth state, нужный многим страницам без prop drilling | `user`, `isAuthenticated`, `login()`, `logout()` |

Золотое правило: **не клади в Context то, что приходит с API и должно кэшироваться** — для этого Query. Context для «кто залогинен» и колбэков auth; Query для «какие паркинги на экране».

#### Дизайн компонентов: Page → секции, loading / error / empty

Каждый экран курса — **страница** (`pages/`), которая собирает **секции** из `components/`. Страница не рисует 400 строк JSX — она оркестрирует данные и раскладку.

```
CatalogPage
├── PageHeader          (заголовок + logout)
├── ParkingPicker       (useQuery parkings)
├── ProductGrid         (useQuery products, enabled: !!parkingId)
└── DropoffMapSection   (локальный useState dropoff + DroneMap)
```

**Паттерн трёх состояний** — обязателен для каждого `useQuery` на странице:

```tsx
const { data, isLoading, isError, error } = useQuery({ queryKey: ["parkings"], ... });

if (isLoading) return <Spinner aria-label="Загрузка паркингов" />;
if (isError) return <ErrorAlert message={getErrorMessage(error)} />;
if (!data?.length) return <EmptyState text="Паркингов пока нет" />;
return <ParkingList items={data} />;
```

Порядок важен: сначала loading, потом error, потом empty, потом контент. Для **мутаций** (`useMutation`) — отдельные флаги: `isPending` на кнопке submit, `isError` под формой.

#### Vite — dev-сервер и сборка в статику

**Vite** — современный инструмент для React-проектов. `npm run dev` — HMR на `:5173`; `npm run build` — `dist/` для Nginx (модуль 8). В `vite.config.ts` правило `proxy: { "/api": "http://localhost:8080" }` убирает CORS в dev; в prod тот же эффект даёт `nginx.conf`: `location /api/ { proxy_pass http://backend:8080; }`.

#### Auth flow: от формы логина до защищённого маршрута

Аутентификация на фронте — зеркало [Модуля 2](#модуль-2-backend-api-go-аутентификация-и-пользователи):

```
1. LoginPage: POST /api/v1/auth/login {email, password} → 200 {access_token, refresh_token}
2. setAccessToken(access_token) — в памяти вкладки; refresh → httpOnly cookie или localStorage
3. Любой запрос: api("/parkings") добавляет Authorization: Bearer <access>
4. Backend 401 → refreshTokens() → POST /auth/refresh → retry исходного запроса
5. Refresh тоже 401 → setAccessToken(null) → redirect /login
```

**JWT payload** содержит `user_id` и `role`. На фронте payload можно декодировать **без проверки подписи** — только чтобы показать/скрыть UI (`/dispatcher` для `dispatcher_admin`). **Настоящая** авторизация всегда на backend.

**Восстановление сессии после F5:** при старте вызови `refreshTokens()` или `GET /users/me` — и покажи спиннер, пока не ясно, залогинен ли пользователь.

**Гонка при параллельных 401:** пять `useQuery` одновременно получили 401 — нужен **один** in-flight Promise на refresh, остальные ждут его результат.

#### TanStack Query — серверное состояние без боли

- **UI state** — форма, модал, выбранный паркинг → `useState`.
- **Server state** — паркинги, заказ, дроны → TanStack Query (кэш, поллинг, дедупликация).

| Концепция | Что делает | Пример в курсе |
|---|---|---|
| `queryKey` | идентификатор кэша | `["order", orderId]` |
| `refetchInterval` | поллинг | статус заказа: 2000 ms, пока не `delivered` |
| `enabled` | не запускать без `parkingId` | продукты после выбора паркинга |

Почему не `useEffect` + `setInterval`? Нет дедупликации, нет отмены при unmount, сложно синхронизировать loading/error и 401-refresh. `QueryClientProvider` в `main.tsx` — один клиент на всё приложение.

#### `useMutation` — логин, регистрация, создание заказа

**Чтение** — `useQuery` (GET, кэш, поллинг). **Изменение** на сервере — `useMutation` (POST). Не вызывай `createOrder` напрямую из `onClick` без мутации: потеряешь `isPending` и централизованную обработку ошибок.

| Действие | Метод | Хук | После успеха |
|---|---|---|---|
| Вход | `POST /auth/login` | `useLoginMutation` | `setAccessToken`, `setUser`, `navigate("/catalog")` |
| Регистрация | `POST /auth/register` | `useRegisterMutation` | то же или auto-login |
| Создать заказ | `POST /orders` | `useCreateOrderMutation` | `navigate("/orders/" + order_id)` |

```tsx

import { useMutation } from "@tanstack/react-query";
import { createOrder } from "../api/orders";

export function useCreateOrderMutation() {
  return useMutation({  // POST/PUT: loading/error через mutation state
    mutationFn: (vars: { productId: string; dropoffX: number; dropoffY: number }) =>
      createOrder(vars.productId, vars.dropoffX, vars.dropoffY),
  });
}


const createOrderMut = useCreateOrderMutation();
<button
  disabled={!dropoff || createOrderMut.isPending}
  onClick={() => createOrderMut.mutate(
    { productId, dropoffX: dropoff.x, dropoffY: dropoff.y },
    { onSuccess: (res) => navigate(`/orders/${res.order_id}`) },
  )}
>
  {createOrderMut.isPending ? "Оформляем…" : "Заказать"}
</button>
{createOrderMut.isError && <ErrorAlert message={getErrorMessage(createOrderMut.error)} />}
```

#### Поллинг vs WebSocket: почему MVP на poll

| Критерий | HTTP poll (`refetchInterval`) | WebSocket / SSE |
|---|---|---|
| Сложность фронта | низкая — тот же `api()` + Query | отдельный клиент, reconnect, heartbeat |
| Сложность backend | `GET` уже есть | новый endpoint, auth на WS |
| Источник правды для UI | **Postgres** через REST | нужен отдельный push-слой |
| Задержка | 1–3 с (интервал poll) | субсекундная |

**Почему не Kafka → браузер:** Kafka — внутренняя шина (модуль 4). Браузер не consumer group. Статус заказа для клиента читается из **Postgres** (`GET /orders/{id}`), куда Backend пишет после consume `order-status.v1`. Поллинг REST = «спроси OLTP, что сейчас в строке заказа». WebSocket имел бы смысл для push-потока событий — для MVP это лишний контур (см. также [Модуль 14 → Real-time](#модуль-14-roadmap-расширений) как stretch).

#### Роли: `customer` vs `dispatcher_admin`

| Роль | Маршруты | API |
|---|---|---|
| `customer` | `/catalog`, `/orders/:id` | Catalog + Orders |
| `dispatcher_admin` | `/dispatcher` | Admin: `/admin/drones`, `/admin/orders/active` |

`RequireAuth` проверяет токен; для `/dispatcher` — `role === "dispatcher_admin" || role === "admin"`.

#### `AuthProvider` + `useAuth` — глобальная сессия без Redux

Токен в `api/client.ts` — низкий уровень (заголовки). **UI-слой** сессии — React Context:

```tsx

type AuthState = {
  user: { id: string; email: string; role: string } | null;
  isBootstrapping: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
};

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthState["user"]>(null);
  const [isBootstrapping, setBootstrapping] = useState(true);  // локальный UI state (форма, модалка)
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  useEffect(() => {  // side effect; deps [] — только при mount
    refreshTokens()
      .then((ok) => (ok ? fetchMe().then(setUser) : setUser(null)))
      .finally(() => setBootstrapping(false));
  }, []);

  const login = async (email: string, password: string) => {
    const tokens = await apiLogin(email, password);
    setAccessToken(tokens.access_token);
    setUser(await fetchMe());
  };

  const logout = async () => {
    await apiLogout();
    setAccessToken(null);
    setUser(null);
    queryClient.clear();  // сброс кэша Query при logout — не показывать чужие данные
    navigate("/login");
  };

  return (
    <AuthContext.Provider value={{ user, isBootstrapping, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {  // хук читает AuthContext; вне Provider — throw
  const ctx = useContext(AuthContext);  // чтение сессии из Context без prop drilling
  if (!ctx) throw new Error("useAuth вне AuthProvider");
  return ctx;
}
```

**Почему `logout` обязан вызывать `queryClient.clear()`:** Query кэширует `GET /orders/{id}`, `/admin/drones`. После выхода другой пользователь не должен увидеть чужие данные из кэша.

Оборачивай в `main.tsx`: `QueryClientProvider` → `AuthProvider` → `BrowserRouter` → `App`.

#### Парсинг `ApiError` — единый формат из [Модуля 0](#единый-формат-ошибок-rest-api-используй-во-всех-модулях)

Backend **всегда** отдаёт `{ "error": { "code", "message", "details" } }`. Фронт не парсит свободный текст.

```typescript

export class ApiError extends Error {  // типизированная ошибка REST: code + message из модуля 0
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly details: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ApiError";  // имя класса для instanceof и логов
  }
}

export async function parseApiError(res: Response): Promise<ApiError> {  // разбирает тело { error: { code, message, details } }
  let body: { error?: { code?: string; message?: string; details?: Record<string, unknown> } } = {};
  try { body = await res.json(); } catch { /* не JSON */ }
  return new ApiError(
    res.status,
    body.error?.code ?? "unknown",
    body.error?.message ?? res.statusText,
    body.error?.details ?? {},
  );
}

export function getErrorMessage(err: unknown): string {  // маппинг code → текст для UI (out_of_stock, conflict…)
  if (err instanceof ApiError) {  // ветка для типизированных ошибок API
    if (err.code === "out_of_stock") return "Товар закончился на этом паркинге";
    if (err.code === "conflict") return "Этот email уже зарегистрирован";
    return err.message;
  }
  if (err instanceof Error) return err.message;
  return "Неизвестная ошибка";
}
```

В `api()` — `if (!res.ok) throw await parseApiError(res)`.

#### Error Boundary — когда Query не спасает

`isError` в `useQuery` ловит **ошибки fetch**. **Error Boundary** ловит **ошибки рендера** — `undefined.map`, битый JSON, throw внутри компонента.

```tsx

class ErrorBoundary extends React.Component<{ children: React.ReactNode }, { hasError: boolean }> {
  state = { hasError: false };
  static getDerivedStateFromError() { return { hasError: true }; }
  render() {
    if (this.state.hasError) {
      return <div role="alert">Что-то пошло не так. Обновите страницу.</div>;
    }
    return this.props.children;
  }
}
```

Оберни `App` или `DispatcherDashboard`. Не заменяет обработку API-ошибок — дополняет.

#### Доступность (a11y) — минимум для сдачи модуля

| Область | Что сделать | Пример |
|---|---|---|
| Формы | `<label htmlFor>` или `aria-label` | label + id на email/password |
| Ошибки | `role="alert"` или `aria-live="polite"` | под формой логина |
| Загрузка | не молчаливый спиннер | `aria-busy="true"` + `aria-label` |
| Статус заказа | live region при смене enum | `aria-live="polite"` на бейдже |
| Таблица диспетчера | семантика `<table>` | `<thead>`, `<th scope="col">` |
| Фокус | видимый `:focus-visible` | `focus-visible:ring-2` в Tailwind |

Проверка: Tab по `/login` и `/catalog` без мыши; Lighthouse → Accessibility.

#### Два пользовательских флоу

**Клиент:** `/login` → `/catalog` → выбор товара + dropoff → `POST /orders` (202) → `/orders/:id` → поллинг до terminal status.

**Диспетчер:** SVG-карта (`GET /admin/drones`) + таблица (`GET /admin/orders/active`) + опционально Grafana iframe (модуль 9).

#### Технологический стек (кратко)

React 18 + TypeScript + Vite + Tailwind. `react-router-dom` — маршрутизация. `TanStack Query` — API/поллинг/кэш. **Без Redux.**

### Пример

Bootstrap (`frontend/src/main.tsx`):

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import App from "./App";
import "./index.css";

const qc = new QueryClient();
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={qc}>  // провайдер server-state: кэш GET-запросов
      <AuthProvider>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  </React.StrictMode>,
);
```

`vite.config.ts`:

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": "http://localhost:8080" },
  },
});
```

`frontend/Dockerfile` + nginx:

```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN corepack enable && pnpm install --frozen-lockfile
COPY . .
RUN pnpm build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
```

`nginx.conf`: `location /api/ { proxy_pass http://backend:8080; }` для prod в K8s.

Поллинг статуса заказа через TanStack Query:

```tsx
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";

function useOrderStatus(orderId: string) {  // кастомный хук: инкапсулирует useQuery для заказа
  return useQuery({  // TanStack Query: кэш по queryKey + фоновый refetch
    queryKey: ["order", orderId],
    queryFn: () => api<{ id: string; status: string }>(`/orders/${orderId}`),
    refetchInterval: (query) =>  // поллинг: остановить при terminal status (delivered/failed)
      query.state.data?.status === "delivered" || query.state.data?.status === "failed"
        ? false
        : 2000,
  });
}
```

Простая визуализация дронов на карте (SVG):

```tsx
function DroneMap({ drones, parkings }: { drones: DroneDto[]; parkings: ParkingDto[] }) {
  return (
    <svg viewBox="0 0 100 100" className="w-full h-full bg-slate-900 rounded-xl" role="img" aria-label="Карта дронов и паркингов">
      {parkings.map((p) => (
        <rect key={p.id} x={p.pos_x - 1.5} y={p.pos_y - 1.5} width={3} height={3} fill="#64748b" />
      ))}
      {drones.map((d) => (
        <circle
          key={d.id}
          cx={d.pos_x}
          cy={d.pos_y}
          r={1.2}
          fill={d.status === "flying_to_dropoff" ? "#22c55e" : "#38bdf8"}
        />
      ))}
    </svg>
  );
}
```

### Задание

1. Собери React-проект (Vite + TypeScript + Tailwind), настрой прокси на backend в dev-режиме (`vite.config.ts` → `server.proxy["/api"]`).
2. Реализуй `AuthProvider` + `useAuth`, форму логина/регистрации через `useMutation`, хранение access-токена в памяти + refresh.
3. Реализуй экран «каталог товаров по паркингам» → «создать заказ» (`useCreateOrderMutation`) → «статус заказа» (поллинг).
4. Реализуй дашборд диспетчера: карта + **семантическая** таблица активных заказов.
5. Собери фронт в статический билд, задеплой как Nginx-контейнер (модуль 8).
6. (Опционально) Встрой Grafana iframe для графиков из модуля 9.

### Структура React-проекта

```
frontend/
├── src/
│   ├── api/
│   ├── auth/
│   ├── components/
│   ├── pages/
│   │   ├── LoginPage.tsx
│   │   ├── CatalogPage.tsx
│   │   ├── OrderTrackingPage.tsx
│   │   └── DispatcherDashboard.tsx
│   ├── hooks/
│   ├── App.tsx
│   └── main.tsx
├── vite.config.ts
└── Dockerfile
```

### Маршруты (`react-router-dom`)

| Path | Страница | Роль |
|---|---|---|
| `/login` | LoginPage | все |
| `/catalog` | CatalogPage | customer |
| `/orders/:id` | OrderTrackingPage | customer |
| `/dispatcher` | DispatcherDashboard | dispatcher_admin |

### API client с auto-refresh (`src/api/client.ts`)

```typescript
import { parseApiError } from "./errors";

let accessToken: string | null = null;

export function setAccessToken(t: string | null) { accessToken = t; }
export function getAccessToken() { return accessToken; }

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json");
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);

  let res = await fetch(`/api/v1${path}`, { ...init, headers });
  if (res.status === 401) {
    const refreshed = await refreshTokens();
    if (refreshed) {
      headers.set("Authorization", `Bearer ${accessToken}`);
      res = await fetch(`/api/v1${path}`, { ...init, headers });
    }
  }
  if (!res.ok) throw await parseApiError(res);  // бросаем ApiError вместо сырого текста ответа
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}
```

### Создание заказа (customer flow)

Низкий уровень — `api/orders.ts`; на странице — `useCreateOrderMutation`.

```typescript
export async function createOrder(productId: string, dropoffX: number, dropoffY: number) {
  return api<{ order_id: string; status: string }>("/orders", {
    method: "POST",
    body: JSON.stringify({
      product_id: productId,
      dropoff_x: dropoffX,
      dropoff_y: dropoffY,
      idempotency_key: crypto.randomUUID(),
    }),
  });
}
```

### Что спроектировать сам (каркасы — думай, не копируй)

#### `refreshTokens()` — продление сессии

```typescript
export async function refreshTokens(): Promise<boolean> {




}
```

#### `App.tsx` — роутинг и защита маршрутов

`RequireAuth` читает `useAuth()`: пока `isBootstrapping` — спиннер; если `!user` — `<Navigate to="/login" />`; если нужна роль — проверка `user.role`.

```tsx
export default function App() {
  return (
    <ErrorBoundary>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/catalog" element={<RequireAuth><CatalogPage /></RequireAuth>} />
        <Route path="/orders/:id" element={<RequireAuth><OrderTrackingPage /></RequireAuth>} />
        <Route path="/dispatcher" element={<RequireAuth role="dispatcher_admin"><DispatcherDashboard /></RequireAuth>} />
        <Route path="*" element={<Navigate to="/catalog" />} />
      </Routes>
    </ErrorBoundary>
  );
}
```

#### Формы логина/регистрации (`LoginPage.tsx`)

1. Поля `email`, `password` + `full_name` для регистрации.
2. Submit — `useLoginMutation` / `useRegisterMutation` (внутри `api()`).
3. Успех → `useAuth().login` или `navigate("/catalog")`.
4. Ошибки — `getErrorMessage(mutation.error)` в блоке с `role="alert"`; при `code === "conflict"` — текст про занятый email.

#### `CatalogPage` — каталог товаров по паркингам

1. `useQuery(["parkings"])` с паттерном loading/error/empty.
2. `useQuery(["products", parkingId], { enabled: !!parkingId })`.
3. `useCreateOrderMutation` → `navigate("/orders/" + order_id)`.
4. `out_of_stock` — лови `ApiError` с `code === "out_of_stock"`.

### Чеклист «понял теорию»

Перед чекпоинтом фронтенда отметь для себя:

- [ ] Могу объяснить цикл рендера React и почему хуки нельзя вызывать в `if`.
- [ ] Разделяю **UI state** (`useState`), **server state** (Query) и **auth** (Context).
- [ ] Каждая страница с `useQuery` имеет ветки loading / error / empty.
- [ ] POST-действия (login, register, create order) идут через `useMutation`.
- [ ] `api()` бросает `ApiError`; UI показывает `error.message` / маппинг по `error.code` из [модуля 0](#единый-формат-ошибок-rest-api-используй-во-всех-модулях).
- [ ] Знаю разницу между ошибкой API (`isError` в Query) и падением рендера (Error Boundary).
- [ ] Понимаю, почему статус заказа поллится из **Postgres через REST**, а не из Kafka/WebSocket.
- [ ] `AuthProvider` + `useAuth`; при `logout` вызываю `queryClient.clear()`.
- [ ] Формы с `<label>`, ошибки с `role="alert"`, таблица диспетчера — настоящий `<table>`.

### Чекпоинт фронтенда

1. Логин → редирект на `/catalog`.
2. Выбор товара → клик по карте (dropoff) → заказ создан → редирект на `/orders/:id`.
3. Статус меняется на глазах: `created` → `assigned` → `delivered` (поллинг 2s).
4. `/dispatcher` показывает дроны на SVG-карте.
5. Logout → кэш Query пуст, повторный вход не показывает чужие данные.

### Частые ошибки

| Симптом | Причина |
|---|---|
| CORS / 404 на `/api` | нет proxy в vite dev |
| Статус не обновляется | enum на фронте не совпадает с backend |
| 401 после refresh | refresh token не в cookie / не вызывается `refreshTokens` |
| Пустая карта | масштаб `viewBox` не совпадает с `pos_x/pos_y` |
| После logout видны чужие заказы | не вызван `queryClient.clear()` |
| Ошибка API как сырой JSON | не используешь `parseApiError` / `getErrorMessage` |
| Crash всей страницы | нет Error Boundary |

---
## Модуль 13. Observability: Prometheus, Grafana, трейсинг

### Теория

**После этого модуля ты сможешь:** открыть Grafana и увидеть consumer lag, RPS и число дронов.

С таким количеством сервисов без observability ты будешь отлаживаться «по логам в 6 терминалах» — это не масштабируется. **Мониторинг** отвечает на вопрос «что-то сломалось?» (алерт, красная панель). **Observability** — на «почему сломалось и где именно?» (можно задать новый вопрос по данным, которые ты ещё не предвидел). Для drone-delivery это критично: заказ проходит Backend → Kafka → Dispatcher → gRPC → Drone, и без сквозной картины ты будешь гадать, на каком звене застрял `order_id`.

#### Три столпа observability

| Столп | Что хранит | Когда смотреть | Инструмент в курсе |
|---|---|---|---|
| **Метрики** | Числа во времени (RPS, lag, queue size) | Алерты, тренды, capacity planning | Prometheus + Grafana |
| **Логи** | Текстовые события с контекстом (`order_id`, ошибка) | Разбор конкретного инцидента | `slog` (Go), `logging` / `structlog` (Python) |
| **Трейсы** | Дерево span'ов одного запроса через сервисы | Латентность по звеньям, «где потеряли 800ms» | OpenTelemetry → Jaeger/Tempo |

Три столпа **дополняют**, а не заменяют друг друга:

- **Метрики (Prometheus)** — агрегированные числа с низкой кардинальностью. Каждый Go-сервис экспонирует `GET /metrics` (`github.com/prometheus/client_golang`); FastAPI/ML — `prometheus_client` (см. «Пример»). Типичные метрики курса: RPS backend, p95 латентность хендлеров, `dispatcher_pending_queue_size`, `dispatcher_connected_drones`, `orders_assigned_total`, consumer lag по `orders.v1`. Метрики — основа **алертов** и **SLO** («lag > 1000 сообщений 5 минут»).
- **Логи** — структурированные (JSON), не `printf` в stdout. В Go — `slog` (стандартная библиотека с 1.21+); в Python — `logging` с `extra={...}` или `structlog`. Обязательные поля для склейки: `order_id`, `drone_id`, **`trace_id`**, `service`. Тогда в Loki/ELK (или просто `kubectl logs | jq`) можно отфильтровать весь путь одного заказа. Логи — для **деталей** («почему assign failed: drone X battery 12%»), не для графиков RPS.
- **Трейсинг (OpenTelemetry + Jaeger/Tempo)** — один `trace_id` на сквозной запрос. `POST /api/v1/orders` → publish в Kafka → consume в Dispatcher → gRPC к дрону — в Jaeger UI это один waterfall. `trace_id` прокидывается через HTTP-заголовок (`traceparent`), Kafka headers и gRPC metadata. Связь с разделом «Перед началом»: `context.WithValue` для `trace_id` — тот же паттерн, что для `user_id` после JWT.

#### RED и USE — что именно мерить

Два практических чеклиста, чтобы не собирать «метрики ради метрик»:

**RED** — для **request-driven** сервисов (Backend API, FastAPI `/predict`, gRPC Dispatcher):

| Буква | Метрика | Пример PromQL / имя |
|---|---|---|
| **R**ate | Запросов в секунду | `rate(http_requests_total[5m])` |
| **E**rrors | Доля ошибок | `rate(http_requests_total{status=~"5.."}[5m]) / rate(...)` |
| **D**uration | Латентность (p50/p95/p99) | histogram `http_request_duration_seconds` |

**USE** — для **ресурсов** (Kafka, Postgres, CPU пода, сеть):

| Буква | Метрика | Пример в drone-delivery |
|---|---|---|
| **U**tilization | % занятости | CPU пода (`container_cpu_usage_seconds_total`), disk I/O |
| **S**aturation | Очередь / ожидание | **consumer lag** Kafka, `dispatcher_pending_queue_size`, connection pool wait |
| **E**rrors | Ошибки ресурса | Kafka ISR shrink, Postgres `too many connections`, gRPC `UNAVAILABLE` |

Для Dispatcher главный сигнал saturation — **consumer lag** по `orders.v1`: если Dispatcher не успевает обрабатывать быстрее, чем приходят заказы, lag растёт. Это сигнал «нужно больше реплик» (с оговоркой [модуля 8](#модуль-8-kubernetes-деплой-всей-системы-в-kind): in-memory реестр не шарится — сначала Redis, потом HPA) или «есть баг с блокировкой». Strimzi экспортирует метрики Kafka в Prometheus через JMX Exporter (`metricsConfig`) — включи сразу.

Карта RED/USE по сервисам курса:

| Сервис | RED | USE |
|---|---|---|
| Backend | RPS `/api/v1/orders`, 5xx, p95 latency | Postgres pool, Redis rate-limit rejects |
| Dispatcher | gRPC stream errors, assign latency | pending queue, connected drones, **Kafka lag** |
| Drone sim | telemetry tick rate | battery drain anomalies |
| Kafka (Strimzi) | — | lag per group, under-replicated partitions |
| ML FastAPI | `/predict` RPS, 5xx | inference duration, model load errors |

#### SLI, SLO и error budget

**SLI (Service Level Indicator)** — измеримый показатель качества сервиса. **SLO (Service Level Objective)** — целевое значение SLI за период. **Error budget** — сколько «плохих» событий допустимо, пока SLO ещё выполняется.

Формула error budget: если SLO = 99.5% успешных запросов за 30 дней, budget = 0.5% = ~3.6 часа downtime или эквивалент в ошибках. Пока budget есть — можно рисковать (деплой, рефакторинг). Budget исчерпан — стоп фичам, фокус на стабильности.

Примеры SLI/SLO для drone-delivery:

| Сервис | SLI | SLO (учебный) | PromQL для SLI |
|---|---|---|---|
| Backend | Доля успешных `POST /api/v1/orders` (не 5xx) | ≥ 99.5% за 30 дней | `sum(rate(http_requests_total{handler="/api/v1/orders",status!~"5.."}[5m])) / sum(rate(http_requests_total{handler="/api/v1/orders"}[5m]))` |
| Backend | p95 латентность создания заказа | ≤ 500 ms | `histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket{handler="/api/v1/orders"}[5m])) by (le))` |
| Dispatcher | Время от consume до assign | p95 ≤ 2 s | histogram `dispatcher_assign_duration_seconds` |
| Dispatcher | Consumer lag `orders.v1` | < 500 сообщений 95% времени | `kafka_consumergroup_lag{topic="orders.v1",consumergroup="dispatcher"}` |
| Fleet | Дроны на gRPC stream | ≥ 1 connected при работающем симуляторе | `dispatcher_connected_drones` |

SLO — не «алерт на любую ошибку». Алерт срабатывает, когда **сжигается error budget быстрее нормы** (burn rate), а не когда один запрос вернул 500. Для учебного проекта достаточно простых пороговых правил; в проде смотрят multi-window burn rate alerts.

#### Prometheus: pull-модель и типы метрик

Prometheus **сам забирает** (scrape) метрики с `/metrics` каждые N секунд — сервис не пушит. В Kubernetes это делает **Prometheus Operator** через CRD `ServiceMonitor`: он находит Pod'ы по label'ам и скрейпит порт `metrics` (см. «Пример»). Это стыкуется с **[модулем 8](#модуль-8-kubernetes-деплой-всей-системы-в-kind)**: те же `Deployment`/`Service` в namespace `drone-delivery`, отдельный порт или path `/metrics` на существующем HTTP-порту.

Три типа метрик, которые ты реально используешь:

| Тип | Смысл | Пример | Ошибка новичка |
|---|---|---|---|
| **Counter** | Монотонно растёт (сброс только при рестарте) | `orders_assigned_total` | Использовать для «текущего размера очереди» |
| **Gauge** | Текущее значение (вверх-вниз) | `dispatcher_pending_queue_size`, `connected_drones` | Забыть обновлять при dequeue |
| **Histogram** | Распределение (латентность) | `http_request_duration_seconds` | Класть `order_id` в label → cardinality explosion |

**Cardinality** — главный враг Prometheus: каждая уникальная комбинация label'ов = отдельный time series. `order_id` в label при тысячах заказов убьёт Prometheus. Label'и — для **групп** (`parking_id`, `status`, `handler`), не для ID сущностей. Детали заказа — в логи и трейсы.

#### Histogram и суффикс `_bucket`

Histogram в Prometheus — не одно число, а **набор счётчиков по корзинам (buckets)**. При записи наблюдения `0.35` секунды Prometheus инкрементирует все bucket'ы, где `le` (less or equal) ≥ 0.35.

Экспорт выглядит так:

```
http_request_duration_seconds_bucket{handler="/api/v1/orders",le="0.1"} 42
http_request_duration_seconds_bucket{handler="/api/v1/orders",le="0.25"} 98
http_request_duration_seconds_bucket{handler="/api/v1/orders",le="0.5"}  150
http_request_duration_seconds_bucket{handler="/api/v1/orders",le="1"}    155
http_request_duration_seconds_bucket{handler="/api/v1/orders",le="+Inf"} 155
http_request_duration_seconds_sum   38.2
http_request_duration_seconds_count 155
```

- **`_bucket{le="..."}`** — сколько запросов уложилось в этот порог (кумулятивно).
- **`_sum`** — сумма всех наблюдений (для среднего: `sum / count`).
- **`_count`** — количество наблюдений.

**`histogram_quantile`** читает именно `_bucket`, не `_sum`. Поэтому p95:

```promql
histogram_quantile(0.95,
  sum(rate(http_request_duration_seconds_bucket[5m])) by (le, handler)
)
```

**Рекомендации по bucket'ам** для drone-delivery:

| Метрика | Рекомендуемые buckets (секунды) | Почему |
|---|---|---|
| HTTP API (`/api/v1/orders`) | `0.05, 0.1, 0.25, 0.5, 1, 2.5, 5` | Большинство запросов < 500 ms; хвост до 5 s |
| Dispatcher assign | `0.1, 0.5, 1, 2, 5, 10` | Kafka consume + gRPC round-trip |
| ML `/predict` | `0.01, 0.05, 0.1, 0.25, 0.5, 1` | inference обычно < 100 ms |

В Go задавай buckets явно при создании Histogram — дефолтные `(0.005, 0.01, …, 10)` заточены под секунды HTTP и могут быть слишком мелкими для assign-latency. Слишком много bucket'ов = больше time series, но для 5–7 порогов это нормально.

Базовый PromQL (достаточно для чекпоинта модуля):

```promql
dispatcher_connected_drones # gauge: сколько дронов на gRPC stream прямо сейчас
rate(dispatcher_orders_assigned_total[5m])
histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))
kafka_consumergroup_lag{topic="orders.v1"} # PromQL: отставание consumer group от head топика
```

#### Grafana: визуализация и алерты

**Grafana** — UI поверх Prometheus (и ClickHouse из [модуля 9](#модуль-9-clickhouse-аналитическое-хранилище-событий)). Datasource → PromQL-запросы → панели. В **[модуле 12](#модуль-12-frontend-react-личный-кабинет-клиента-и-дашборд-диспетчера)** ты уже можешь эмбедить Grafana вместо самописных графиков — тот же подход в проде.

Минимальный дашборд drone-delivery (задание модуля):

1. **Overview** — RPS backend, error rate, p95 latency.
2. **Kafka** — consumer lag `orders.v1`, messages in/sec.
3. **Fleet** — дроны по статусам (`connected_drones`, телеметрия из ClickHouse).
4. **Saturation** — `dispatcher_pending_queue_size`, CPU/memory подов (`container_*` метрики kube-prometheus).
5. **SLO** — error rate vs budget, p95 vs порог 500 ms (панель «зелёный/жёлтый/красный»).

`kube-prometheus-stack` (Helm) поднимает Prometheus + Grafana + Alertmanager одним чартом. Правила алертов — CRD `PrometheusRule`; Alertmanager маршрутизирует уведомления (Slack/email/PagerDuty).

#### Дизайн алертов и борьба с alert fatigue

**Хороший алерт** — симптом **пользовательской боли**, actionable, с понятным runbook. **Плохой алерт** — шум, который учат игнорировать.

Принципы:

| Принцип | Плохо | Хорошо (drone-delivery) |
|---|---|---|
| **Симптом, не причина** | `CPU > 80%` (может быть нормой) | `consumer lag > 500` 10 мин + `pending_queue` растёт |
| **For / duration** | firing через 10 секунд | `for: 5m` или `10m` — отсечь кратковременные всплески |
| **Severity** | всё `critical` | `warning` = деградация, `critical` = заказы не назначаются |
| **Runbook** | «посмотри логи» | ссылка на шаги: Grafana → lag panel → dispatcher logs → trace |
| **Один инцидент — один алерт** | 5 правил на одну проблему | группировка в Alertmanager (`route.group_by`) |

**Alert fatigue** — когда on-call отключает уведомления, потому что 90% алертов ложные или дублируют друг друга. Признаки: алерт firing каждую ночь «сам проходит», никто не открывает runbook, в Slack 50 сообщений за час. Лечение: удалить бесполезные правила, поднять пороги, добавить `for`, объединить коррелированные алерты, завести **silence** только на время работ (не навсегда).

Для курса: два `PrometheusRule` с аннотациями `summary`, `description`, `runbook` — обязательное задание (см. ниже).

#### OpenTelemetry: единый стандарт

**OpenTelemetry (OTel)** — vendor-neutral SDK для трейсов, метрик и логов. Вместо «Jaeger SDK в backend + другой в dispatcher» — один API, экспорт в Jaeger/Tempo/Prometheus через **OTLP** (OpenTelemetry Protocol).

Сквозной путь `POST /orders` в терминах OTel:

```
[Span: POST /api/v1/orders]     backend          kind=SERVER
    └── [Span: kafka.produce]       orders.v1    kind=PRODUCER
            └── [Span: kafka.consume]   dispatcher   kind=CONSUMER
                    └── [Span: grpc.AssignMission]  kind=CLIENT
```

#### Propagation: W3C `traceparent`

Стандарт **W3C Trace Context** — заголовок `traceparent`:

```
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
             │  │                                │                │
             │  trace-id (32 hex)                span-id (16 hex) flags
             version (00)
```

- **trace-id** — один на весь сквозной запрос (то же значение, что в логах `trace_id`).
- **span-id** — идентификатор текущего span'а; у каждого звена свой.
- **flags** — `01` = sampled (трейс записывается в бэкенд).

Дополнительно может идти `tracestate` (vendor-specific baggage) — в курсе не обязателен.

| Транспорт | Механизм | Что прокидывать |
|---|---|---|
| HTTP | заголовок `traceparent` (+ опционально `tracestate`) | OTel `propagation.TraceContext` |
| Kafka | headers сообщения (`traceparent` или OTel inject) | при consume — extract в child span |
| gRPC | metadata `traceparent` | `otelgrpc` interceptor |

Связь логов и трейсов: в каждой строке structured log поле `trace_id` = trace-id из `traceparent`. Тогда переход **лог → Jaeger**: скопировал `trace_id` из `kubectl logs` → Jaeger Search by Trace ID.

#### Span kinds и sampling

**Span kind** — роль span'а в распределённой системе:

| Kind | Где в drone-delivery | Смысл |
|---|---|---|
| **SERVER** | Backend `POST /orders`, gRPC server в Dispatcher | входящий запрос к сервису |
| **CLIENT** | Backend → Postgres, Dispatcher → gRPC drone | исходящий вызов |
| **PRODUCER** | publish в `orders.v1` | отправка в очередь (не ждёт ответа consumer) |
| **CONSUMER** | Dispatcher consume `orders.v1` | обработка сообщения из очереди |
| **INTERNAL** | локальная логика без I/O | подбор дрона по батарее |

Правильный kind помогает Jaeger/Tempo строить корректный waterfall и не путать «кто вызвал кого».

**Sampling** — не каждый запрос пишется в хранилище трейсов (дорого). Стратегии:

| Стратегия | Когда | Настройка |
|---|---|---|
| **AlwaysOn** | dev / учебный проект | `OTEL_TRACES_SAMPLER=always_on` |
| **ParentBased** | prod | если родительский span sampled — дети тоже |
| **TraceIdRatioBased** | высокий RPS | например 10%: `OTEL_TRACES_SAMPLER=traceidratio`, `OTEL_TRACES_SAMPLER_ARG=0.1` |
| **Error-biased** | прод с бюджетом | всегда сохранять трейсы с 5xx (через tail sampling в OTel Collector) |

Для курса: `always_on` в Kind достаточно. На staging — `traceidratio` 0.1, но **ошибки и медленные запросы** всё равно логируй с `trace_id` — логи не сэмплируются так агрессивно.

#### OTel Collector: pipeline

В проде SDK в подах шлёт OTLP в **OpenTelemetry Collector** — прокси, который принимает, обрабатывает и экспортирует данные. В Kind можно поднять Collector как Deployment в `monitoring`.

```
┌─────────────┐   OTLP gRPC/HTTP    ┌──────────────────────────────────────┐
│ Go Backend  │ ──────────────────► │         OTel Collector             │
│ Dispatcher  │                     │  receivers: [otlp]                   │
│ FastAPI ML  │                     │       ↓                              │
└─────────────┘                     │  processors: [batch, memory_limiter] │
                                    │       ↓                              │
                                    │  exporters:                          │
                                    │    traces  → jaeger / tempo          │
                                    │    metrics → prometheus (remote write)│
                                    │    logs    → loki (опционально)      │
                                    └──────────────────────────────────────┘
```

Зачем Collector, если можно слать напрямую в Jaeger:

- **Один endpoint** для всех сервисов (`otel-collector.monitoring:4317`).
- **Batch** — меньше сетевых вызовов.
- **Tail sampling** — решение «сохранить трейс» после завершения запроса (по latency/error).
- Смена бэкенда (Jaeger → Tempo) без передеплоя всех сервисов.

Переменные окружения для OTel — **[Приложение D](#приложение-d-переменные-окружения)** (`OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_SERVICE_NAME`). В K8s их добавляешь в `Deployment` рядом с остальными env из ConfigMap ([модуль 8](#модуль-8-kubernetes-деплой-всей-системы-в-kind)).

Для Python (FastAPI ML) — `opentelemetry-instrumentation-fastapi`; для Go — `go.opentelemetry.io/otel`. Полноценный OTel — **stretch**; обязательный минимум модуля — метрики + structured logs с `trace_id`.

#### Workflow разбора инцидента (5 шагов)

Когда пришёл алерт «KafkaConsumerLagHigh» или диспетчер жалуется «заказы висят» — не прыгай сразу в код. Пройди цепочку:

```
1. Alert (Alertmanager / Grafana)
        ↓  какой сервис? какой SLI нарушен? с какого времени?
2. Grafana dashboard
        ↓  lag растёт? pending_queue? connected_drones = 0? error rate?
3. Structured logs (kubectl logs | jq)
        ↓  фильтр по trace_id или order_id; ошибки assign, gRPC UNAVAILABLE
4. Trace (Jaeger / Tempo) — stretch, но идеал
        ↓  waterfall: где 90% времени? kafka.consume vs grpc.AssignMission
5. Гипотеза → фикс → verify метриками (lag падает, SLO зелёный)
```

Пример для «заказ created, но не assigned»:

1. **Alert**: `DispatcherKafkaLagHigh` firing 12 минут.
2. **Grafana**: lag `orders.v1` = 847, `dispatcher_connected_drones` = 0, pending_queue растёт.
3. **Logs**: `{"service":"dispatcher","msg":"grpc stream disconnected","drone_id":"d-1","trace_id":"4bf92f..."}`.
4. **Trace** (если есть): span `grpc.AssignMission` не создан — consumer ждёт дрона.
5. **Фикс**: перезапуск drone-sim / проверка gRPC порта; verify: `connected_drones >= 1`, lag → 0.

Запиши этот workflow в runbook к каждому `PrometheusRule` — это часть задания.

#### Связь с модулем 8 (Kubernetes)

Observability не живёт отдельно от деплоя:

- **Probes vs metrics**: `/healthz` ([модуль 8](#модуль-8-kubernetes-деплой-всей-системы-в-kind)) — для Kubernetes («жив ли под, готов ли принимать трафик»). `/metrics` — для Prometheus («как работает под под нагрузкой»). Не путай: readiness не заменяет consumer lag.
- **Service + ServiceMonitor**: Service с label `app: dispatcher` и портом `metrics` → ServiceMonitor selector находит endpoints → Prometheus scrape.
- **HPA и metrics-server** (модуль 8): HPA масштабирует по CPU; **бизнес-метрики** (lag, queue size) — через Prometheus Adapter или KEDA (вне scope курса, но знай разницу).
- **Namespace `drone-delivery`**: kube-prometheus-stack обычно в `monitoring`; ServiceMonitor в `drone-delivery` с `namespaceSelector` — cross-namespace scrape.

#### Python / FastAPI: что делать, если Go слабый

Go-код метрик и трейсинга в «Примере» — эталон для dispatcher/backend; для ML-сервиса твоя зона ответственности:

| Задача | Go (курс) | Python (ты) |
|---|---|---|
| `/metrics` | `promhttp.Handler()` | `prometheus_client` + `generate_latest()` |
| HTTP latency RED | `promhttp.InstrumentHandler` | middleware или `starlette-prometheus` |
| Structured logs + `trace_id` | `slog.JSONHandler` | `logging` + JSON formatter / `structlog` |
| Trace propagation | OTel Go SDK | `opentelemetry-instrumentation-fastapi` |
| Env OTel | — | `OTEL_*` из [Приложения D](#приложение-d-переменные-окружения) |

Смысл тот же: Counter для «сколько predict-запросов», Histogram для «сколько ms занял inference», **`trace_id` в каждой строке лога** при ошибке `build_features_for_request`.

### Пример

Экспозиция метрик в Go (Dispatcher) — используй **`promhttp`**, не пиши свой парсер Prometheus:

```bash

go get github.com/prometheus/client_golang
```

```go
import "github.com/prometheus/client_golang/prometheus/promhttp"

mux.Handle("/metrics", promhttp.Handler())
```

Счётчики, gauges и histogram с явными buckets:

```go
var (
    ordersAssignedTotal = prometheus.NewCounterVec(
        prometheus.CounterOpts{Name: "dispatcher_orders_assigned_total"},
        []string{"parking_id"},
    )
    pendingQueueSize = prometheus.NewGauge(
        prometheus.GaugeOpts{Name: "dispatcher_pending_queue_size"},
    )
    connectedDrones = prometheus.NewGauge(
        prometheus.GaugeOpts{Name: "dispatcher_connected_drones"},  // gauge: сколько дронов на gRPC stream прямо сейчас
    )
    assignDuration = prometheus.NewHistogramVec(
        prometheus.HistogramOpts{
            Name:    "dispatcher_assign_duration_seconds",
            Help:    "Time from Kafka consume to gRPC assign",
            Buckets: []float64{0.1, 0.5, 1, 2, 5, 10},
        },
        []string{"parking_id"},
    )
)

func init() {
    prometheus.MustRegister(ordersAssignedTotal, pendingQueueSize, connectedDrones, assignDuration)
}
```

Structured logs с `trace_id` (Go, `slog`):

```go
logger.InfoContext(ctx, "order assigned",
    slog.String("order_id", orderID),
    slog.String("drone_id", droneID),
    slog.String("trace_id", traceIDFromContext(ctx)),
    slog.String("service", "dispatcher"),
)
```

Для **FastAPI / ML inference** (`prometheus_client`):

```python
from prometheus_client import Counter, Histogram, generate_latest
from fastapi import FastAPI, Response

PREDICT_REQUESTS = Counter("ml_predict_requests_total", "predict calls", ["endpoint"])
PREDICT_DURATION = Histogram(
    "ml_predict_duration_seconds",
    "inference latency",
    ["endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0),
)
app = FastAPI()

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain; version=0.0.4")
```

`ServiceMonitor` для Prometheus Operator (нужен named port `metrics` в `Service` из [модуля 8](#модуль-8-kubernetes-деплой-всей-системы-в-kind)):

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor # CRD: как Prometheus находит Pod'ы для scrape
metadata:
  name: dispatcher
  namespace: drone-delivery
spec:
  selector:
    matchLabels: { app: dispatcher }
  endpoints:
    - port: metrics
      interval: 10s
      path: /metrics
```

Два `PrometheusRule` с runbook-аннотациями (положи в `monitoring/` или `k8s/`):

```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule # CRD Prometheus Operator — декларативные alert rules
metadata:
  name: drone-delivery-alerts
  namespace: monitoring
  labels:
    release: kube-prometheus-stack # label release должен совпасть с selector Operator
spec:
  groups:
    - name: dispatcher.rules
      rules:
        - alert: DispatcherKafkaLagHigh
          expr: |
            kafka_consumergroup_lag{topic="orders.v1", consumergroup="dispatcher"} > 500 # PromQL: отставание consumer group от head топика
          for: 10m
          labels:
            severity: warning
            service: dispatcher
          annotations:
            summary: "Consumer lag orders.v1 > 500 (10m)"
            description: |
              Dispatcher не успевает обрабатывать заказы. Lag={{ $value }}.
              Проверь connected_drones и pending_queue.
            runbook_url: "https://github.com/YOU/drone-delivery/wiki/runbook-lag"
            runbook: |
              1. Grafana → панель Kafka lag + Fleet (connected_drones).
              2. Если connected_drones=0 → kubectl logs deploy/drone-sim, deploy/dispatcher.
              3. jq по trace_id из лога ошибки assign.
              4. (stretch) Jaeger → trace_id → найти медленный span.
              5. После фикса: lag < 100, pending_queue падает.

        - alert: DispatcherNoConnectedDrones
          expr: dispatcher_connected_drones == 0 # gauge: сколько дронов на gRPC stream прямо сейчас
          for: 5m
          labels:
            severity: critical
            service: dispatcher
          annotations:
            summary: "Нет дронов на gRPC stream 5+ минут"
            description: |
              dispatcher_connected_drones=0 — новые заказы не назначаются. # gauge: сколько дронов на gRPC stream прямо сейчас
            runbook_url: "https://github.com/YOU/drone-delivery/wiki/runbook-no-drones"
            runbook: |
              1. kubectl get pods -n drone-delivery -l app=drone-sim
              2. kubectl logs deploy/dispatcher | jq 'select(.msg|contains("stream"))'
              3. Проверь gRPC порт Service drone-sim, сеть между подами.
              4. Перезапуск drone-sim; verify: dispatcher_connected_drones >= 1. # gauge: сколько дронов на gRPC stream прямо сейчас
```

OTel Collector (минимальный `config.yaml` для Kind):

```yaml
receivers:
  otlp:
    protocols:
      grpc: { endpoint: 0.0.0.0:4317 }
      http: { endpoint: 0.0.0.0:4318 }

processors:
  batch: {}
  memory_limiter:
    check_interval: 1s
    limit_mib: 512

exporters:
  otlp/jaeger:
    endpoint: jaeger-collector.monitoring:4317
    tls: { insecure: true }
  prometheus:
    endpoint: 0.0.0.0:8889

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlp/jaeger]
    metrics:
      receivers: [otlp]
      processors: [batch]
      exporters: [prometheus]
```

Propagation через Kafka (упрощённо; в OTel используй `propagation.TraceContext`):

```go

span := trace.SpanFromContext(ctx)
msg.Headers = append(msg.Headers, kafka.Header{Key: "traceparent", Value: []byte(formatTraceparent(span))})


for _, h := range m.Headers {
    if h.Key == "traceparent" {
        ctx = otel.GetTextMapPropagator().Extract(ctx, carrierFromKafkaHeaders(m.Headers))
    }
}
```

### Задание

1. Подними `kube-prometheus-stack` через Helm (Prometheus + Grafana + Alertmanager).
2. Добавь `/metrics` во все Go-сервисы через `promhttp.Handler()`; метрики: `dispatcher_pending_queue_size`, `dispatcher_connected_drones`, `orders_assigned_total`, HTTP latency через `promhttp.InstrumentHandler` или готовый middleware из `client_golang`. Histogram — с bucket'ами из таблицы выше.
3. Kafka JMX exporter (Strimzi `metricsConfig`) — панель consumer lag в Grafana.
4. Grafana-дашборд: RPS backend, consumer lag, дроны по статусам, средняя батарея, панель SLO (error rate / p95).
5. **Обязательно:** structured logs (`slog` / Python JSON) с полями `trace_id`, `order_id`, `service` во всех сервисах. Генерируй `trace_id` при `POST /api/v1/orders` (UUID или из OTel) и прокидывай через Kafka headers в Dispatcher.
6. **Обязательно:** два `PrometheusRule` (как в «Примере»: lag + no connected drones) с аннотациями `summary`, `description`, `runbook` — текст runbook описывает 5 шагов workflow (alert → Grafana → logs → trace → verify).
7. *(Stretch)* OpenTelemetry SDK + OTel Collector + Jaeger для полного waterfall `POST /api/v1/orders`.

### Чекпоинт

```bash

curl -s localhost:8080/metrics | grep -E 'dispatcher_pending|http_request_duration_seconds_bucket'


curl -s 'localhost:9090/api/v1/query' --data-urlencode 'query=dispatcher_connected_drones' | jq '.data.result[0].value[1]'


curl -s 'localhost:9090/api/v1/query' --data-urlencode \
  'query=histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))' | jq .


curl -s 'localhost:9090/api/v1/query' --data-urlencode \
  'query=kafka_consumergroup_lag{topic="orders.v1"}' | jq '.data.result'


kubectl get prometheusrules -n monitoring
curl -s localhost:9090/api/v1/rules | jq '.data.groups[] | select(.name|contains("dispatcher"))'


kubectl logs -n drone-delivery deploy/backend --tail=20 | jq -r 'select(.trace_id) | .trace_id' | head -1
kubectl logs -n drone-delivery deploy/dispatcher --tail=50 | jq 'select(.order_id!="") | {order_id, trace_id, msg}'


kubectl port-forward -n monitoring svc/kube-prometheus-stack-grafana 3000:80
```

Успех: метрики отвечают, `_bucket` series есть, два alert rule в Prometheus UI (Status → Rules), в логах backend и dispatcher один и тот же `trace_id` на одном заказе, runbook текстом в аннотациях rule.

### Чеклист «понял теорию»

Перед заданием убедись, что можешь ответить без подсказок:

- [ ] Чем **метрика** отличается от **лога** и **трейса**? Когда что открываешь?
- [ ] Что такое **RED** и **USE**? Назови по одной метрике для Backend и Dispatcher.
- [ ] Что такое **SLI**, **SLO**, **error budget**? Пример SLO для `POST /orders`.
- [ ] Почему `order_id` нельзя класть в label Prometheus?
- [ ] Что означает `http_request_duration_seconds_bucket{le="0.5"}`? Как из bucket'ов получить p95?
- [ ] Какие bucket'ы выбрать для HTTP API vs dispatcher assign?
- [ ] Чем плохой алерт отличается от хорошего? Что такое **alert fatigue**?
- [ ] Формат заголовка **`traceparent`**; чем **trace-id** отличается от **span-id**?
- [ ] Span kinds: **SERVER**, **CLIENT**, **PRODUCER**, **CONSUMER** — пример из курса для каждого.
- [ ] Зачем **sampling**? Чем `always_on` отличается от `traceidratio`?
- [ ] Нарисуй pipeline **OTel Collector** (receivers → processors → exporters).
- [ ] 5 шагов workflow: alert → ? → ? → ? → ?
- [ ] Чем `/healthz` отличается от `/metrics` в Kubernetes?

### Частые ошибки

| Симптом | Причина |
|---|---|
| Пустой `/metrics` | не вызван `prometheus.MustRegister` |
| Дубли метрик | двойной `MustRegister` при hot reload |
| Lag не виден | JMX exporter не включён в Strimzi |
| High cardinality | не клади `order_id` в label metrics |
| p95 = NaN или 0 | нет `_bucket` series / неправильный `by (le)` в `histogram_quantile` |
| `trace_id` разный в backend и dispatcher | не прокинут через Kafka headers |
| Алерт firing каждую ночь | нет `for:`, порог слишком низкий — alert fatigue |
| PrometheusRule не подхватывается | неверный label `release` для selector Operator |
| Jaeger пустой | sampling 0% или OTLP endpoint не туда |

---
## Модуль 14. Roadmap расширений

### Теория

**После этого модуля ты сможешь:** выбрать и реализовать одно направление расширения из roadmap.

Модули 0–13 дают **рабочий MVP**: заказ через REST, Dispatcher + gRPC, статусы в Postgres, телеметрия в ClickHouse, ML на `demand-forecast`. Этого достаточно, чтобы **закончить курс** — модуль 14 не обязателен для «галочки».

Зачем расширения? MVP намеренно упрощает то, что в проде ломается первым: **масштаб**, **отказоустойчивость**, **эволюция контрактов**, **операционная зрелость**.

| Слой | Вопрос продакшена | Что в MVP | Куда в roadmap |
|---|---|---|---|
| Продукт | «Дрон летит сквозь здания» | `moveToward` по прямой | геомаршруты (модуль 7) |
| Масштаб | «Один Dispatcher не тянет город» | in-memory реестр | Redis + шардинг (модуль 5) |
| Консистентность | «Отмена в полёте — кто откатывает сток?» | cancel только до `assigned` | Saga (**H**) |
| UX | «Зачем поллить каждые 2 с?» | `refetchInterval` | WebSocket (**D**) |
| Контракты | «Как менять JSON без даунтайма?» | `schema_version` вручную | Schema Registry (**A**) |
| Data/ML | «Новая модель хуже на трафике» | одна версия в PVC | shadow deploy (**F**) |
| Надёжность | «Poison message блокирует партицию» | DLQ в теории модуля 4 | DLQ runbook (**C**) |
| Доставка | «Кто делает kubectl apply ночью?» | `deploy.sh` | GitOps (**B**) |

**Как выбирать следующий шаг.** Не берись за всё сразу — одна боль за раз. Python-профиль: **F**, **D**. Go/platform: **C**, **G**, **A**, **B**.

**Связь с модулем 0.** На диаграмме M0 намечены WS-дашборд, Redis-реестр, DLQ. Модуль 14 — **расшифровка** и порядок после [сквозного сценария](#сквозной-сценарий-от-клика-до-ml-когда-всё-собрано) (включая stress-шаги 13–15).

### Три трека расширения (выбери один)

```
                    ┌─ A (Schema Registry) ─┐
Модули 0–13 MVP ────┼─ C (DLQ) ─────────────┼──► Ops
                    └─ B (GitOps) ──────────┘
                              │
                    G (Chaos) ◄─┘  после модуля 13

Модули 0–13 MVP ──► E (Redis registry) ──► шардинг зон ──► Scale
                              │
                    геомаршруты (модуль 7) ◄─┘

Модули 0–13 MVP ──► D (WebSocket) ──► Product
                    │
                    ├─ F (Shadow ML)  после модуля 11
                    └─ H (Saga cancel) после модулей 3–4
```

| Трек | Для кого | Старт | Цепочка | Зависимости |
|---|---|---|---|---|
| **Ops** | SRE, platform | **C** или **B** | C → G → A → B | C — [модуль 4](#модуль-4-kafka-событийная-шина-заказов) (задание 4A.5, DLQ); G — [13](#модуль-13-observability-prometheus-grafana-трейсинг); B — [8](#модуль-8-kubernetes-деплой-всей-системы-в-kind) |
| **Scale** | backend Go | **E** | E → шардинг → геомаршруты | E — [5](#модуль-5-dispatcher-service-назначение-дронов-заказам); гео — [7](#модуль-7-drone-simulator-service-физика-батарея-состояние) |
| **Product** | fullstack / ML | **D** или **F** | D → H; F параллельно | D — [12](#модуль-12-frontend-react-личный-кабинет-клиента-и-дашборд-диспетчера); F — [11](#модуль-11-ml-прогноз-спроса-на-основе-погоды-и-истории-заказов); H — 3–4 |

**Правило:** не начинай мини-задание, пока не прошёл checkpoint модуля-источника. **C (DLQ)** — операторское продолжение DLQ из [модуля 4](#модуль-4-kafka-событийная-шина-заказов) (см. [Roadmap модуля 0](#roadmap-что-работает-после-каждого-модуля)).

### Направления углубления

Каждый пункт — **симптом → решение → модуль → мини-задание**. Контракты — [Приложения A–G](#приложение-a-полный-каталог-rest-api).

- **Dead Letter Queue (`orders.v1.dlq`)** — poison message блокирует партицию; retry + перенос в DLQ + commit; [модуль 4](#модуль-4-kafka-событийная-шина-заказов); **C**.
- **Геомаршруты** — no-fly зоны, A*/Dijkstra вместо `moveToward`; [модуль 7](#модуль-7-drone-simulator-service-физика-батарея-состояние); трек Scale/Product.
- **Шардинг диспетчерских зон** — SPOF одного Dispatcher; Redis-реестр + consistent hashing; [модуль 5](#модуль-5-dispatcher-service-назначение-дронов-заказам); **E** → шардинг.
- **Saga** — отмена в `assigned` с компенсацией стока и `AbortMission`; [модули 3–4](#модуль-3-backend-api-go-паркинги-дроны-товары-заказы); **H**.
- **WebSocket / SSE** — push статуса вместо poll; [модуль 12](#модуль-12-frontend-react-личный-кабинет-клиента-и-дашборд-диспетчера); **D**.
- **Schema Registry** — Avro + backward-compatible evolution; [модуль 4](#модуль-4-kafka-событийная-шина-заказов), [Приложение B](#приложение-b-kafka-топики-события-заголовки); **A**.
- **Shadow ML** — сравнение prod vs кандидат на трафике; [модуль 11](#модуль-11-ml-прогноз-спроса-на-основе-погоды-и-истории-заказов); **F**.
- **Chaos Engineering** — kill pod под нагрузкой, проверка at-least-once; [4–5](#модуль-4-kafka-событийная-шина-заказов), [13](#модуль-13-observability-prometheus-grafana-трейсинг); **G**.
- **GitOps** — git как источник правды для K8s; [1, 8](#модуль-8-kubernetes-деплой-всей-системы-в-kind); **B**.

### Краткая теория «как»

**Saga.** Длинная транзакция = цепочка шагов + **компенсации в обратном порядке**. `CancelOrder` в `assigned`: `OrderCancelRequested` (Kafka) → Dispatcher `AbortMission` (gRPC) → Backend `stock_qty++` → `order-status.v1` / `cancelled`. Каждый шаг идемпотентен по `order_id` + `saga_id`; состояние — в `saga_steps` (Postgres) или топике `saga.v1`.

**Schema Registry и совместимость.** Producer пишет magic byte + `schema_id` + Avro payload. Для курса — режим **BACKWARD**: новые поля только с **default** (`priority: int = 0`), старый consumer без поля не падает. Несовместимое изменение = новый топик `orders.v2`, не «тихий» breaking change.

**GitOps.** CI: build → push image → commit нового тега в git → ArgoCD **sync** в кластер. Rollback = `git revert` + sync. `kubectl apply` с ноутбука — только для отладки, не для «прода» команды.

**Shadow deploy ML.** Два Deployment: `ml-inference` (ответ клиенту) и `ml-inference-shadow` (кандидат). ~5% запросов дублируй на shadow, логируй `(request_id, prod_score, shadow_score)`; промоушн — когда shadow не хуже по MAE / p99 latency N суток.

### Мини-задания A–H

#### A: Schema Registry (2–4 ч) · Ops

1. Karapace/Confluent рядом с Kafka.
2. Avro `.avsc` для `OrderCreated` ([Приложение B](#приложение-b-kafka-топики-события-заголовки)).
3. Serde в relay и Dispatcher; поле `priority int` с default `0`.

**Checkpoint:**

```bash
kcat -b localhost:9092 -t orders.v1 -C -o -1 -e | xxd | head -1
curl -s http://localhost:8081/subjects/orders.v1-value/versions/latest | jq .schemaType
```

#### B: GitOps (2–4 ч) · Ops

1. `deploy/k8s/base` — отдельный path для ArgoCD `Application`.
2. `syncPolicy.automated`; CI bump image tag в git.

**Checkpoint:**

```bash
argocd app get drone-delivery -o json | jq '.status.sync.status'
kubectl rollout status deployment/dispatcher -n drone-delivery
```

#### C: DLQ и runbook (2–3 ч) · Ops · ← DLQ модуля 4

1. Топик `orders.v1.dlq` (30d retention, [Приложение B](#приложение-b-kafka-топики-события-заголовки)).
2. Dispatcher: poison JSON → 3× retry (`x-retry-count`) → DLQ + commit; transient errors **не** в DLQ.
3. `docs/runbooks/dlq-orders.md` для оператора.

**Checkpoint:**

```bash
echo 'not-json' | kcat -b localhost:9092 -t orders.v1 -P -k test-poison-1
sleep 10
kcat -b localhost:9092 -t orders.v1.dlq -C -o beginning -e | grep test-poison
```

#### D: WebSocket / SSE (3–5 ч) · Product

1. `GET /api/v1/ws/orders` — push при смене статуса из Kafka consumer.
2. React: WS на трекинге, fallback на poll.
3. Дашборд диспетчера без поллинга `/admin/orders/active`.

**Checkpoint:**

```bash
websocat "ws://localhost:8080/api/v1/ws/orders?token=..."

```

#### E: Redis-реестр (3–5 ч) · Scale

1. `HSET drone:{id}` вместо in-memory; TTL heartbeat 30s → `offline`.
2. `SETNX lock:order:{id}` при назначении; 2 реплики Dispatcher.

**Checkpoint:**

```bash
redis-cli HGETALL drone:<uuid>
kubectl scale deployment dispatcher --replicas=2
```

#### F: Shadow ML (3–4 ч) · Product

1. `ml-inference-shadow` + 5% дублирования `demand-forecast`.
2. Метрика `ml_shadow_requests_total` или structured log `prod_vs_shadow`.

**Checkpoint:**

```bash
kubectl logs deploy/ml-inference-shadow --tail=20 | grep shadow_predict
curl -s localhost:9090/api/v1/query --data-urlencode 'query=ml_shadow_requests_total'
```

#### G: Chaos — kill Dispatcher (2–4 ч) · Ops

1. Заказ до `assigned`; `kubectl delete pod -l app=dispatcher`.
2. Новый pod → `delivered` без ручного SQL; lag spike в Grafana.

**Checkpoint:**

```bash
kubectl delete pod -l app=dispatcher -n drone-delivery
psql -c "SELECT status FROM orders WHERE id='<order_id>';"
```

#### H: Saga — отмена в `assigned` (4–6 ч) · Product

1. Разрешить `POST /orders/{id}/cancel` в `assigned` (сейчас 409).
2. Saga: cancel event → `AbortMission` → сток → `cancelled`; идемпотентный повтор cancel.

**Checkpoint:**

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" localhost:8080/api/v1/orders/$OID/cancel
psql -c "SELECT status FROM orders WHERE id='$OID';"
kcat -b localhost:9092 -t order-status.v1 -C -o -5 | grep cancelled
```

### После курса

**Capstone (2–4 недели).** (1) [Сквозной сценарий](#сквозной-сценарий-от-клика-до-ml-когда-всё-собрано) с шагами 13–15. (2) Один трек Ops/Scale/Product, **≥3** мини-задания A–H с checkpoint. (3) Demo 5 мин: заказ → Grafana → chaos или WS.

**Критерии mastery.**

| Критерий | Проверка |
|---|---|
| Границы сервисов | Кто единственный writer `orders.status` и почему |
| At-least-once | Дубликат `OrderCreated` обработан идемпотентно |
| Наблюдаемость | Grafana: lag + своя бизнес-метрика |
| Контракты | Поле в Kafka без даунтайма (A) или обоснованный JSON |
| Отказ | G или C — система восстанавливается |

**Портфолио в README:** диаграмма из `docs/architecture.md`; скрин Grafana; 60s demo; список A–H с checkpoint; 3 буллета «что бы сделал иначе».

**Внешние ресурсы:**

1. [Designing Data-Intensive Applications](https://dataintensive.net/) — logs, consistency, streams.
2. [Enterprise Integration Patterns](https://www.enterpriseintegrationpatterns.com/) — outbox, saga, messaging.
3. [Kafka: The Definitive Guide](https://www.confluent.io/resources/kafka-the-definitive-guide/) — groups, schema evolution.
4. [Argo CD Documentation](https://argo-cd.readthedocs.io/) — GitOps sync и rollback.
5. [Google SRE — Monitoring](https://sre.google/sre-book/monitoring-distributed-systems/) — SLI/SLO, alerting на lag и DLQ.

---

## Сквозной сценарий: от клика до ML (когда всё собрано)

Пройди **один раз** после **модуля 12**. Шаги 11–12 — после **модуля 11**. Шаги 13–15 — **stress** (модуль 13 + [модуль 14](#модуль-14-roadmap-расширений)); без них MVP считается пройденным, с ними — «готов к capstone».

### Happy path (шаги 1–12)

1. **Клиент** открывает `http://drone.local:8080/catalog` (или `localhost:5173` + vite proxy), логинится.
2. Выбирает товар на паркинге «North Hub», кликает точку доставки на карте.
3. `POST /api/v1/orders` → **202**, `order_id` сохранён.
4. Postgres: `orders.status = created`, outbox → relay → **Kafka `orders.v1`**.
5. **Dispatcher**: `FindDrone` → gRPC `Mission` → `order-status.v1` (`assigned`).
6. **Backend** consumer: `orders.status = assigned`.
7. **Drone sim**: FSM, Telemetry → Dispatcher → `drone.telemetry.v1`.
8. ClickHouse: `SELECT count() FROM drone_telemetry` растёт.
9. `delivered` → Postgres.
10. **Фронт**: «Доставлено».

*(После модуля 11)*

11. **Airflow** DAG: Spark → train → модель в `/models`.
12. `GET /api/v1/parkings/{id}/demand-forecast` — прогноз на завтра 18:00.

### Stress path (шаги 13–15, после модуля 13)

13. **Chaos — kill Dispatcher** (см. [мини-задание G](#модуль-14-roadmap-расширений)): создай второй заказ, дождись `assigned`, `kubectl delete pod -l app=dispatcher`. Checkpoint: заказ доходит до `delivered`, consumer lag в Grafana возвращается к ~0.
14. **Отмена в `assigned`**: сразу после `assigned` вызови `POST /api/v1/orders/{id}/cancel`. В MVP ожидай **409** `order_not_cancellable` — это корректно. После [мини-задания H](#модуль-14-roadmap-расширений) повтори: статус `cancelled`, сток восстановлен.
15. **DLQ** (см. [мини-задание C](#модуль-14-roadmap-расширений)): отправь poison message в `orders.v1` (`echo 'not-json' | kcat ...`). Checkpoint: сообщение в `orders.v1.dlq`, следующий валидный заказ обрабатывается — партиция не «залипла».

### Где искать, если сломалось

| Симптом | Смотри |
|---|---|
| stuck в `created` | outbox relay, `orders.v1`, consumer lag dispatcher |
| stuck в `assigned` | gRPC dispatcher/dronesim, `Mission` дошла? |
| после kill Dispatcher заказ потерян | consumer group offset, идемпотентность `OrderCreated` |
| cancel в assigned — 409 | ожидаемо в MVP; Saga — мини-задание H |
| poison не в DLQ | `publishToDLQ`, топик `orders.v1.dlq`, `x-retry-count` |
| нет телеметрии в CH | JSON vs Kafka Engine, `drone.telemetry.v1` |
| ML пустой | `demand_hourly_agg`, synthetic generator |

---

## Как двигаться по курсу

**Ритм:** 1 модуль = ветка `feature/module-N-name` → PR «самому себе» с пунктом «что бы сделал иначе».

**Три фазы:**

1. **MVP (0–12)** — заказ летит, UI показывает `delivered`. Не уходи в модуль N+1, пока не прошёл checkpoint из [Roadmap модуля 0](#roadmap-что-работает-после-каждого-модуля).
2. **Обвязка (13)** — метрики и lag; без них chaos (G) и DLQ-alerts бессмысленны.
3. **Расширения (14)** — [сквозной сценарий](#сквозной-сценарий-от-клика-до-ml-когда-всё-собрано) + **один** трек Ops / Scale / Product; мини-задания A–H по таблице зависимостей.

**Если застрял >2 дней** — вернись к диаграмме [модуля 0](#модуль-0-архитектура-системы-и-roadmap): частая ошибка — чинить консистентность в Dispatcher, когда корень в контракте Kafka или outbox.

**Справочники A–G и I** — эталонные контракты, не «модуль для чтения». Открывай по слою, который пишешь. Приложения H нет: health/Ingress — [модуль 8](#модуль-8-kubernetes-деплой-всей-системы-в-kind) и [A](#приложение-a-полный-каталог-rest-api).

**После модуля 13** пройди сквозной сценарий (1–12), затем stress (13–15). **После 14** — [capstone](#после-курса) и портфолио в README.

---

## Приложение: миграция с FleetOfDrones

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

---

## Приложение A. Полный каталог REST API

Базовый URL: `https://drone.local:8080/api/v1` (через Ingress) или `http://localhost:8080/api/v1` (локально).

### Auth

| Метод | Путь | Auth | Тело | Успех |
|---|---|---|---|---|
| POST | `/api/v1/auth/register` | — | `email, password, full_name` | 201 + user |
| POST | `/api/v1/auth/login` | — | `email, password` | 200 + tokens |
| POST | `/api/v1/auth/refresh` | — | `refresh_token` | 200 + access |
| POST | `/api/v1/auth/logout` | — | `refresh_token` | 204 |
| GET | `/api/v1/users/me` | Bearer | — | 200 + profile |

### Catalog (customer)

| Метод | Путь | Auth | Описание |
|---|---|---|---|
| GET | `/parkings` | Bearer | все паркинги `{id,name,pos_x,pos_y,capacity}` |
| GET | `/parkings/{id}/products` | Bearer | товары `{id,name,weight_g,stock_qty}` |
| GET | `/parkings/{id}/demand-forecast` | Bearer | прокси к ML: `?hour_iso=2026-07-14T18:00:00Z` |

### Orders (customer)

| Метод | Путь | Auth | Описание |
|---|---|---|---|
| POST | `/orders` | Bearer | создать заказ → **202** |
| GET | `/orders` | Bearer | список своих заказов `?limit=20&cursor=` |
| GET | `/orders/{id}` | Bearer | детали + статус + `assigned_drone_id` |
| POST | `/orders/{id}/cancel` | Bearer | отмена, если статус `created` или `queued` |

**Пример `GET /orders/{id}`:**
```json
{
  "id": "9a7c...",
  "status": "in_flight",
  "product_id": "...",
  "pickup_parking_id": "...",
  "dropoff_x": 12.4,
  "dropoff_y": 55.1,
  "assigned_drone_id": "d1...",
  "created_at": "2026-07-14T10:15:00Z",
  "updated_at": "2026-07-14T10:18:00Z",
  "timeline": [
    {"status": "created", "at": "..."},
    {"status": "assigned", "at": "..."}
  ]
}
```
### Admin / Dispatcher dashboard

| Метод | Путь | Роль | Описание |
|---|---|---|---|
| GET | `/admin/drones` | `dispatcher_admin` \| `admin` | все дроны + телеметрия last known |
| GET | `/admin/orders/active` | `dispatcher_admin` | заказы не в terminal status |
| POST | `/admin/drones/{id}/repair` | `admin` | сброс `broken` → `idle` |
| POST | `/admin/parkings` | `admin` | создать паркинг |
| POST | `/admin/products` | `admin` | создать товар |
| POST | `/admin/drones` | `admin` | зарегистрировать дрон в БД |

### Health

| Метод | Путь | Описание |
|---|---|---|
| GET | `/healthz` | liveness: `ok` |
| GET | `/readyz` | readiness: проверка Postgres + Kafka producer |

---

## Приложение B. Kafka: топики, события, заголовки

### Топики (итоговая таблица)

| Топик | Партиции | RF | Retention | Key | Формат |
|---|---|---|---|---|---|
| `orders.v1` | 6 | 1 (dev) | 7d | `order_id` | JSON |
| `order-status.v1` | 6 | 1 | 7d | `order_id` | JSON |
| `drone.telemetry.v1` | 12 | 1 | 3d | `drone_id` | JSON |
| `drone.events.v1` | 6 | 1 | 7d | `drone_id` | JSON |
| `orders.v1.dlq` | 3 | 1 | 30d | `order_id` | raw bytes |

### Заголовки сообщений (всегда добавляй)

| Header | Пример | Кто ставит |
|---|---|---|
| `event_type` | `OrderCreated` | producer |
| `schema_version` | `1` | producer |
| `trace_id` | UUID | backend / dispatcher |
| `produced_at` | RFC3339 | producer |

### Событие `OrderCreated` (`orders.v1`)

```json
{
  "schema_version": 1,
  "event_type": "OrderCreated",
  "order_id": "uuid",
  "user_id": "uuid",
  "product_id": "uuid",
  "pickup_parking_id": "uuid",
  "weight_g": 450,
  "dropoff_x": 12.4,
  "dropoff_y": 55.1,
  "created_at": "2026-07-14T10:15:00Z"
}
```

### Событие `OrderStatusChanged` (`order-status.v1`)

```json
{
  "schema_version": 1,
  "event_type": "OrderCreated",
  "order_id": "uuid",
  "user_id": "uuid",
  "product_id": "uuid",
  "pickup_parking_id": "uuid",
  "weight_g": 450,
  "dropoff_x": 12.4,
  "dropoff_y": 55.1,
  "created_at": "2026-07-14T10:15:00Z"
}
```

Статусы: `queued | assigned | picked_up | in_flight | delivered | failed | cancelled`.

### Consumer в Backend для синхронизации статусов

```go
func (c *OrderStatusConsumer) Handle(ctx context.Context, raw []byte) error {
    var ev OrderStatusChanged
    if err := json.Unmarshal(raw, &ev); err != nil {
        return err
    }
    return c.repo.UpdateOrderStatus(ctx, ev.OrderID, ev.Status, ev.DroneID)
}
```

Идемпотентность: если `orders.status` уже `delivered`, игнорируй более ранние статусы (сравни порядок enum).

---

## Приложение C. gRPC: все сообщения и сценарии

Полный `proto/drone/v1/drone.proto` (канонический — копируй отсюда):

```proto
syntax = "prot
package drone.v1;  // имя пакета proto
option go_package = "dron

service DroneLink {  // gRPC сервис
  rpc Connect(stream DroneMessage) returns (stream DispatcherMessage);  // RPC метод
}

message DroneMessage {
  string drone_id = 1;  // идентификатор дрона в потоке
  oneof payload {
    Hello hello = 2;
    Telemetry telemetry = 3;
    MissionEvent mission_event = 4;
  }
}

message Hello {
  string serial = 1;  // серийный номер при Hello
  int32 max_payload_g = 2;  // максимальная грузоподъёмность
  string current_parking_id = 3;  // текущий паркинг дрона
}

message Telemetry {
  double pos_x = 1;  // координата X, метры
  double pos_y = 2;  // координата Y, метры
  int32 battery_pct = 3;  // заряд батареи, %
  string status = 4;  // статус FSM дрона
  int64 ts_unix_ms = 5;  // метка времени, мс
}

message MissionEvent {
  string order_id = 1;  // идентификатор заказа
  string event_type = 2;  // тип события миссии
  string detail = 3;  // детали события
}

message DispatcherMessage {
  oneof payload {
    Mission mission = 1;
    ReturnToBase return_to_base = 2;
    Ack ack = 3;
  }
}

message Mission {
  string order_id = 1;  // идентификатор заказа
  double pickup_x = 2;  // X точки забора
  double pickup_y = 3;  // Y точки забора
  double dropoff_x = 4;  // X точки доставки
  double dropoff_y = 5;  // Y точки доставки
  int32 weight_g = 6;  // вес груза, г
}

message ReturnToBase {
  string parking_id = 1;  // паркинг для возврата
  double pos_x = 2;
  double pos_y = 3;
}

message Ack {
  string message = 1;  // текст подтверждения Ack
}
```
### Жизненный цикл соединения

```
Drone (client)                          Dispatcher (server)
     |                                         |
     |---- DroneMessage{Hello} -------------->|
     |<--- DispatcherMessage{Ack} ------------|  (опционально)
     |---- DroneMessage{Telemetry} ----------->|  каждые 500ms
     |<--- DispatcherMessage{Mission} ---------|  при назначении заказа
     |---- DroneMessage{MissionEvent picked_up}->|
     |---- DroneMessage{Telemetry} ----------->|
     |---- DroneMessage{MissionEvent delivered}->|
     |<--- DispatcherMessage{ReturnToBase} -----|  (опционально)
     |---- DroneMessage{Telemetry} ----------->|  returning → charging
```
### Расширенный proto (добавь в задании модуля 6)

```proto
message LowBatteryWarning {
  int32 battery_pct = 1;  // порог батареи для алерта
  string order_id = 2;  // заказ в контексте алерта
}

message DroneBroken {
  string reason = 1;  // причина аварийного возврата
}




```
### Коды gRPC ошибок

| codes | Когда |
|---|---|
| `InvalidArgument` | не Hello первым |
| `Unavailable` | реестр перегружен |
| `Canceled` | shutdown сервера |

---

## Приложение D. Переменные окружения

### Backend

| Env | Пример | Описание |
|---|---|---|
| `DATABASE_URL` | `postgres://drone:drone@localhost:5432/drone?sslmode=disable` | Postgres |
| `JWT_SECRET` | random 32+ bytes | HS256 |
| `JWT_ACCESS_TTL` | `15m` | access token |
| `KAFKA_BROKERS` | `localhost:9092` | через запятую |
| `REDIS_URL` | `redis://localhost:6379/0` | rate limit |
| `HTTP_ADDR` | `:8080` | listen |

### Dispatcher

| Env | Пример |
|---|---|
| `KAFKA_BROKERS` | `kafka:9092` |
| `GRPC_ADDR` | `:50051` |
| `BACKEND_URL` | `http://backend:8080` |
| `MIN_BATTERY_PCT` | `25` |

### Drone Simulator

| Env | Пример |
|---|---|
| `DRONE_ID` | UUID из seed |
| `DRONE_SERIAL` | `DRN-001` |
| `PARKING_ID` | UUID паркинга |
| `DISPATCHER_ADDR` | `dispatcher:50051` |
| `SPEED_MPS` | `8` |
| `CHAOS_PROBABILITY` | `0.05` |

### ML / FastAPI inference

| Env | Пример | Описание |
|---|---|---|
| `MODEL_DIR` | `/models` | PVC с `CURRENT` и `.pkl` |
| `CLICKHOUSE_HOST` | `drone-ch` | для `build_features_for_request` |
| `UVICORN_HOST` | `0.0.0.0` | listen |
| `UVICORN_PORT` | `8000` | inference |

### OpenTelemetry (stretch)

| Env | Пример |
|---|---|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://jaeger:4318` |
| `OTEL_SERVICE_NAME` | `backend` |

---

## Приложение E. Схема Postgres (итоговая)

### Таблицы (DDL outline)

```sql



CREATE TABLE idempotency_keys (
    user_id UUID NOT NULL REFERENCES users(id),
    key TEXT NOT NULL,
    order_id UUID NOT NULL REFERENCES orders(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, key)
);
```

### Статусы `orders.status` (согласованы с Kafka и UI)

`created` → `queued` → `assigned` → `picked_up` → `in_flight` → `delivered` | `failed` | `cancelled`

### Статусы дрона (Postgres seed + gRPC Telemetry)

`idle`, `charging`, `assigned`, `flying_to_pickup`, `flying_to_dropoff`, `returning`, `broken`

Полный список таблиц после модулей 2–3:

- `users`, `refresh_tokens`
- `parkings`, `drones`, `products`, `orders`
- `outbox_events`
- `idempotency_keys` (опционально): `(user_id, key) UNIQUE`, `order_id`

Индексы, которые нельзя забыть:
- `idx_orders_user_created ON orders(user_id, created_at DESC)`
- `idx_orders_status ON orders(status) WHERE status NOT IN ('delivered','failed','cancelled')`
- `idx_outbox_unpublished` (partial)

---

## Приложение F. Что именно слать в Kafka от дронов

Ты спрашивал «логи от дронов — что отправлять». Раздели на **два топика** с разной частотой и смыслом:

### 1. `drone.telemetry.v1` — высокочастотная телеметрия (каждый тик, ~2 Hz)

**Зачем:** карта диспетчера, ClickHouse аналитика (батарея, маршруты), отладка.

```json
{
  "schema_
  "drone_id
  "order_id
  "pos_x": 12
  "pos_y": 45
  "altitude
  "battery_
  "status":
  "speed_mps
  "heading_d
  "ts_unix_ms": 17209
}
```
Producer: **Dispatcher** (не дрон напрямую в Kafka — дрон шлёт только по gRPC, Dispatcher — единственный, кто пишет в Kafka; это упрощает auth и единый формат).

### 2. `drone.events.v1` — дискретные бизнес-события (редко, но критично)

**Зачем:** ML (сбои, время доставки), алерты, аудит.

| event_type | Когда | Поля |
|---|---|---|
| `connected` | после Hello | `drone_id, parking_id, serial` |
| `disconnected` | обрыв gRPC | `drone_id, last_order_id` |
| `mission_started` | принял Mission | `order_id, pickup, dropoff` |
| `picked_up` | FSM переход | `order_id` |
| `delivered` | FSM переход | `order_id, duration_sec` |
| `mission_failed` | low battery / broken | `order_id, reason` |
| `low_battery_warning` | battery < 15% | `battery_pct, order_id` |
| `charging_started` | вернулся на паркинг | `parking_id` |
| `charging_completed` | battery ≥ 95% | `battery_pct` |

Пример:

```json
{
  "schema_version": 1,
  "event_type": "OrderCreated",
  "order_id": "uuid",
  "user_id": "uuid",
  "product_id": "uuid",
  "pickup_parking_id": "uuid",
  "weight_g": 450,
  "dropoff_x": 12.4,
  "dropoff_y": 55.1,
  "created_at": "2026-07-14T10:15:00Z"
}
```

### Что НЕ слать в Kafka

- Сырые stdout-логи («starting drone…») — только в Loki/ELK через stdout пода.
- Каждую микросекунду позиции без агрегации — дорого; телеметрия 2 Hz достаточна для учебного проекта.

### Как это кормит ML (связь с модулем 11)

1. **ClickHouse** собирает `drone.events` + `order_events` + `weather_events`.
2. **PySpark** считает фичи: `avg_delivery_time_by_hour`, `failure_rate_by_wind_bucket`, `orders_per_parking`.
3. **Модель спроса** использует погоду + лаги заказов.
4. **Вторая модель (stretch):** `ETA_minutes` = f(расстояние, `pending_queue_size`, `avg_battery_fleet`, прогноз спроса) — регрессия на исторических `delivered.duration_sec`.

### Погода: откуда брать данные

Сервис `ml/weather_ingest/fetch_weather.py` (CronJob или Airflow task каждый час):

```python
import requests
from datetime import datetime


def fetch(zone_lat, zone_lon):
    url = "ht
    r = requests.get(url, params={
        "latitude": zone_lat, "longi
        "hourly"
        "timezon
    }, timeout=30)
    r.raise_for_status()
    return r.json()
```

Пиши в ClickHouse `weather_events` и в Postgres не пиши — погода не OLTP.

---

## Приложение G. ClickHouse: итоговая схема

Краткая карта таблиц (полный SQL — модуль 9):

| Таблица | Источник | Назначение |
|---|---|---|
| `drone_telemetry_kafka` → `drone_telemetry` | `drone.telemetry.v1` | OLAP телеметрия, `order_id` nullable |
| `orders_kafka` + `order_status_kafka` → `order_events` | `orders.v1`, `order-status.v1` | воронка заказов |
| `drone_events_kafka` → `drone_events` | `drone.events.v1` | delivered/failed/broken |
| `weather_events` | Airflow ingest | ML features |
| `demand_hourly_agg` | PySpark | обучение XGBoost |

Уникальные `kafka_group_name` на каждый Kafka Engine. TTL: `event_date + INTERVAL 30 DAY DELETE` на `drone_telemetry`.

---

## Приложение I. Seed-данные и сиды

`cmd/seed/main.go` или `deploy/seed/001_demo.sql`:

- **3–5 паркингов** с `pos_x/pos_y` в диапазоне 0–100, поле `city_zone` для join с погодой (`north`, `center`, …). Продублируй те же строки (`id`, `name`, `city_zone`, `pos_x`, `pos_y`) в ClickHouse-таблицу `parkings_dim` (модуль 9) — она нужна PySpark-джобе модуля 10.
- **10–15 products** с `weight_g` 200–2000, `stock_qty` ≥ 5.
- **5–10 drones** с `battery_pct` 40–100, `max_payload_g` ≥ 2000, привязка к паркингам.
- **1 test user** `customer@example.com` + `dispatcher_admin` для дашборда.
- Для ML: `ml/scripts/generate_synthetic_history.py` — 30 дней `demand_hourly_agg` если мало боевых заказов.

Проверка после seed:

```bash
psql "$DATABASE_URL" -c "SELECT count(*) FROM parkings;"  # проверка: паркинги засеяны
psql "$DATABASE_URL" -c "SELECT id, battery_pct, status FROM drones LIMIT 5;"  # проверка: дроны в seed
```
---
