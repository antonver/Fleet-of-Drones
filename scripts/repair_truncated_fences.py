#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-shot repair of code fences truncated by buggy comment stripping (// inside strings)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "drone-delivery-course.md"

# (unique substring in corrupted fence, full replacement fence including ```)
REPAIRS: list[tuple[str, str]] = [
    (
        'export PATH="$P',
        """```bash
go install google.golang.org/protobuf/cmd/protoc-gen-go@latest
go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@latest
export PATH="$PATH:$(go env GOPATH)/bin"
```""",
    ),
    (
        'rows, err := db.Query(ctx, "SEL',
        """```go
rows, err := db.Query(ctx, "SELECT ...")
if err != nil {
    return err
}
defer rows.Close()
```""",
    ),
    (
        'return fmt.Errorf("product',
        """```go
if err != nil {
    return fmt.Errorf("product lookup: %w", err)
}
```""",
    ),
    (
        'case "idl',
        """```go
switch status {
case "idle":
    // ...
case "flying_to_pickup", "flying_to_dropoff":
    // ...
default:
    // ...
}
```""",
    ),
    (
        'ports: ["543',
        """```yaml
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
```""",
    ),
    (
        '"error\n    "code":',
        """```json
{
  "error": {
    "code": "out_of_stock",
    "message": "Product is not available",
    "details": {}
  }
}
```""",
    ),
    (
        'Code    string `js',
        """```go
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
```""",
    ),
    (
        '    "co\n    "lo',
        """```go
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
    cfg := config.Load()
    logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))

    ctx := context.Background()
    db, err := postgres.NewPool(ctx, cfg.DatabaseURL)
    if err != nil {
        logger.Error("db connect", "err", err)
        os.Exit(1)
    }
    defer db.Close()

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
    defer cancel()
    _ = srv.Shutdown(shutdownCtx)
}
```""",
    ),
    (
        'if errors.Is(err, sql.ErrNoRows) {  //',
        """```go
if errors.Is(err, sql.ErrNoRows) {
    // это именно "не найдено", а не любая другая ошибка БД
}
```""",
    ),
    (
        'protected.HandleFunc("GET /api/v1/users/me"',
        """```go
func NewRouter(d Deps) http.Handler {
    mux := http.NewServeMux()

    mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, r *http.Request) {
        w.WriteHeader(http.StatusOK)
        _, _ = w.Write([]byte("ok"))
    })

    auth := &AuthHandler{users: d.Users, tokens: d.Tokens, log: d.Logger}
    mux.HandleFunc("POST /api/v1/auth/register", auth.Register)
    mux.HandleFunc("POST /api/v1/auth/login", auth.Login)

    protected := http.NewServeMux()
    protected.HandleFunc("GET /api/v1/users/me", auth.Me)
    mux.Handle("/api/v1/users/", AuthMiddleware(d.TokenVerifier)(protected))

    return mux
}
```""",
    ),
    (
        '"id": "9a',
        """```json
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
```""",
    ),
    (
        '"schema_\n  "event_ty',
        """```json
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
```""",
    ),
    (
        '"event_type": "OrderStatusChanged"',
        """```json
{
  "schema_version": 1,
  "event_type": "OrderStatusChanged",
  "order_id": "uuid",
  "status": "assigned",
  "drone_id": "uuid",
  "detail": "",
  "changed_at": "2026-07-14T10:16:00Z"
}
```""",
    ),
]

# Additional appendix repairs by anchor
APPENDIX_REPAIRS: list[tuple[str, str]] = [
    (
        "func (c *OrderStatusConsumer) Handle(ctx context.Context, raw []byte) error {  //",
        """```go
func (c *OrderStatusConsumer) Handle(ctx context.Context, raw []byte) error {
    var ev OrderStatusChanged
    if err := json.Unmarshal(raw, &ev); err != nil {
        return err
    }
    return c.repo.UpdateOrderStatus(ctx, ev.OrderID, ev.Status, ev.DroneID)
}
```""",
    ),
    (
        'syntax = "proto3";  //',
        None,  # handled below via full proto block
    ),
]

PROTO_BLOCK = '''```proto
syntax = "proto3";
package drone.v1;
option go_package = "drone-delivery/proto/drone/v1;dronepb";

service DroneLink {
  rpc Connect(stream DroneMessage) returns (stream DispatcherMessage);
}

message DroneMessage {
  string drone_id = 1;
  oneof payload {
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
  string status = 4;
  int64 ts_unix_ms = 5;
}

message MissionEvent {
  string order_id = 1;
  string event_type = 2;
  string detail = 3;
}

message DispatcherMessage {
  oneof payload {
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
```'''

