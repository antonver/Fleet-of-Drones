#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Upgrade code comments in course modules 6–8: strip noise, add sparse WHY comments.

Focus: proto field numbers, gRPC bidi stream, FSM transitions, K8s YAML gotchas.
YAML — only non-obvious keys (imagePullPolicy, readiness vs liveness, headless Service…).
Idempotent, UTF-8.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"

MARKERS = {
    6: "## Модуль 6. gRPC-протокол Dispatcher ↔ Drone",
    7: "## Модуль 7. Drone Simulator Service: физика, батарея, состояние",
    8: "## Модуль 8. Kubernetes: деплой всей системы в Kind",
    9: "## Модуль 9. ClickHouse: аналитическое хранилище событий",
}

FENCE_OPEN = re.compile(r"^```(\w+)?\s*$")
CYRILLIC = re.compile(r"[а-яА-ЯёЁ]")

SUPPORTED_LANGS = frozenset(
    {"go", "proto", "bash", "sh", "yaml", "yml", "makefile", "dockerfile"}
)

# --- noise from scripts/comment_m6_m8.py (WHAT, not WHY) -------------------

NOISE_EXACT = frozenset(
    {
        "строка Go-кода",
        "конец блока",
        "условие",
        "возврат значения",
        "цикл",
        "ветка select/switch",
        "ветка по умолчанию",
        "переключатель по состоянию",
        "выбор по каналам",
        "отложенный вызов",
        "запуск горутины",
        "импорт зависимостей",
        "объявление пакета",
        "константы",
        "создание канала",
        "логирование",
        "начало блока",
        "конец списка аргументов",
        "начало списка аргументов",
        "строка proto-определения",
        "конец сообщения/сервиса",
        "поле манифеста Kubernetes",
        "метаданные ресурса",
        "желаемое состояние ресурса",
        "пространство имён drone-delivery",
        "селектор подов",
        "метки для выбора подов",
        "шаблон Pod",
        "метки пода",
        "список контейнеров",
        "порты Service/контейнера",
        "вложенная секция манифеста",
        "разделитель YAML-документов",
        "команда shell",
        "продолжение команды на следующей строке",
        "HTTP-запрос для проверки",
        "список ресурсов в кластере",
        "отладка gRPC без клиента",
        "генерация Go-кода из .proto",
        "применение манифестов",
        "логи телеметрии dispatcher",
        "последний статус заказа",
        "флаги генерации gRPC-stub",
        "исходный файл контракта",
        "номера 1/2 зафиксированы в контракте",
        "returning = летим на parkingPos (нормально или после low_battery)",
    }
)

NOISE_PREFIXES = (
    "объявление типа ",
    "метод ",
    "функция ",
    "gRPC-сервис ",
    "RPC-метод ",
    "сообщение ",
    "версия синтаксиса protobuf",
    "пакет protobuf",
    "путь Go-пакета для codegen",
    "вариант oneof",
    "поле ",
    "идентификатор ",
    "координата ",
    "координаты ",
    "заряд батареи",
    "тип события миссии",
    "статус FSM дрона",
    "метка времени",
    "максимальная грузоподъёмность",
    "текущий паркинг",
    "вес груза",
    "команда возврата на базу",
    "текст подтверждения",
    "серийный номер дрона",
    "детали события",
    "прослушивание TCP-порта",
    "создание gRPC-сервера",
    "регистрация gRPC-сервиса",
    "включение gRPC reflection",
    "настройка keepalive",
    "чтение из gRPC-потока",
    "отправка в gRPC-поток",
    "телеметрия дрона",
    "событие миссии",
    "приветствие при подключении",
    "канал команд actor",
    "уровень заряда батареи",
    "состояние idle",
    "состояние полёта",
    "состояние зарядки",
    "состояние поломки",
    "движение к целевой точке",
    "расстояние в метрах",
    "тикер фиксированного шага",
    "таймаут контекста",
    "ошибка gRPC status",
    "код gRPC-ошибки",
    "встраивание заглушки",
    "версия API Kubernetes",
    "тип: ",
    "тип ресурса Kubernetes",
    "число реплик",
    "контейнер ",
    "образ из локального Kind registry",
    "переменные из ConfigMap",
    "ссылка на ConfigMap",
    "ссылка на Secret",
    "проверка готовности принимать трафик",
    "проверка живости контейнера",
    "HTTP-проверка здоровья",
    "requests/limits CPU",
    "ресурсы для scheduler",
    "верхняя граница ресурсов",
    "ключи ConfigMap",
    "адрес ",
    "настройки подключения",
    "строка подключения",
    "URL backend",
    "минимальный заряд",
    "правила маршрутизации",
    "класс Ingress",
    "аннотации Ingress",
    "правило переписывания",
    "путь URL",
    "тип сопоставления пути",
    "эндпоинт проверки",
    "манифест в сборке Kustomize",
)


