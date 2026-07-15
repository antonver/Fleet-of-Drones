#!/usr/bin/env python3
"""Add simple Russian line comments to code blocks in modules 12–14 and appendices A–G.

Edits drone-delivery-course.md via pathlib UTF-8 only. Does NOT touch modules 0–11,
cross-cutting sections, or appendix I.
"""
from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"

FENCE_RE = re.compile(r"^```(\w+)?\n(.*?)^```", re.MULTILINE | re.DOTALL)
CYRILLIC_RE = re.compile(r"[а-яА-ЯёЁ]")

SECTIONS: list[tuple[str, str, str]] = [
    ("M12", "## Модуль 12.", "## Модуль 13."),
    ("M13", "## Модуль 13.", "## Модуль 14."),
    ("M14", "## Модуль 14.", "## Сквозной сценарий"),
    ("AppA", "## Приложение A.", "## Приложение B."),
    ("AppB", "## Приложение B.", "## Приложение C."),
    ("AppC", "## Приложение C.", "## Приложение D."),
    ("AppD", "## Приложение D.", "## Приложение E."),
    ("AppE", "## Приложение E.", "## Приложение F."),
    ("AppF", "## Приложение F.", "## Приложение G."),
    ("AppG", "## Приложение G.", "## Приложение I."),
]

LANG_ALIASES: dict[str, str] = {
    "ts": "typescript",
    "tsx": "typescript",
    "js": "javascript",
    "yml": "yaml",
    "sh": "bash",
    "shell": "bash",
    "prometheusrule": "yaml",
    "docker": "dockerfile",
    "text": "text",
    "promql": "promql",
}