TELEMETRY_JSON = '''```json
{
  "schema_version": 1,
  "drone_id": "uuid",
  "order_id": "uuid-or-null",
  "pos_x": 12.3,
  "pos_y": 45.6,
  "altitude_m": 30,
  "battery_pct": 78,
  "status": "flying_to_dropoff",
  "speed_mps": 8.0,
  "heading_deg": 135,
  "ts_unix_ms": 1720956900000
}
```'''

EVENTS_JSON = '''```json
{
  "schema_version": 1,
  "event_type": "delivered",
  "drone_id": "uuid",
  "order_id": "uuid",
  "payload": {
    "flight_duration_sec": 420,
    "distance_m": 3200,
    "battery_used_pct": 18
  },
  "ts": "2026-07-14T10:22:00Z"
}
```'''

SQL_IDEMPOTENCY = '''```sql
-- users, refresh_tokens (модуль 2)
-- parkings, drones (battery_pct!), products, orders (модуль 3)
-- outbox_events (модуль 3)
CREATE TABLE idempotency_keys (
    user_id UUID NOT NULL REFERENCES users(id),
    key TEXT NOT NULL,
    order_id UUID NOT NULL REFERENCES orders(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, key)
);
```'''

WEATHER_PY = '''```python
import requests
from datetime import datetime

# Open-Meteo — бесплатно, без API key
def fetch(zone_lat, zone_lon):
    url = "https://api.open-meteo.com/v1/forecast"
    r = requests.get(url, params={
        "latitude": zone_lat, "longitude": zone_lon,
        "hourly": "temperature_2m,precipitation,wind_speed_10m",
        "timezone": "Europe/Berlin",
    }, timeout=30)
    r.raise_for_status()
    return r.json()
```'''


def replace_fence_containing(text: str, anchor: str, new_fence: str) -> tuple[str, bool]:
    if anchor not in text:
        return text, False
    start = text.index(anchor)
    fence_start = text.rfind("```", 0, start)
    fence_end = text.find("```", start)
    if fence_end == -1:
        return text, False
    fence_end = text.find("\n", fence_end + 3)
    if fence_end == -1:
        fence_end = len(text)
    else:
        fence_end += 1
    return text[:fence_start] + new_fence + "\n" + text[fence_end:], True


def main() -> int:
    text = COURSE.read_text(encoding="utf-8")
    n = 0
    for anchor, new_fence in REPAIRS:
        text, did = replace_fence_containing(text, anchor, new_fence)
        if did:
            n += 1

    for anchor, new_fence in APPENDIX_REPAIRS:
        if new_fence:
            text, did = replace_fence_containing(text, anchor, new_fence)
            if did:
                n += 1

    if 'syntax = "proto3";  //' in text or '"schema_version": 1,  //' in text:
        pass
    if "double pos_x = 2;  // поле" in text or (
        "syntax = " in text and "поле сообщения" in text
    ):
        text, _ = replace_fence_containing(text, "syntax = ", PROTO_BLOCK)

    if '"pos_x": 12.3,  //' in text or '"pos_x": 12.3\n' in text:
        text, _ = replace_fence_containing(text, '"pos_x": 12.3', TELEMETRY_JSON)

    if '"flight_duration_sec"' in text and '"schema_' in text:
        text, _ = replace_fence_containing(text, '"flight_duration_sec"', EVENTS_JSON)

    if "CREATE TABLE idempotency_keys ( --" in text or "CREATE TABLE idempotency_keys (" in text:
        if "-- строка кода" in text[text.find("CREATE TABLE idempotency"):text.find("CREATE TABLE idempotency")+500]:
            text, _ = replace_fence_containing(text, "CREATE TABLE idempotency_keys", SQL_IDEMPOTENCY)

    if "import requests #" in text or "import requests\n" in text:
        if "fetch(zone_lat" in text and "строка кода" in text:
            text, _ = replace_fence_containing(text, "import requests", WEATHER_PY)

    # Second OrderStatus JSON (if still corrupted)
    if '"schema_\n  "event_ty' in text:
        text, _ = replace_fence_containing(text, '"schema_\n  "event_ty', REPAIRS[10][1])

    COURSE.write_text(text, encoding="utf-8")
    print(f"repair_truncated_fences.py: {n} block(s) repaired, encoding=utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
