#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Улучшает комментарии в преамбуле, модулях 12–14 и приложениях A–G.

Удаляет шумные построчные комментарии («строка примера», «закрытие блока»…).
Добавляет педагогические комментарии точечно: React hooks, PrometheusRule, ApiError.

Запуск: python3 scripts/upgrade_comments_m12_preamble.py
Идемпотентен: повторный прогон не дублирует правки.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "drone-delivery-course.md"

M0_MARKER = "## Модуль 0."
FENCE_RE = re.compile(r"^```(\w+)?\n(.*?)^```", re.MULTILINE | re.DOTALL)
CYRILLIC = re.compile(r"[а-яА-ЯёЁ]")

SKIP_LANGS = frozenset({"mermaid"})

LANG_ALIASES: dict[str, str] = {
    "ts": "typescript",
    "tsx": "typescript",
    "js": "javascript",
    "yml": "yaml",
    "sh": "bash",
    "shell": "bash",
    "prometheusrule": "yaml",
    "docker": "dockerfile",
    "promql": "promql",
}

COMMENT_MARKER: dict[str, str] = {
    "go": "//",
    "proto": "//",
    "typescript": "//",
    "javascript": "//",
    "json": "//",
    "python": "#",
    "bash": "#",
    "yaml": "#",
    "dockerfile": "#",
    "sql": "--",
    "promql": "#",
    "text": "#",
    "": "#",
}

# Комментарии, которые считаем шумом и снимаем.
NOISE_COMMENTS: frozenset[str] = frozenset(
    {
        "строка кода",
        "строка примера",
        "синтаксическая скобка",
        "скобка структуры кода",
        "закрытие блока",
        "начало блока",
        "конец блока",
        "открывающая фигурная скобка",
        "закрывающая фигурная скобка",
        "закрытие выражения",
        "граница объекта JSON",
        "конец JSON-объекта",
        "начало JSON-объекта",
        "пояснительная строка",
        "переменная access-токена",
        "поле / аргумент",
        "пустая строка",
        "импорт модуля",
        "импорт одного пакета",
        "конец выражения/return",
        "закрытие вызова createRoot",
        "закрывающий JSX-тег",
        "граница блока proto",
        "сообщение protobuf",
        "поле сообщения",
        "строка кода",
        "конец блока импортов",
        "начало блока импортов",
        "объявление функции",
        "объявление имени пакета",
        "объявление переменной уровня пакета",
        "возврат значения",
        "возврат значения из функции",
        "условная ветка",
        "константа",
        "элемент списка",
        "продолжение списка полей",
        "продолжение многострочного блока",
        "команда shell",
        "команда сборки в образе",
        "базовый образ Docker",
        "рабочая директория в образе",
        "копирование файлов в образ",
        "вертикаль границы схемы",
        "ветвление схемы",
        "нижняя ветка схемы",
        "шаг потока данных",
        "конец выражения",
        "закрытие выражения",
        "HTTP-статус ответа",
        "метод consumer/handler",
        "объявление переменных/метрик",
        "инициализация при старте пакета",
        "регистрация метрик",
        "регистрация HTTP handler",
        "проверка через HTTP API",
        "декоратор FastAPI/роута",
        "приложение FastAPI",
        "метрика ML inference",
        "HTTP-ответ с телом метрик",
        "версия API Kubernetes/CRD",
        "тип ресурса",
        "имя, namespace, labels",
        "имя ресурса",
        "namespace в кластере",
        "желаемое состояние ресурса",
        "как найти Pod'ы для scrape",
        "набор label для selector",
        "куда Prometheus стучится",
        "интервал scrape",
        "создание таблицы",
        "составной первичный ключ",
        "комментарий к схеме",
        "идентификатор",
        "поле assigned_drone_id",
        "поле updated_at",
        "поле method",
        "объект headers",
        "объект server",
        "объект proxy",
        "поле plugins",
        "экспорт по умолчанию",
        "экспорт функции",
        "главный компонент по умолчанию",
        "один маршрут",
        "таблица маршрутов",
        "возврат JSX",
        "возврат JSX-разметки",
        "цикл",
        "импорт модуля",
        "компонент Postgres",
        "компонент или топик Kafka",
        "продолжение списка полей",
        "начало блока",
        "конец блока",
        "ошибка HTTP — бросаем ApiError",  # заменим педагогическим
    }
)