COMMENT_PREFIX: dict[str, str] = {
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

JSON_FIELD_HINTS: dict[str, str] = {
    "schema_version": "версия схемы",
    "event_id": "UUID события для дедупликации",
    "event_type": "тип события",
    "order_id": "идентификатор заказа",
    "user_id": "идентификатор пользователя",
    "product_id": "идентификатор товара",
    "pickup_parking_id": "паркинг, откуда забирают",
    "weight_g": "вес груза в граммах",
    "dropoff_x": "координата X точки доставки",
    "dropoff_y": "координата Y точки доставки",
    "created_at": "время создания (RFC3339)",
    "status": "статус заказа или дрона",
    "drone_id": "идентификатор дрона",
    "detail": "дополнительное описание",
    "changed_at": "время смены статуса",
    "id": "идентификатор",
    "timeline": "история смен статусов",
    "at": "метка времени",
    "drone_id": "идентификатор дрона",
    "pos_x": "позиция X на карте",
    "pos_y": "позиция Y на карте",
    "altitude_m": "высота в метрах",
    "battery_pct": "заряд батареи в процентах",
    "speed_mps": "скорость м/с",
    "heading_deg": "курс в градусах",
    "ts_unix_ms": "время в миллисекундах Unix",
    "payload": "дополнительные поля события",
    "flight_duration_sec": "длительность полёта в секундах",
    "distance_m": "пройденное расстояние в метрах",
    "battery_used_pct": "израсходовано заряда в процентах",
    "ts": "метка времени события",
    "order_id": "связанный заказ или null",
}

YAML_KEY_HINTS: dict[str, str] = {
    "apiVersion": "версия API Kubernetes/CRD",
    "kind": "тип ресурса",
    "metadata": "имя, namespace, labels",
    "name": "имя ресурса",
    "namespace": "namespace в кластере",
    "labels": "метки для selector",
    "release": "label для Prometheus Operator",
    "spec": "желаемое состояние ресурса",
    "selector": "как найти Pod'ы для scrape",
    "matchLabels": "набор label для selector",
    "endpoints": "куда Prometheus стучится",
    "port": "имя порта в Service",
    "interval": "интервал scrape",
    "path": "HTTP path метрик",
    "groups": "группа правил алертов",
    "rules": "список alert rules",
    "alert": "имя алерта",
    "expr": "PromQL выражение",
    "for": "сколько держится условие",
    "severity": "уровень: warning/critical",
    "service": "сервис-источник",
    "annotations": "текст для on-call",
    "summary": "краткое описание алерта",
    "description": "детали с шаблонами {{ $value }}",
    "runbook_url": "ссылка на runbook",
    "runbook": "пошаговый runbook",
    "receivers": "откуда Collector принимает OTLP",
    "otlp": "OpenTelemetry Protocol",
    "protocols": "gRPC/HTTP endpoints",
    "grpc": "gRPC listener",
    "http": "HTTP listener",
    "endpoint": "адрес:порт",
    "processors": "обработка перед экспортом",
    "batch": "пакетная отправка",
    "memory_limiter": "ограничение памяти Collector",
    "check_interval": "как часто проверять лимит",
    "limit_mib": "лимит памяти в MiB",
    "exporters": "куда отдавать телеметрию",
    "tls": "настройки TLS",
    "insecure": "без проверки сертификата (dev)",
    "pipelines": "связка receivers→processors→exporters",
    "traces": "pipeline трейсов",
    "metrics": "pipeline метрик",
}


@dataclass
class Stats:
    sections: dict[str, dict[str, int]] = field(default_factory=dict)

    def bump(self, section: str, key: str, n: int = 1) -> None:
        self.sections.setdefault(section, {})
        self.sections[section][key] = self.sections[section].get(key, 0) + n


def normalize_lang(tag: str | None) -> str:
    if not tag:
        return ""
    return LANG_ALIASES.get(tag.lower(), tag.lower())


def comment_marker(lang: str) -> str:
    return COMMENT_PREFIX.get(lang, "#")


def is_full_line_comment(lang: str, line: str) -> bool:
    stripped = line.lstrip()
    marker = comment_marker(lang)
    if stripped.startswith(marker):
        return True
    if lang == "python" and stripped.startswith('"""'):
        return True
    if lang == "typescript" and stripped.startswith("{/*"):
        return True
    return False


GENERIC_COMMENTS = frozenset(
    {
        "строка кода",
        "синтаксическая скобка",
        "закрытие блока",
        "начало блока",
        "закрытие выражения",
        "граница объекта JSON",
        "конец JSON-объекта",
        "пояснительная строка",
        "переменная access-токена",
        "поле / аргумент",
    }
)


def has_russian_trailing_comment(lang: str, line: str) -> bool:
    marker = comment_marker(lang)
    # strip strings roughly — good enough for course snippets
    simplified = re.sub(r'"(?:\\.|[^"\\])*"', '""', line)
    simplified = re.sub(r"'(?:\\.|[^'\\])*'", "''", simplified)
    idx = simplified.rfind(marker)
    if idx == -1:
        return False
    tail = line[idx + len(marker) :].strip()
    if not CYRILLIC_RE.search(tail):
        return False
    # allow upgrading weak auto-comments
    if tail in GENERIC_COMMENTS:
        return False
    return True


def strip_code_part(lang: str, line: str) -> str:
    marker = comment_marker(lang)
    simplified = re.sub(r'"(?:\\.|[^"\\])*"', '""', line)
    simplified = re.sub(r"'(?:\\.|[^'\\])*'", "''", simplified)
    idx = simplified.rfind(marker)
    if idx == -1:
        return line.rstrip()
    return line[:idx].rstrip()


def describe_line(lang: str, line: str, line_no: int) -> str:
    code = strip_code_part(lang, line).strip()
    if not code:
        return "пустая строка"

    # JSON keys
    if lang == "json":
        m = re.match(r'^"([^"]+)"\s*:', code)
        if m:
            key = m.group(1)
            if key in JSON_FIELD_HINTS:
                return JSON_FIELD_HINTS[key]
            return f"поле {key}"
        if code in ("{", "}", "[", "]", "},"):
            return "граница объекта JSON"
        if code.endswith("{") or code == "{":
            return "начало JSON-объекта"
        if code in ("}", "},"):
            return "конец JSON-объекта"

    # YAML
    if lang == "yaml":
        if re.match(r"^-\s+alert:", code):
            return "правило алерта Prometheus"
        if re.match(r"^-\s+", code):
            return "элемент списка"
        m = re.match(r"^([A-Za-z0-9_.-]+)\s*:", code)
        if m:
            key = m.group(1)
            if key in YAML_KEY_HINTS:
                return YAML_KEY_HINTS[key]
            return f"ключ {key}"
        if code.startswith("|") or code.endswith("|"):
            return "многострочное значение"
        if re.match(r"^\s+\S", line) and ":" not in code:
            return "продолжение многострочного блока"

    # SQL
    if lang == "sql":
        upper = code.upper()
        if upper.startswith("CREATE TABLE"):
            return "создание таблицы"
        if upper.startswith("PRIMARY KEY"):
            return "составной первичный ключ"
        if code.startswith("--"):
            return "комментарий к схеме"

    # Proto
    if lang == "proto":
        if code.startswith("syntax"):
            return "версия синтаксиса protobuf"
        if code.startswith("package"):
            return "имя пакета proto"
        if code.startswith("option go_package"):
            return "путь Go-пакета для сгенерированного кода"
        if code.startswith("service"):
            return "gRPC сервис"
        if code.startswith("rpc"):
            return "RPC метод"
        if code.startswith("message"):
            return "сообщение protobuf"
        if re.match(r"^\s*(string|int32|int64|bool|double|float)\s+", code):
            return "поле сообщения"
        if code in ("{", "}"):
            return "граница блока proto"

    # PromQL
    if lang == "promql":
        if "histogram_quantile" in code:
            return "квантиль латентности из histogram bucket"
        if "rate(" in code:
            return "скорость изменения counter за интервал"
        if "sum(" in code:
            return "суммирование series"
        if "by (" in code:
            return "группировка по label"
        return "выражение PromQL"

    # TypeScript / React field lines
    if lang in ("typescript", "javascript"):
        m = re.match(r"^(\w+):\s*\(", code)
        if m:
            names = {
                "login": "метод входа в сессию",
                "logout": "метод выхода из сессии",
                "user": "текущий пользователь или null",
                "isBootstrapping": "идёт проверка сессии после F5",
            }
            return names.get(m.group(1), f"поле {m.group(1)}")
        m = re.match(r"^(\w+):\s*\{", code)
        if m:
            return f"объект {m.group(1)}"
        m = re.match(r"^(\w+):\s*", code)
        if m and (code.endswith(",") or code.endswith(";")):
            names = {
                "isBootstrapping": "флаг: идёт проверка сессии после F5",
                "user": "текущий пользователь или null",
            }
            return names.get(m.group(1), f"поле {m.group(1)}")
        if code == "{children}":
            return "дочерние компоненты внутри Provider"
        if re.match(r"^set\w+\(", code):
            return "обновление React state"
        if re.match(r"^setAccessToken\(", code):
            return "сохранить access-токен в памяти"
        if re.match(r"^navigate\(", code):
            return "переход на другой маршрут"
        if re.match(r"^refreshTokens\(\)", code):
            return "обновить access по refresh-токену"
        if re.match(r"^fetchMe\(", code):
            return "загрузить профиль GET /users/me"
        if re.match(r"^apiLogin\(", code):
            return "POST /auth/login"
        if re.match(r"^apiLogout\(", code):
            return "POST /auth/logout"
        if re.match(r"^useContext\(", code):
            return "чтение React Context"
        if "res.status" in code and "??" in code:
            return "поле ошибки API с fallback"
        if code.endswith(");") and "new ApiError" in code:
            return "собрать типизированную ошибку API"
        if code.endswith("[]);"):
            return "пустой массив зависимостей useEffect"
        if code.endswith("}, []);"):
            return "эффект только при монтировании"

    # Pattern rules (order matters)
    rules: list[tuple[str, str]] = [
        (r"^import\s+", "импорт модуля"),
        (r"^export\s+(async\s+)?function", "экспорт функции"),
        (r"^export\s+default\s+function", "главный компонент по умолчанию"),
        (r"^export\s+default\s+", "экспорт по умолчанию"),
        (r"^export\s+(class|type|const|function)", "экспорт для других файлов"),
        (r"^export\s+\{", "реэкспорт символов"),
        (r"^type\s+\w+", "объявление типа TypeScript"),
        (r"^interface\s+", "интерфейс TypeScript"),
        (r"^class\s+", "класс"),
        (r"^const\s+\w+\s*=\s*new\s+QueryClient", "создание клиента TanStack Query"),
        (r"^const\s+qc\s*=", "клиент кэша запросов"),
        (r"^const\s+\[", "деструктуризация state из useState"),
        (r"^const\s+\w+\s*=\s*useQueryClient", "хук QueryClient из контекста"),
        (r"^const\s+\w+\s*=\s*useNavigate", "хук навигации react-router"),
        (r"^const\s+", "константа"),
        (r"^let\s+", "переменная access-токена"),
        (r"^function\s+use", "пользовательский React-хук"),
        (r"^function\s+", "объявление функции"),
        (r"^async\s+function", "асинхронная функция"),
        (r"^@\w+", "декоратор FastAPI/роута"),
        (r"^useEffect\(", "эффект при монтировании/изменении deps"),
        (r"^return\s+useQuery\(", "хук запроса с поллингом"),
        (r"^return\s+useQuery", "возврат результата useQuery"),
        (r"^return\s*\($", "возврат JSX"),
        (r"^return\s+<", "возврат JSX-разметки"),
        (r"^return\s+Response", "HTTP-ответ с телом метрик"),
        (r"^return\s+api<", "вызов REST API"),
        (r"^return\s+", "возврат значения"),
        (r"^if\s*\(!ctx\)", "проверка: хук вне Provider"),
        (r"^if\s*\(!res\.ok\)", "ошибка HTTP — бросаем ApiError"),
        (r"^if\s*\(err\s+instanceof", "ветка обработки типа ошибки"),
        (r"^if\s*\(accessToken\)", "добавляем Bearer, если токен есть"),
        (r"^if\s*\(res\.status\s*===\s*401\)", "пробуем refresh при 401"),
        (r"^if\s*\(res\.status\s*===\s*204\)", "пустой ответ 204 No Content"),
        (r"^if\s*\(", "условная ветка"),
        (r"^try\s*\{", "попытка разобрать JSON тела ошибки"),
        (r"^catch\s*\{", "тело ответа не JSON"),
        (r"^throw\s+new\s+Error", "явная ошибка использования хука"),
        (r"^throw\s+", "пробрасываем ошибку"),
        (r"^await\s+", "ожидание асинхронной операции"),
        (r"^\.then\(", "цепочка Promise"),
        (r"^\.finally\(", "завершение bootstrap независимо от исхода"),
        (r"^ReactDOM\.createRoot", "монтирование React в DOM"),
        (r"^<React\.StrictMode>", "строгий режим React"),
        (r"^<QueryClientProvider", "провайдер TanStack Query"),
        (r"^<AuthProvider>", "провайдер сессии"),
        (r"^<BrowserRouter>", "клиентский роутер"),
        (r"^<App\s*/>", "корневой компонент приложения"),
        (r"^<AuthContext\.Provider", "контекст auth для потомков"),
        (r"^<ErrorBoundary>", "ловим падения рендера"),
        (r"^<Routes>", "таблица маршрутов"),
        (r"^<Route\s+", "один маршрут"),
        (r"^<RequireAuth", "защита маршрута авторизацией"),
        (r"^<Navigate\s+", "редирект react-router"),
        (r"^<svg\b", "SVG-холст карты"),
        (r"^<rect\b", "прямоугольник паркинга"),
        (r"^<circle\b", "маркер дрона"),
        (r"^</", "закрывающий JSX-тег"),
        (r"^\}\);$", "закрытие вызова createRoot"),
        (r"^\)\);$", "закрытие JSX и render"),
        (r"^\}\)$", "закрытие объекта/вызова"),
        (r"^\}$", "закрытие блока"),
        (r"^\{$", "начало блока"),
        (r"^\};$", "конец стрелочной/async функции"),
        (r"^\),$", "закрытие аргументов с запятой"),
        (r"^\)$", "закрытие выражения"),
        (r"^\);$", "конец выражения/return"),
        (r"^\],$", "конец массива в объекте"),
        (r"^fill=", "цвет SVG-элемента"),
        (r"^key=", "React key для списка"),
        (r"^cx=", "координата X круга"),
        (r"^cy=", "координата Y круга"),
        (r"^r=", "радиус маркера"),
        (r"^x=", "координата X rect"),
        (r"^y=", "координата Y rect"),
        (r"^width=", "ширина rect"),
        (r"^height=", "высота rect"),
        (r"^className=", "CSS-класс Tailwind"),
        (r"^viewBox=", "система координат SVG"),
        (r"^role=", "ARIA role для a11y"),
        (r"^aria-label=", "подпись для скринридера"),
        (r"^element=\{", "страница маршрута"),
        (r"^path=", "URL маршрута"),
        (r"^client=\{qc\}", "передать QueryClient в провайдер"),
        (r"^plugins:", "плагины Vite"),
        (r"^idempotency_key:", "ключ идемпотентности заказа"),
        (r"^product_id:", "ID товара в теле POST"),
        (r"^dropoff_[xy]:", "координаты доставки"),
        (r"^crypto\.randomUUID", "уникальный idempotency key"),
        (r"^super\(", "вызов конструктора Error"),
        (r"^this\.name\s*=", "имя класса ошибки"),
        (r"^headers\.set\(", "установка HTTP-заголовка"),
        (r"^body\.error", "чтение полей ошибки API"),
        (r"^queryKey:", "ключ кэша Query"),
        (r"^queryFn:", "функция загрузки данных"),
        (r"^refetchInterval:", "интервал поллинга"),
        (r"^enabled:", "запускать запрос только при условии"),
        (r"^method:\s*\"POST\"", "HTTP POST"),
        (r"^body:\s*JSON\.stringify", "тело запроса в JSON"),
        (r"^plugins:\s*\[react\(\)\]", "плагин React для Vite"),
        (r"^server:\s*\{", "настройки dev-сервера Vite"),
        (r"^proxy:\s*\{", "прокси /api на backend"),
        (r"^defineConfig\(", "конфигурация Vite"),
        (r"^FROM\s+", "базовый образ Docker"),
        (r"^WORKDIR\s+", "рабочая директория в образе"),
        (r"^COPY\s+", "копирование файлов в образ"),
        (r"^RUN\s+", "команда сборки в образе"),
        (r"^go get\s+", "добавить Go-зависимость"),
        (r"^mux\.Handle\(", "регистрация HTTP handler"),
        (r"^prometheus\.NewCounterVec", "счётчик Prometheus с label"),
        (r"^prometheus\.NewGauge", "gauge — текущее значение"),
        (r"^prometheus\.NewHistogramVec", "histogram латентности"),
        (r"^prometheus\.MustRegister", "регистрация метрик"),
        (r"^func init\(\)", "инициализация при старте пакета"),
        (r"^func \(c \*", "метод consumer/handler"),
        (r"^func\s+", "функция Go"),
        (r"^var\s+", "объявление переменных/метрик"),
        (r"^logger\.InfoContext", "структурированный лог"),
        (r"^slog\.String", "поле structured log"),
        (r"^json\.Unmarshal", "десериализация JSON"),
        (r"^for\s+,", "цикл по заголовкам Kafka"),
        (r"^for\s+", "цикл"),
        (r"^span\s*:=", "текущий span из контекста"),
        (r"^msg\.Headers\s*=", "добавляем traceparent в Kafka"),
        (r"^ctx\s*=", "восстанавливаем trace-контекст"),
        (r"^PREDICT_", "метрика ML inference"),
        (r"^app\s*=\s*FastAPI", "приложение FastAPI"),
        (r"^curl\s+", "проверка через HTTP API"),
        (r"^kubectl\s+", "команда kubectl"),
        (r"^kcat\s+", "чтение/запись Kafka из CLI"),
        (r"^argocd\s+", "статус ArgoCD приложения"),
        (r"^python\s+", "запуск Python-скрипта"),
        (r"^\d+\.\s+", "шаг сценария"),
        (r"^\[Span:", "узел дерева трейса"),
        (r"^traceparent:", "пример заголовка W3C Trace Context"),
        (r"^┌", "начало ASCII-схемы"),
        (r"^│", "вертикаль границы схемы"),
        (r"^└", "нижняя ветка схемы"),
        (r"^├", "ветвление схемы"),
        (r"^─+►", "стрелка потока данных"),
        (r"^dispatcher_", "метрика dispatcher"),
        (r"^kafka_", "метрика Kafka"),
        (r"^http_request_", "метрика HTTP"),
        (r"^\s*└──", "дочерний span в цепочке"),
        (r"^\s*│\s+│", "пояснение полей traceparent"),
        (r"^# В каждом", "установка client_golang"),
        (r"^# \d+\.", "нумерованная проверка чекпоинта"),
        (r"^# Порядок", "порядок колонок фич"),
        (r"^zones\s*=", "список зон для погоды"),
        (r"^client\s*=", "клиент ClickHouse"),
        (r"^rows\s*=", "накопитель строк для insert"),
        (r"^r\s*=\s*requests\.get", "HTTP-запрос к Open-Meteo"),
        (r"^r\.raise_for_status", "ошибка, если API вернул 4xx/5xx"),
        (r"^data\s*=", "разбор JSON ответа"),
        (r"^client\.insert", "вставка погоды в ClickHouse"),
        (r"^import requests", "HTTP-клиент"),
        (r"^import clickhouse_connect", "драйвер ClickHouse"),
    ]

    for pattern, desc in rules:
        if re.search(pattern, code):
            return desc

    # Bash/dockerfile generic
    if lang in ("bash", "dockerfile"):
        if code.startswith("#"):
            return "пояснение в shell"
        return "команда shell"

    # Braces only
    if code in ("{", "}", "(", ")", ");", "),", "};"):
        return "синтаксическая скобка"

    # Fallback by first token
    token = re.split(r"\s+", code)[0]
    token = token.strip("<>.,;")
    fallbacks = {
        "public": "модификатор доступа",
        "private": "приватное поле",
        "readonly": "только для чтения",
        "constructor": "конструктор класса",
        "default": "значение по умолчанию",
        "case": "ветка switch",
        "break": "выход из switch",
        "continue": "следующая итерация",
        "else": "ветка else",
        "switch": "переключатель",
        "case": "case в switch",
        "new": "создание объекта",
        "nil": "нулевое значение Go",
        "true": "логическое true",
        "false": "логическое false",
        "null": "пустое значение",
        "undefined": "нет значения",
        "buckets:": "границы histogram",
        "Buckets:": "границы histogram",
        "Help:": "описание метрики",
        "Name:": "имя метрики Prometheus",
        "[]string": "срез строк label",
        "prometheus.CounterOpts": "опции counter",
        "prometheus.GaugeOpts": "опции gauge",
        "prometheus.HistogramOpts": "опции histogram",
        "buckets=": "границы histogram",
        "media_type=": "Content-Type ответа",
        "endpoint": "адрес экспортера",
        "order_id:": "поле proto",
        "pickup_x:": "координата pickup",
        "weight_g:": "вес в граммах",
    }
    if token in fallbacks:
        return fallbacks[token]

    if lang == "text" or lang == "":
        if "→" in code or "->" in code:
            return "шаг потока данных"
        if "MVP" in code or "Модули" in code:
            return "ветка roadmap"
        return "пояснительная строка"

    return "строка кода"


def add_inline_comment(lang: str, line: str, comment: str) -> str:
    marker = comment_marker(lang)
    base = strip_code_part(lang, line)
    if not base.strip():
        return line
    sep = "  " if lang in ("go", "typescript", "javascript", "json", "proto") else " "
    return f"{base.rstrip()}{sep}{marker} {comment}"


def comment_codeblock(lang: str, body: str, section: str, stats: Stats) -> str:
    lang = normalize_lang(lang)
    lines = body.splitlines(keepends=True)
    out: list[str] = []
    for i, raw in enumerate(lines):
        line = raw.rstrip("\n")
        ending = "\n" if raw.endswith("\n") else ""

        if not line.strip():
            out.append(raw)
            continue
        if is_full_line_comment(lang, line):
            out.append(raw)
            stats.bump(section, "skipped_existing")
            continue
        if has_russian_trailing_comment(lang, line):
            out.append(raw)
            stats.bump(section, "skipped_existing")
            continue

        desc = describe_line(lang, line, i + 1)
        commented = add_inline_comment(lang, line, desc)
        out.append(commented + ending)
        stats.bump(section, "lines_commented")

    result = "".join(out)
    if body.endswith("\n") and not result.endswith("\n"):
        result += "\n"
    return result


def process_section(text: str, name: str, start_marker: str, end_marker: str, stats: Stats) -> str:
    start = text.index(start_marker)
    end = text.index(end_marker)
    chunk = text[start:end]

    def replacer(match: re.Match[str]) -> str:
        tag = match.group(1)
        body = match.group(2)
        lang = normalize_lang(tag)
        new_body = comment_codeblock(lang, body, name, stats)
        tag_str = tag if tag else ""
        return f"```{tag_str}\n{new_body}```"

    new_chunk = FENCE_RE.sub(replacer, chunk)
    stats.bump(name, "blocks", len(FENCE_RE.findall(chunk)))
    return text[:start] + new_chunk + text[end:]


def verify_utf8(path: Path) -> None:
    path.read_text(encoding="utf-8")


def verify_file_encoding(path: Path) -> str:
    return subprocess.run(
        ["file", "-I", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def main() -> int:
    if not COURSE.exists():
        print(f"ERROR: not found: {COURSE}", file=sys.stderr)
        return 1

    text = COURSE.read_text(encoding="utf-8")
    stats = Stats()

    # Safety: ensure we never start before module 12
    m11_end = text.index("## Модуль 12.")
    m0 = text.index("## Модуль 0.")
    if m11_end <= m0:
        print("ERROR: module boundary sanity check failed", file=sys.stderr)
        return 1

    for name, start_m, end_m in SECTIONS:
        if start_m not in text or end_m not in text:
            print(f"ERROR: missing marker for {name}: {start_m!r} / {end_m!r}", file=sys.stderr)
            return 1
        text = process_section(text, name, start_m, end_m, stats)

    COURSE.write_text(text, encoding="utf-8")
    verify_utf8(COURSE)
    file_info = verify_file_encoding(COURSE)

    print("comment_m12_m14.py — done")
    print(f"  file: {COURSE}")
    print(f"  charset: {file_info}")
    print("  per section:")
    total_commented = 0
    total_blocks = 0
    for name, _, _ in SECTIONS:
        s = stats.sections.get(name, {})
        blocks = s.get("blocks", 0)
        commented = s.get("lines_commented", 0)
        skipped = s.get("skipped_existing", 0)
        total_commented += commented
        total_blocks += blocks
        print(f"    {name}: blocks={blocks}, lines_commented={commented}, skipped={skipped}")
    print(f"  totals: blocks={total_blocks}, lines_commented={total_commented}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