def _is_noise(segment: str) -> bool:
    s = segment.strip()
    if not s:
        return True
    if s in NOISE_EXACT:
        return True
    return any(s.startswith(p) for p in NOISE_PREFIXES)


def _segments(tail: str) -> list[str]:
    return [p.strip() for p in re.split(r"[;—]", tail) if p.strip()]


def _tail_has_noise(tail: str) -> bool:
    return any(_is_noise(s) for s in _segments(tail))


def _clean_tail(tail: str) -> str | None:
    """Remove noise segments; None = drop comment entirely."""
    kept = [s for s in _segments(tail) if not _is_noise(s)]
    if not kept:
        return None
    return " — ".join(kept)


def _normalize_multi_comments(line: str, marker: str) -> str:
    """Collapse accidental duplicate inline comments from repeated script runs."""
    if line.count(marker) < 2:
        return line
    code = line.split(marker, 1)[0].rstrip()
    tails = [t.strip() for t in line.split(marker)[1:] if t.strip()]
    if not tails:
        return code
    best = max(tails, key=len)
    best = re.sub(r"\s+", " ", best).strip()
    return f"{code}{marker} {best}"


def strip_inline(line: str, marker: str) -> str:
    if marker not in line:
        return line
    code, tail = line.split(marker, 1)
    if not code.strip():
        return line
    if not CYRILLIC.search(tail):
        return line
    if not _tail_has_noise(tail):
        return line  # idempotent: leave pedagogical comments unchanged
    cleaned = _clean_tail(tail)
    if cleaned is None:
        return code.rstrip()
    return f"{code.rstrip()}{marker} {cleaned}"


def strip_full_line(line: str, lang: str) -> str:
    stripped = line.strip()
    if lang in ("go", "proto") and stripped.startswith("//"):
        if not CYRILLIC.search(stripped):
            return line
        body = stripped[2:].strip()
        if not _tail_has_noise(body):
            return line
        cleaned = _clean_tail(body)
        return f"// {cleaned}" if cleaned else ""
    if lang in ("bash", "sh") and stripped.startswith("#"):
        if not CYRILLIC.search(stripped):
            return line
        body = stripped.lstrip("#").strip()
        if not _tail_has_noise(body):
            return line
        cleaned = _clean_tail(body)
        return f"# {cleaned}" if cleaned else ""
    return line


def strip_block(body: list[str], lang: str) -> list[str]:
    out: list[str] = []
    for line in body:
        if lang in ("go", "proto"):
            line = _normalize_multi_comments(line, "  // ")
            if line.strip().startswith("//"):
                cleaned = strip_full_line(line, lang)
                if cleaned:
                    out.append(cleaned)
                continue
            out.append(strip_inline(line, "  // "))
        elif lang in ("yaml", "yml", "bash", "sh"):
            line = _normalize_multi_comments(line, "  # ")
            if lang in ("bash", "sh") and line.strip().startswith("#"):
                cleaned = strip_full_line(line, lang)
                if cleaned:
                    out.append(cleaned)
                continue
            out.append(strip_inline(line, "  # "))
        else:
            out.append(line)
    return out