# В преамбуле эти комментарии оставляем (Go/Python pedagogy).
PREAMBLE_KEEP: frozenset[str] = frozenset(
    {
        "отложенный вызов при выходе из функции",
        "проверка ошибки",
        "%w оборачивает err, не теряя его",
        "это именно «не найдено», а не любая другая ошибка БД",
        "единственная Go-конструкция без прямого аналога в Python",
        "отмена/таймаут — пришло раньше",
        "событие пришло раньше",
        "сработал таймер — раньше остальных",
        "в Go **не** проваливается в следующий `case`",
        "embedding: даёт «заглушки» всех методов интерфейса",
        "разрешает параллельное чтение другим RLock-ерам",
        "снимется даже если ниже будет return из середины функции",
        "*Counter — мутирует оригинал (как self в Python)",
        "Counter — получает копию, безопасно для чтения",
        "все поля = zero value: id=\"\", batteryPct=0, mission=nil (указатель!), commandsCh=nil (канал!)",
        "(пустая строка), а не паника",
        "читает env: DATABASE_URL, JWT_SECRET, KAFKA_BROKERS...",
        "НЕ оборачивай весь mux в AuthMiddleware — иначе /healthz и /auth/* сломаются",
        "установка Go-плагинов protoc",
        "добавляем PATH к бинарникам из GOPATH",
        "флаги генерации gRPC-stub",
        "исходный файл контракта",
        "REST-клиент: создание заказа (POST /api/v1/orders)",
        "продление сессии: refresh access-токена",
        "ошибка, если API вернул 4xx/5xx",
        "HTTP-запрос к Open-Meteo",
        "событие пришло раньше",
        "сработал таймер — раньше остальных",
        "*Counter — мутирует оригинал (как self в Python)",
        "Counter — получает копию, безопасно для чтения",
        "%w оборачивает err, не теряя его",
    }
)

# Точечные педагогические вставки (pattern → comment). Порядок важен.
PEDAGOGY: list[tuple[re.Pattern[str], str, frozenset[str]]] = [
    # React hooks / Query
    (
        re.compile(r"^export\s+class\s+ApiError\b"),
        "типизированная ошибка REST: code + message из модуля 0",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"^export\s+async\s+function\s+parseApiError\b"),
        "разбирает тело { error: { code, message, details } }",
        frozenset({"typescript", "javascript"}),
    ),
    (
        re.compile(r"^export\s+function\s+getErrorMessage\b"),
        "маппинг code → текст для UI (out_of_stock, conflict…)",
        frozenset({"typescript", "javascript"}),
    ),
    (
        re.compile(r"throw\s+await\s+parseApiError\("),
        "бросаем ApiError вместо сырого текста ответа",
        frozenset({"typescript", "javascript"}),
    ),
    (
        re.compile(r"err\s+instanceof\s+ApiError"),
        "ветка для типизированных ошибок API",
        frozenset({"typescript", "javascript"}),
    ),
    (
        re.compile(r"this\.name\s*=\s*[\"']ApiError[\"']"),
        "имя класса для instanceof и логов",
        frozenset({"typescript", "javascript"}),
    ),
    (
        re.compile(r"^function\s+useOrderStatus\b"),
        "кастомный хук: инкапсулирует useQuery для заказа",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"^export\s+function\s+useAuth\b"),
        "хук читает AuthContext; вне Provider — throw",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"return\s+useQuery\("),
        "TanStack Query: кэш по queryKey + фоновый refetch",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"refetchInterval:\s*\(query\)"),
        "поллинг: остановить при terminal status (delivered/failed)",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"refetchInterval:\s*\d"),
        "интервал поллинга в мс",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"^useEffect\("),
        "side effect; deps [] — только при mount",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"^const\s+\[.*\]\s*=\s*useState\("),
        "локальный UI state (форма, модалка)",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"useContext\(AuthContext\)"),
        "чтение сессии из Context без prop drilling",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"<QueryClientProvider"),
        "провайдер server-state: кэш GET-запросов",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"queryClient\.clear\(\)"),
        "сброс кэша Query при logout — не показывать чужие данные",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"enabled:\s*!!"),
        "useQuery не стартует, пока нет parkingId",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    (
        re.compile(r"useMutation\("),
        "POST/PUT: loading/error через mutation state",
        frozenset({"typescript", "javascript", "tsx"}),
    ),
    # PrometheusRule
    (
        re.compile(r"^kind:\s*PrometheusRule\b"),
        "CRD Prometheus Operator — декларативные alert rules",
        frozenset({"yaml", "yml", "prometheusrule"}),
    ),
    (
        re.compile(r"^kind:\s*ServiceMonitor\b"),
        "CRD: как Prometheus находит Pod'ы для scrape",
        frozenset({"yaml", "yml"}),
    ),
    (
        re.compile(r"release:\s*kube-prometheus-stack"),
        "label release должен совпасть с selector Operator",
        frozenset({"yaml", "yml", "prometheusrule"}),
    ),
    (
        re.compile(r"^\s+-\s+alert:\s+DispatcherKafkaLagHigh"),
        "алерт: consumer lag orders.v1 — Dispatcher не успевает",
        frozenset({"yaml", "yml", "prometheusrule"}),
    ),
    (
        re.compile(r"^\s+-\s+alert:\s+DispatcherNoConnectedDrones"),
        "алерт: нет gRPC-потоков — заказы не назначаются",
        frozenset({"yaml", "yml", "prometheusrule"}),
    ),
    (
        re.compile(r"^\s+for:\s+"),
        "условие должно держаться N минут — против alert fatigue",
        frozenset({"yaml", "yml", "prometheusrule"}),
    ),
    (
        re.compile(r"^\s+runbook:"),
        "пошаговый runbook для on-call (alert → Grafana → logs → verify)",
        frozenset({"yaml", "yml", "prometheusrule"}),
    ),
    (
        re.compile(r"kafka_consumergroup_lag"),
        "PromQL: отставание consumer group от head топика",
        frozenset({"yaml", "yml", "prometheusrule", "promql"}),
    ),
    (
        re.compile(r"dispatcher_connected_drones"),
        "gauge: сколько дронов на gRPC stream прямо сейчас",
        frozenset({"yaml", "yml", "prometheusrule", "promql", "go"}),
    ),
    (
        re.compile(r"^\s+expr:"),
        "PromQL: условие срабатывания алерта",
        frozenset({"yaml", "yml", "prometheusrule"}),
    ),
    (
        re.compile(r"^\s+severity:"),
        "маршрутизация в Alertmanager по уровню",
        frozenset({"yaml", "yml", "prometheusrule"}),
    ),
]