# --- pedagogical WHY comments -------------------------------------------------

def _has_inline_comment(line: str, lang: str) -> bool:
    if lang in ("go", "proto"):
        parts = line.split("//", 1)
        return len(parts) == 2 and parts[0].strip() != ""
    if lang in ("yaml", "yml", "bash", "sh"):
        parts = line.split("#", 1)
        return len(parts) == 2 and parts[0].strip() != ""
    return False


def _annotate(line: str, comment: str, lang: str) -> str:
    if _has_inline_comment(line, lang):
        return line
    base = line.rstrip()
    if lang in ("go", "proto"):
        return f"{base}  // {comment}"
    return f"{base}  # {comment}"


def _match_rules(stripped: str, rules: list[tuple[str, str]]) -> str | None:
    for pattern, text in rules:
        if re.search(pattern, stripped):
            return text
    return None


PROTO_RULES: list[tuple[str, str]] = [
    (
        r"^rpc\s+Connect\s*\(\s*stream\s+DroneMessage\s*\)\s+returns\s*\(\s*stream\s+DispatcherMessage\s*\)",
        "bidi stream: один TCP на всё время жизни дрона — телеметрия и команды в обе стороны",
    ),
    (r"^oneof\s+payload", "в wire попадает ровно одна ветка; в Go — type switch по Payload"),
    (
        r"string\s+drone_id\s*=\s*1\b",
        "= 1 навсегда: после релиза номер поля не переиспользуют, только добавляют новые",
    ),
    (r"^reserved\s", "зарезервированные номера — чтобы старые клиенты не читали удалённые поля как мусор"),
    (
        r"string\s+status\s*=\s*4\b",
        "строковый FSM-state: idle|assigned|flying_to_pickup|flying_to_dropoff|returning|charging|broken",
    ),
]

GO_GRPC_RULES: list[tuple[str, str]] = [
    (
        r"dronepb\.UnimplementedDroneLinkServer",
        "встраивание заглушки: новые RPC в proto не ломают старый бинарь до реализации метода",
    ),
    (
        r"reflection\.Register",
        "dev only: grpcurl list/describe без своего клиента",
    ),
    (
        r"grpc\.KeepaliveParams|WithKeepaliveParams",
        "без keepalive NAT/LB рвёт idle bidi-stream ~60 с — дрон «отваливается» молча",
    ),
    (
        r"func\s+\([^)]+\)\s+Connect\s*\(",
        "bidi handler: reader и writer в разных горутинах, иначе Recv блокирует Send",
    ),
    (
        r"first,\s*err\s*:=\s*stream\.Recv\(\)",
        "первое сообщение — Hello; без него Dispatcher не знает drone_id и не откроет outbound",
    ),
    (
        r"make\(chan\s+\*dronepb\.DispatcherMessage",
        "outbound-канал: SendMission пишет сюда, writer-goroutine шлёт в stream — Recv не блокируется",
    ),
    (
        r"for\s+msg\s*:=\s*range\s+outbound",
        "writer goroutine: единственное место stream.Send для команд",
    ),
    (
        r"return\s+status\.Error\(codes\.InvalidArgument,\s*\"expected Hello first\"\)",
        "жёсткий контракт handshake — иначе в реестре висят «анонимные» stream'ы",
    ),
    (
        r"case\s+<-time\.After\(time\.Second\)",
        "таймаут на полный outbound-канал: лучше ошибка, чем вечное ожидание Mission",
    ),
    (
        r"stub\.Connect\(ctx\)",
        "дрон — gRPC client: dial-out к Dispatcher, не слушает входящие",
    ),
    (
        r"PermitWithoutStream:\s*true",
        "keepalive ping даже без активных RPC — важно для долгоживущего bidi Connect",
    ),
]