# Преамбула: добавить комментарий только на ключевых строках Go.
PREAMBLE_GO_PEDAGOGY: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^defer\s+"), "отложенный вызов при выходе из функции"),
    (re.compile(r"^if\s+err\s*!="), "проверка ошибки"),
    (re.compile(r"%w"), "%w оборачивает err, не теряя его"),
    (re.compile(r"errors\.Is\("), "это именно «не найдено», а не любая другая ошибка БД"),
    (re.compile(r"^select\s*\{"), "единственная Go-конструкция без прямого аналога в Python"),
    (re.compile(r"case\s+<-ctx\.Done\(\)"), "отмена/таймаут — пришло раньше"),
    (re.compile(r"UnimplementedDroneLinkServer"), "embedding: даёт «заглушки» всех методов интерфейса"),
    (re.compile(r"^a\.mu\.RLock\(\)"), "разрешает параллельное чтение другим RLock-ерам"),
    (re.compile(r"^defer\s+a\.mu\.RUnlock\(\)"), "снимется даже если ниже будет return из середины функции"),
    (re.compile(r"func\s+\(c\s+\*Counter\)\s+Inc"), "*Counter — мутирует оригинал (как self в Python)"),
    (re.compile(r"func\s+\(c\s+Counter\)\s+Value"), "Counter — получает копию, безопасно для чтения"),
    (re.compile(r"^var\s+d\s+Drone"), "все поля = zero value: id=\"\", batteryPct=0, mission=nil (указатель!), commandsCh=nil (канал!)"),
    (re.compile(r"cfg\s*:=\s*config\.Load\(\)"), "читает env: DATABASE_URL, JWT_SECRET, KAFKA_BROKERS..."),
    (re.compile(r"return\s+mux\s+//"), "НЕ оборачивай весь mux в AuthMiddleware — иначе /healthz и /auth/* сломаются"),
]

REGIONS: list[tuple[str, str | None, str]] = [
    ("preamble", None, M0_MARKER),
    ("m12", "## Модуль 12.", "## Модуль 13."),
    ("m13", "## Модуль 13.", "## Модуль 14."),
    ("m14", "## Модуль 14.", "## Сквозной сценарий"),
    ("app_A", "## Приложение A.", "## Приложение B."),
    ("app_B", "## Приложение B.", "## Приложение C."),
    ("app_C", "## Приложение C.", "## Приложение D."),
    ("app_D", "## Приложение D.", "## Приложение E."),
    ("app_E", "## Приложение E.", "## Приложение F."),
    ("app_F", "## Приложение F.", "## Приложение G."),
    ("app_G", "## Приложение G.", "## Приложение I."),
]

# Полезные подписи полей proto — не шум.
PROTO_FIELD_KEEP: frozenset[str] = frozenset(
    {
        "идентификатор дрона в потоке",
        "серийный номер при Hello",
        "максимальная грузоподъёмность",
        "текущий паркинг дрона",
        "координата X, метры",
        "координата Y, метры",
        "заряд батареи, %",
        "статус FSM дрона",
        "метка времени, мс",
        "идентификатор заказа",
        "тип события миссии",
        "детали события",
        "X точки забора",
        "Y точки забора",
        "X точки доставки",
        "Y точки доставки",
        "вес груза, г",
        "паркинг для возврата",
        "текст подтверждения Ack",
        "порог батареи для алерта",
        "заказ в контексте алерта",
        "причина аварийного возврата",
        "версия синтаксиса protobuf",
        "имя пакета proto",
        "путь Go-пакета для сгенерированного кода",
        "gRPC сервис",
        "RPC метод",
    }
)

JSON_FIELD_KEEP: frozenset[str] = frozenset(
    {
        "версия схемы",
        "тип события",
        "идентификатор заказа",
        "идентификатор пользователя",
        "идентификатор товара",
        "паркинг, откуда забирают",
        "вес груза в граммах",
        "координата X точки доставки",
        "координата Y точки доставки",
        "время создания (RFC3339)",
        "статус заказа или дрона",
        "идентификатор дрона",
        "дополнительное описание",
        "время смены статуса",
        "история смен статусов",
        "позиция X на карте",
        "позиция Y на карте",
        "высота в метрах",
        "заряд батареи в процентах",
        "скорость м/с",
        "курс в градусах",
        "время в миллисекундах Unix",
        "дополнительные поля события",
        "длительность полёта в секундах",
        "пройденное расстояние в метрах",
        "израсходовано заряда в процентах",
        "метка времени события",
        "связанный заказ или null",
    }
)

PEDAGOGICAL_TEXTS: frozenset[str] = frozenset(
    c for _, c, _ in PEDAGOGY
).union(
    PREAMBLE_KEEP,
    PROTO_FIELD_KEEP,
    JSON_FIELD_KEEP,
    frozenset(c for _, c in PREAMBLE_GO_PEDAGOGY),
)


@dataclass
class RegionStats:
    blocks: int = 0
    stripped: int = 0
    added: int = 0
    kept: int = 0
    unchanged: int = 0


@dataclass
class RunStats:
    regions: dict[str, RegionStats] = field(default_factory=dict)

    def region(self, name: str) -> RegionStats:
        self.regions.setdefault(name, RegionStats())
        return self.regions[name]


def normalize_lang(tag: str | None) -> str:
    if not tag:
        return ""
    return LANG_ALIASES.get(tag.lower(), tag.lower())


def comment_marker(lang: str) -> str:
    return COMMENT_MARKER.get(lang, "#")


def find_comment_start(line: str, marker: str) -> int | None:
    """Позиция маркера комментария вне строк/шаблонов (на оригинальной строке)."""
    in_sq = in_dq = in_bt = False
    escape = False
    i = 0
    last = -1
    while i < len(line):
        ch = line[i]
        if escape:
            escape = False
            i += 1
            continue
        if ch == "\\" and (in_sq or in_dq or in_bt):
            escape = True
            i += 1
            continue
        if not in_dq and not in_bt and ch == "'":
            in_sq = not in_sq
            i += 1
            continue
        if not in_sq and not in_bt and ch == '"':
            in_dq = not in_dq
            i += 1
            continue
        if not in_sq and not in_dq and ch == "`":
            in_bt = not in_bt
            i += 1
            continue
        if not in_sq and not in_dq and not in_bt:
            if marker == "//" and ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                last = i
            elif marker == "#" and ch == "#":
                last = i
            elif marker == "--" and ch == "-" and i + 1 < len(line) and line[i + 1] == "-":
                last = i
        i += 1
    return last if last >= 0 else None


def split_code_comment(line: str, lang: str) -> tuple[str, str | None]:
    """Возвращает (код, текст_комментария_или_None)."""
    marker = comment_marker(lang)
    idx = find_comment_start(line, marker)
    if idx is None:
        return line.rstrip(), None
    code = line[:idx].rstrip()
    comment = line[idx + len(marker) :].strip()
    return code, comment or None


def is_noise_comment(comment: str, lang: str, region: str) -> bool:
    if comment in NOISE_COMMENTS:
        return True
    if lang == "proto" and comment in PROTO_FIELD_KEEP:
        return False
    if lang == "json" and comment in JSON_FIELD_KEEP:
        return False
    if region == "preamble" and comment in PREAMBLE_KEEP:
        return False
    if comment.startswith("поле ") and lang == "json":
        return True
    if comment.startswith("ключ ") and lang == "yaml":
        return True
    if comment.startswith("поле ") and lang in ("typescript", "javascript", "tsx"):
        return True
    if comment.startswith("объект "):
        return True
    if not CYRILLIC.search(comment):
        return False
    # Остальные кириллические однострочники в приложениях — шум, если не в KEEP.
    if region.startswith("app_") and lang in ("json", "proto", "go", "sql", "python", "bash"):
        return comment not in JSON_FIELD_KEEP and comment not in PROTO_FIELD_KEEP
    return False


def join_comment(code: str, lang: str, comment: str) -> str:
    if not code.strip():
        return comment_marker(lang) + " " + comment
    sep = "  " if lang in ("go", "typescript", "javascript", "json", "proto", "tsx") else " "
    return f"{code.rstrip()}{sep}{comment_marker(lang)} {comment}"