GO_FSM_RULES: list[tuple[str, str]] = [
    (
        r"^type\s+State\s+string",
        "string, не iota: в Telemetry.status и Kafka уходят те же литералы, что в Приложении E",
    ),
    (
        r"commandsCh\s+chan\s+any",
        "единственный вход команд в actor — весь mutable state только в Run(), без mutex",
    ),
    (
        r"d\.state\s*=\s*StateFlyingToPickup",
        "переход idle/assigned → полёт к точке забора по событию Mission",
    ),
    (
        r"SendMissionEvent\([^,]+,\s*\"picked_up\"",
        "событие picked_up — сигнал backend через Dispatcher/Kafka, не только смена state",
    ),
    (
        r"d\.state\s*=\s*StatePickedUp",
        "промежуточный picked_up: груз на борту, следующий тик — полёт к dropoff",
    ),
    (
        r"SendMissionEvent\([^,]+,\s*\"failed\",\s*\"low_battery\"\)",
        "аварийный переход: заказ failed, дрон разворачивается на паркинг",
    ),
    (
        r"d\.state\s*=\s*StateReturning\s*//\s*emergency",
        "emergency return после low_battery",
    ),
    (
        r"d\.state\s*=\s*StateCharging",
        "на паркинге зарядка линейная — отделена от полёта, тик тем же select",
    ),
    (
        r"d\.batteryPct\s*>=\s*95",
        "95% — гистерезис: не дёргаем idle↔charging на границе одного процента",
    ),
    (
        r"case\s+<-ticker\.C:",
        "физика и Telemetry — только по тику; команды Mission приходят асинхронно в другой case",
    ),
    (
        r"case\s+cmd\s*:=\s*<-d\.commandsCh:",
        "gRPC-bridge пишет сюда — единственная точка смены миссии/маршрута",
    ),
    (
        r"drone\.commandsCh\s*<-",
        "мост gRPC→FSM: stream reader не трогает state напрямую",
    ),
]

YAML_RULES: list[tuple[str, str]] = [
    (
        r"imagePullPolicy:\s*Always",
        "локальный :dev-тег не меняет digest — Always тянет свежий push из kind-registry",
    ),
    (
        r"readinessProbe:",
        "пока не ready — Service не шлёт трафик; критично для dispatcher до поднятия gRPC",
    ),
    (
        r"livenessProbe:",
        "kubelet перезапустит контейнер при зависшем процессе; не путать с readiness",
    ),
    (
        r"clusterIP:\s*None",
        "headless: DNS postgres-0.postgres даёт IP конкретного пода StatefulSet",
    ),
    (
        r"serviceName:",
        "имя headless Service — стабильный DNS для pod-0, pod-1, …",
    ),
    (
        r"maxSurge:|maxUnavailable:",
        "rolling update: сколько лишних/недоступных подов допустимо при смене образа",
    ),
    (
        r"volumeClaimTemplates:",
        "PVC на каждый pod StatefulSet — данные переживают рестарт postgres-0",
    ),
    (
        r"rewrite-target",
        "Ingress срезает префикс /api — backend видит /api/v1/…, не /api/api/v1",
    ),
    (
        r"pg_isready",
        "readiness Postgres: TCP-порт открыт ≠ initdb завершён",
    ),
    (
        r"initialDelaySeconds:\s*3\b",
        "readiness раньше liveness — не убиваем под, пока он ещё стартует",
    ),
    (
        r"initialDelaySeconds:\s*10\b",
        "liveness с большей задержкой — иначе kubelet рестартит медленно стартующий backend",
    ),
]