def pedagogical_comment(
    code: str, lang: str, region: str, *, in_prom_rule: bool
) -> str | None:
    stripped = code.strip()
    if not stripped or stripped.startswith("//") or stripped.startswith("#"):
        return None

    for pattern, comment, langs in PEDAGOGY:
        if lang not in langs and normalize_lang(lang) not in langs:
            continue
        if pattern.search(stripped):
            return comment

    if in_prom_rule and lang in ("yaml", "yml", "prometheusrule"):
        pass  # expr/severity covered in PEDAGOGY

    if region == "preamble" and lang == "go":
        for pattern, comment in PREAMBLE_GO_PEDAGOGY:
            if pattern.search(stripped):
                return comment

    return None


def process_line(
    line: str,
    lang: str,
    region: str,
    *,
    in_prom_rule: bool,
    stats: RegionStats,
) -> tuple[str, bool]:
    """Обрабатывает строку; возвращает (новая_строка, in_prom_rule)."""
    raw = line.rstrip("\n")
    ending = "\n" if line.endswith("\n") else ""

    if not raw.strip():
        return line, in_prom_rule

    lang_n = normalize_lang(lang)
    code, comment = split_code_comment(raw, lang_n)

    if re.search(r"kind:\s*PrometheusRule", raw):
        in_prom_rule = True
    elif lang_n in ("yaml", "yml") and re.match(r"^[a-zA-Z]", raw.strip()) and "kind:" in raw and "PrometheusRule" not in raw:
        in_prom_rule = False

    new_code = code
    action: str | None = None

    if comment is not None:
        if comment in PEDAGOGICAL_TEXTS:
            action = "kept"
        elif is_noise_comment(comment, lang_n, region):
            action = "stripped"
        elif region == "preamble" and comment in PREAMBLE_KEEP:
            action = "kept"
        elif lang_n == "proto" and comment in PROTO_FIELD_KEEP:
            action = "kept"
        elif lang_n == "json" and comment in JSON_FIELD_KEEP:
            action = "kept"
        elif region.startswith("app_") and lang_n == "json":
            action = "stripped"
        elif region.startswith("app_") and lang_n == "proto" and comment not in PROTO_FIELD_KEEP:
            action = "stripped"
        else:
            # Неизвестный комментарий — в m12–14 и преамбуле снимаем, если не pedagogical target
            if region in ("m12", "m13", "m14", "preamble") or region.startswith("app_"):
                ped = pedagogical_comment(code, lang_n, region, in_prom_rule=in_prom_rule)
                if ped and comment == ped:
                    action = "kept"
                elif ped:
                    action = "stripped"
                else:
                    action = "stripped"
            else:
                action = "kept"

    if action == "stripped":
        stats.stripped += 1
    elif action == "kept":
        stats.kept += 1
        return raw + ending, in_prom_rule

    ped = pedagogical_comment(new_code, lang_n, region, in_prom_rule=in_prom_rule)
    if ped:
        # Не дублировать, если уже есть тот же комментарий
        if comment != ped:
            stats.added += 1
            return join_comment(new_code, lang_n, ped) + ending, in_prom_rule

    if action == "stripped":
        return new_code + ending, in_prom_rule

    stats.unchanged += 1
    return raw + ending, in_prom_rule


def process_block(body: str, lang: str | None, region: str, stats: RegionStats) -> str:
    lang_n = normalize_lang(lang)
    if lang_n in SKIP_LANGS:
        return body

    lines = body.splitlines(keepends=True)
    out: list[str] = []
    in_prom_rule = False
    for line in lines:
        new_line, in_prom_rule = process_line(
            line, lang_n, region, in_prom_rule=in_prom_rule, stats=stats
        )
        out.append(new_line)

    result = "".join(out)
    if body.endswith("\n") and not result.endswith("\n"):
        result += "\n"
    return result


def process_region(text: str, name: str, start_marker: str | None, end_marker: str, stats: RunStats) -> str:
    start = 0 if start_marker is None else text.index(start_marker)
    end = text.index(end_marker)
    chunk = text[start:end]
    rs = stats.region(name)

    def replacer(match: re.Match[str]) -> str:
        tag = match.group(1)
        body = match.group(2)
        lang = normalize_lang(tag)
        new_body = process_block(body, lang, name, rs)
        rs.blocks += 1
        tag_str = tag if tag else ""
        return f"```{tag_str}\n{new_body}```"

    new_chunk = FENCE_RE.sub(replacer, chunk)
    return text[:start] + new_chunk + text[end:]


def count_comments(text: str, start: int, end: int) -> tuple[int, int]:
    """Строки с кириллическим inline-комментарием / всего непустых строк в блоках."""
    chunk = text[start:end]
    commented = total = 0
    for m in FENCE_RE.finditer(chunk):
        lang = normalize_lang(m.group(1))
        if lang in SKIP_LANGS:
            continue
        for line in m.group(2).splitlines():
            if not line.strip():
                continue
            total += 1
            _, cmt = split_code_comment(line, lang)
            if cmt and CYRILLIC.search(cmt):
                commented += 1
    return commented, total


def verify_utf8(path: Path) -> None:
    path.read_text(encoding="utf-8")


CORRUPTION_MARKER = 'export PATH="$P\n'


def main() -> int:
    if not COURSE.exists():
        print(f"ERROR: not found: {COURSE}", file=sys.stderr)
        return 1

    # Repair truncated fences if a prior buggy run damaged the file.
    if CORRUPTION_MARKER in COURSE.read_text(encoding="utf-8"):
        repair = ROOT / "scripts" / "repair_truncated_fences.py"
        if repair.exists():
            import importlib.util

            spec = importlib.util.spec_from_file_location("repair_truncated_fences", repair)
            mod = importlib.util.module_from_spec(spec)
            assert spec.loader is not None
            spec.loader.exec_module(mod)
            mod.main()

    original = COURSE.read_text(encoding="utf-8")
    text = original
    stats = RunStats()

    bounds: dict[str, tuple[int, int]] = {}
    for name, start_m, end_m in REGIONS:
        if end_m not in text:
            print(f"ERROR: missing end marker for {name}: {end_m!r}", file=sys.stderr)
            return 1
        if start_m is not None and start_m not in text:
            print(f"ERROR: missing start marker for {name}: {start_m!r}", file=sys.stderr)
            return 1
        start = 0 if start_m is None else text.index(start_m)
        end = text.index(end_m)
        bounds[name] = (start, end)

    print("=== До ===")
    before: dict[str, tuple[int, int]] = {}
    for name, (s, e) in bounds.items():
        c, t = count_comments(text, s, e)
        before[name] = (c, t)
        pct = 100.0 * c / t if t else 100.0
        print(f"  {name}: {c}/{t} commented lines ({pct:.1f}%)")

    for name, start_m, end_m in REGIONS:
        text = process_region(text, name, start_m, end_m, stats)

    file_changed = text != original
    if file_changed:
        COURSE.write_text(text, encoding="utf-8")

    verify_utf8(COURSE)
    text = COURSE.read_text(encoding="utf-8")

    print("\n=== После ===")
    total_stripped = total_added = total_kept = 0
    for name, (s, e) in bounds.items():
        c, t = count_comments(text, s, e)
        pct = 100.0 * c / t if t else 100.0
        rs = stats.regions.get(name, RegionStats())
        total_stripped += rs.stripped
        total_added += rs.added
        total_kept += rs.kept
        print(
            f"  {name}: {c}/{t} ({pct:.1f}%) | "
            f"blocks={rs.blocks} stripped={rs.stripped} added={rs.added} kept={rs.kept}"
        )

    changed = file_changed
    print(
        f"\nИтого: file_changed={changed}, stripped={total_stripped}, "
        f"added={total_added}, kept={total_kept}, encoding=utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