BASH_RULES: list[tuple[str, str]] = [
    (
        r"^protoc\b",
        "codegen: Go struct + gRPC stub из .proto — руками stream не пишем",
    ),
    (
        r"^grpcurl\b.*\blist\b",
        "нужен reflection.Register в Dispatcher — иначе list пустой",
    ),
    (
        r"ручной Connect невозможен",
        "bidi stream нельзя вызвать как unary — нужен клиент (dronesim) или grpcurl с -d @",
    ),
    (
        r"правило Ingress /healthz",
        "Ingress: /healthz → backend напрямую, минуя rewrite /api",
    ),
]


POLISH_COMMENTS: dict[str, str] = {
    "в Go; type switch по Payload": "в Go — type switch по Payload",
    "физика и Telemetry — только по тику": (
        "физика и Telemetry — только по тику; команды Mission приходят асинхронно в другой case"
    ),
    "и команды в обе стороны и команды в обе стороны": "и команды в обе стороны",
    "команды Mission приходят асинхронно в другой case; команды Mission приходят асинхронно в другой case": (
        "команды Mission приходят асинхронно в другой case"
    ),
    "первое сообщение; Hello; без него": "первое сообщение — Hello; без него",
}


def polish_line(line: str) -> str:
    line = re.sub(r"(  // )\s+", r"\1", line)
    line = re.sub(r"(  # )\s+", r"\1", line)
    for old, new in POLISH_COMMENTS.items():
        if old in line and new not in line:
            line = line.replace(old, new)
    return line


def polish_block(body: list[str]) -> list[str]:
    return [polish_line(line) for line in body]


def apply_pedagogy(body: list[str], lang: str) -> list[str]:
    if lang == "proto":
        rules = PROTO_RULES
    elif lang == "go":
        rules = GO_GRPC_RULES + GO_FSM_RULES
    elif lang in ("yaml", "yml"):
        rules = YAML_RULES
    elif lang in ("bash", "sh"):
        rules = BASH_RULES
    else:
        return body

    out: list[str] = []
    for line in body:
        stripped = line.strip()
        if not stripped:
            out.append(line)
            continue

        comment = _match_rules(stripped, rules)
        if comment:
            out.append(_annotate(line, comment, lang))
        else:
            out.append(line)

    return out


def process_block(body: list[str], lang: str) -> list[str]:
    clean = strip_block(body, lang)
    annotated = apply_pedagogy(clean, lang)
    return polish_block(annotated)


def process_course(text: str) -> tuple[str, int]:
    m6_start = text.index(MARKERS[6])
    m9_start = text.index(MARKERS[9])
    prefix = text[:m6_start]
    middle = text[m6_start:m9_start]
    suffix = text[m9_start:]

    lines = middle.split("\n")
    out_lines: list[str] = []
    i = 0
    blocks_done = 0

    while i < len(lines):
        line = lines[i]
        m_open = FENCE_OPEN.match(line)
        if m_open and m_open.group(1):
            lang = m_open.group(1).lower()
            out_lines.append(line)
            i += 1
            if lang not in SUPPORTED_LANGS:
                while i < len(lines) and lines[i].strip() != "```":
                    out_lines.append(lines[i])
                    i += 1
                if i < len(lines):
                    out_lines.append(lines[i])
                    i += 1
                continue

            body: list[str] = []
            while i < len(lines) and lines[i].strip() != "```":
                body.append(lines[i])
                i += 1
            out_lines.extend(process_block(body, lang))
            blocks_done += 1
            if i < len(lines):
                out_lines.append(lines[i])
                i += 1
            continue

        out_lines.append(line)
        i += 1

    return prefix + "\n".join(out_lines) + suffix, blocks_done


def main() -> int:
    if not COURSE.is_file():
        print(f"Файл не найден: {COURSE}", file=sys.stderr)
        return 1

    text = COURSE.read_text(encoding="utf-8")
    new_text, n = process_course(text)
    if new_text == text:
        print("Изменений нет — комментарии модулей 6–8 уже в целевом виде.")
        return 0

    COURSE.write_text(new_text, encoding="utf-8")
    print(f"Готово: обработано блоков: {n}")
    print(f"Записано: {COURSE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
