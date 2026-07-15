#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Добавляет простые русские построчные комментарии в блоки кода модулей 6–8.

Обрабатывает только fenced-блоки с языковым тегом (go, proto, bash, yaml и т.д.)
внутри секций «Модуль 6», «Модуль 7», «Модуль 8». Диаграммы без тега не трогает.
Для YAML — комментарий к каждой непустой строке через «#».
Перед повторным запуском снимает ранее добавленные русские комментарии (идемпотентно).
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
    {
        "go",
        "proto",
        "bash",
        "sh",
        "yaml",
        "yml",
        "makefile",
        "dockerfile",
        "sql",
        "json",
        "python",
        "py",
    }
)

GENERIC_BASH_DESC = frozenset({"команда shell", "продолжение команды на следующей строке"})


def _match_desc(s: str, rules: list[tuple[str, str]]) -> str | None:
    for pattern, desc in rules:
        m = re.search(pattern, s)
        if m:
            return m.expand(desc)
    return None


def describe_go(line: str) -> str:
    s = line.strip()
    rules: list[tuple[str, str]] = [
        (r"^package\s", "объявление пакета"),
        (r"^import\s", "импорт зависимостей"),
        (r"^type\s+(\w+)", r"объявление типа \1"),
        (r"^func\s+\([^)]+\)\s+(\w+)", r"метод \1"),
        (r"^func\s+(\w+)", r"функция \1"),
        (r"^const\s", "константы"),
        (r"^var\s", "переменные"),
        (r"^return\b", "возврат значения"),
        (r"^defer\s", "отложенный вызов"),
        (r"^go\s+func", "запуск горутины"),
        (r"^select\s*\{", "выбор по каналам"),
        (r"^case\s", "ветка select/switch"),
        (r"^default\s*:", "ветка по умолчанию"),
        (r"^switch\s", "переключатель по состоянию"),
        (r"^if\s", "условие"),
        (r"^for\s", "цикл"),
        (r"^break\b", "выход из цикла"),
        (r"^continue\b", "следующая итерация"),
        (r"^\}\s*$", "конец блока"),
        (r"^\{\s*$", "начало блока"),
        (r"context\.WithTimeout", "таймаут контекста"),
        (r"stream\.Recv\(\)", "чтение из gRPC-потока"),
        (r"stream\.Send\(", "отправка в gRPC-поток"),
        (r"grpc\.NewServer", "создание gRPC-сервера"),
        (r"RegisterDroneLinkServer", "регистрация gRPC-сервиса DroneLink"),
        (r"reflection\.Register", "включение gRPC reflection для отладки"),
        (r"net\.Listen", "прослушивание TCP-порта"),
        (r"keepalive\.", "настройка keepalive"),
        (r"status\.Error", "ошибка gRPC status"),
        (r"codes\.", "код gRPC-ошибки"),
        (r"metadata\.", "метаданные gRPC (trace_id)"),
        (r"proto\.Marshal", "сериализация protobuf"),
        (r"UnimplementedDroneLinkServer", "встраивание заглушки для forward-compat"),
        (r"DroneId", "идентификатор дрона"),
        (r"MissionEvent", "событие миссии"),
        (r"Telemetry", "телеметрия дрона"),
        (r"Hello", "приветствие при подключении"),
        (r"Mission", "команда миссии"),
        (r"batteryPct", "уровень заряда батареи"),
        (r"moveToward", "движение к целевой точке"),
        (r"reached\(", "проверка достижения точки"),
        (r"StateIdle", "состояние idle"),
        (r"StateFlying", "состояние полёта"),
        (r"StateCharging", "состояние зарядки"),
        (r"StateBroken", "состояние поломки"),
        (r"commandsCh", "канал команд actor"),
        (r"time\.NewTicker", "тикер фиксированного шага"),
        (r"time\.After", "таймаут ожидания"),
        (r"make\(chan", "создание канала"),
        (r"log\.", "логирование"),
        (r"math\.Hypot", "расстояние в метрах"),
    ]
    return _match_desc(s, rules) or "строка Go-кода"


def describe_proto(line: str) -> str:
    s = line.strip()
    named: list[tuple[str, str]] = [
        (r"^service\s+(\w+)", r"gRPC-сервис \1"),
        (r"^rpc\s+(\w+)", r"RPC-метод \1"),
        (r"^message\s+(\w+)", r"сообщение \1"),
    ]
    hit = _match_desc(s, named)
    if hit:
        return hit
    rules: list[tuple[str, str]] = [
        (r"^syntax\s*=", "версия синтаксиса protobuf"),
        (r"^package\s", "пакет protobuf"),
        (r"^option\s+go_package", "путь Go-пакета для codegen"),
        (r"^oneof\s", "вариант oneof (одна ветка за раз)"),
        (r"^reserved\s", "зарезервированные номера/имена полей"),
        (r"double\s+pos_x", "координата X в метрах"),
        (r"double\s+pos_y", "координата Y в метрах"),
        (r"battery_pct", "заряд батареи в процентах"),
        (r"order_id", "идентификатор заказа"),
        (r"event_type", "тип события миссии"),
        (r"drone_id", "идентификатор дрона"),
        (r"string\s+status", "статус FSM дрона"),
        (r"ts_unix_ms", "метка времени в миллисекундах"),
        (r"max_payload_g", "максимальная грузоподъёмность"),
        (r"current_parking_id", "текущий паркинг"),
        (r"pickup_", "координаты точки забора"),
        (r"dropoff_", "координаты точки доставки"),
        (r"weight_g", "вес груза в граммах"),
        (r"return_to_base", "команда возврата на базу"),
        (r"^\}\s*$", "конец сообщения/сервиса"),
        (r"Hello\s+hello", "поле Hello в oneof"),
        (r"Telemetry\s+telemetry", "поле Telemetry в oneof"),
        (r"MissionEvent\s+mission_event", "поле MissionEvent в oneof"),
        (r"Mission\s+mission", "поле Mission в oneof"),
        (r"ReturnToBase\s+return_to_base", "поле ReturnToBase в oneof"),
        (r"Ack\s+ack", "поле Ack в oneof"),
        (r"string\s+serial", "серийный номер дрона"),
        (r"string\s+detail", "детали события"),
        (r"string\s+message", "текст подтверждения"),
        (r"parking_id", "идентификатор паркинга"),
    ]
    return _match_desc(s, rules) or "строка proto-определения"


def describe_bash(line: str) -> str:
    s = line.strip()
    rules: list[tuple[str, str]] = [
        (r"^protoc\b", "генерация Go-кода из .proto"),
        (r"^grpcurl\b", "отладка gRPC без клиента"),
        (r"^kubectl\s+apply", "применение манифестов"),
        (r"^kubectl\s+get\b", "список ресурсов в кластере"),
        (r"^kubectl\s+describe\b", "подробности ресурса и Events"),
        (r"^kubectl\s+rollout\b", "статус/история/откат деплоя"),
        (r"^kubectl\s+patch\b", "патч ресурса в API"),
        (r"^kubectl\s+run\b", "временный debug-под"),
        (r"^kubectl\s+top\b", "метрики CPU/RAM подов"),
        (r"^kubectl\s+exec\b", "команда внутри пода"),
        (r"^curl\b", "HTTP-запрос для проверки"),
        (r"^printf\b", "бинарные байты для protoc --decode"),
        (r"^docker\b", "работа с образами Docker"),
        (r"^nslookup\b", "проверка DNS внутри кластера"),
        (r"^grep\b", "фильтрация вывода"),
        (r"^tail\b", "последние строки лога/событий"),
        (r"^go\s+run\b", "запуск Go-сервиса локально"),
        (r"^EOF\s*$", "конец heredoc"),
        (r"order_id:", "тестовое сообщение Mission для protoc --encode"),
        (r"pickup_", "координата забора для encode"),
        (r"dropoff_", "координата доставки для encode"),
        (r"weight_g:", "вес груза для encode"),
    ]
    return _match_desc(s, rules) or "команда shell"


def describe_yaml(line: str) -> str:
    s = line.strip()
    if s == "---":
        return "разделитель YAML-документов"
    rules: list[tuple[str, str]] = [
        (r"^apiVersion:", "версия API Kubernetes"),
        (r"^kind:\s*Deployment", "тип: Deployment (stateless-сервис)"),
        (r"^kind:\s*StatefulSet", "тип: StatefulSet (стабильная идентичность + PVC)"),
        (r"^kind:\s*Service", "тип: Service (сетевой доступ к подам)"),
        (r"^kind:\s*ConfigMap", "тип: ConfigMap (некритичная конфигурация)"),
        (r"^kind:\s*Secret", "тип: Secret (пароли и секреты)"),
        (r"^kind:\s*Ingress", "тип: Ingress (вход снаружи кластера)"),
        (r"^kind:\s*HorizontalPodAutoscaler", "тип: HPA (автомасштабирование)"),
        (r"^kind:\s*Kustomization", "тип: Kustomization (сборка манифестов)"),
        (r"^kind:", "тип ресурса Kubernetes"),
        (r"^metadata:", "метаданные ресурса"),
        (r"^\s+name:\s*backend-config", "ConfigMap конфигурации backend"),
        (r"^\s+name:\s*dispatcher-config", "ConfigMap конфигурации dispatcher"),
        (r"^\s+name:\s*backend-secrets", "Secret с паролями backend"),
        (r"^\s+name:\s*dispatcher-secrets", "Secret dispatcher"),
        (r"^\s+name:\s*backend\b", "имя ресурса backend"),
        (r"^\s+name:\s*dispatcher\b", "имя ресурса dispatcher"),
        (r"^\s+name:\s*postgres\b", "имя ресурса postgres"),
        (r"^\s+name:\s*frontend\b", "имя ресурса frontend"),
        (r"^\s+name:\s*dronesim\b", "имя ресурса dronesim"),
        (r"^\s+name:\s*drone-delivery", "имя Ingress"),
        (r"^\s+name:\s*data\b", "имя PVC для данных Postgres"),
        (r"^\s+name:\s*cpu\b", "метрика CPU для HPA"),
        (r"^namespace:", "пространство имён drone-delivery"),
        (r"^spec:", "желаемое состояние ресурса"),
        (r"^data:", "ключи ConfigMap/Secret"),
        (r"^stringData:", "секреты в открытом виде (kubectl encode)"),
        (r"^type:\s*Opaque", "тип Secret Opaque"),
        (r"^type:\s*Resource", "тип метрики HPA — ресурс"),
        (r"^replicas:", "число реплик"),
        (r"^serviceName:", "headless Service для StatefulSet"),
        (r"^strategy:", "стратегия обновления Deployment"),
        (r"RollingUpdate", "постепенный rolling update"),
        (r"maxSurge:", "сколько лишних подов можно поднять при rollout"),
        (r"maxUnavailable:", "сколько подов можно убить при rollout"),
        (r"^selector:", "селектор подов"),
        (r"matchLabels:", "метки для выбора подов"),
        (r"^template:", "шаблон Pod"),
        (r"^labels:", "метки пода"),
        (r"^containers:", "список контейнеров"),
        (r"- name:\s*backend", "контейнер backend"),
        (r"- name:\s*postgres", "контейнер postgres"),
        (r"- name:\s*dispatcher", "контейнер dispatcher"),
        (r"image:\s*localhost:5001", "образ из локального Kind registry"),
        (r"image:\s*postgres:", "образ PostgreSQL"),
        (r"imagePullPolicy:\s*Always", "всегда тянуть свежий :dev образ"),
        (r"^ports:", "порты Service/контейнера"),
        (r"containerPort:", "порт внутри контейнера"),
        (r"targetPort:", "порт пода для Service"),
        (r"clusterIP:\s*None", "headless Service (DNS на каждый под)"),
        (r"envFrom:", "переменные из ConfigMap/Secret"),
        (r"configMapRef:", "ссылка на ConfigMap"),
        (r"secretRef:", "ссылка на Secret"),
        (r"readinessProbe:", "проверка готовности принимать трафик"),
        (r"livenessProbe:", "проверка живости контейнера"),
        (r"httpGet:", "HTTP-проверка здоровья (health-check)"),
        (r"/healthz", "эндпоинт проверки /healthz"),
        (r"exec:", "проверка через команду в контейнере"),
        (r"pg_isready", "готовность Postgres"),
        (r"^resources:", "requests/limits CPU и памяти"),
        (r"requests:", "ресурсы для scheduler"),
        (r"limits:", "верхняя граница ресурсов"),
        (r"cpu:", "лимит/запрос CPU"),
        (r"memory:", "лимит/запрос памяти"),
        (r"volumeMounts:", "монтирование тома в контейнер"),
        (r"mountPath:", "путь монтирования в контейнере"),
        (r"volumeClaimTemplates:", "авто-создание PVC для StatefulSet"),
        (r"accessModes:", "режим доступа к тома"),
        (r"ReadWriteOnce", "том на одном узле"),
        (r"storage:", "размер PVC"),
        (r"HTTP_ADDR:", "адрес HTTP-сервера backend"),
        (r"DATABASE_", "настройки подключения к Postgres"),
        (r"KAFKA_BROKERS:", "адрес брокеров Kafka"),
        (r"REDIS_URL:", "строка подключения к Redis"),
        (r"GRPC_ADDR:", "адрес gRPC Dispatcher"),
        (r"BACKEND_URL:", "URL backend для Dispatcher"),
        (r"MIN_BATTERY_PCT:", "минимальный заряд для назначения"),
        (r"JWT_SECRET:", "секрет для JWT"),
        (r"POSTGRES_", "переменные образа postgres"),
        (r"PGDATA:", "каталог данных Postgres в PVC"),
        (r"scaleTargetRef:", "цель масштабирования HPA"),
        (r"minReplicas:", "минимум реплик HPA"),
        (r"maxReplicas:", "максимум реплик HPA"),
        (r"averageUtilization:", "целевая утилизация CPU для HPA"),
        (r"ingressClassName:", "класс Ingress-контроллера"),
        (r"annotations:", "аннотации Ingress (rewrite)"),
        (r"rewrite-target", "правило переписывания URL nginx"),
        (r"^rules:", "правила маршрутизации Ingress"),
        (r"^host:", "хост drone.local"),
        (r"path:", "путь URL"),
        (r"pathType:", "тип сопоставления пути"),
        (r"^- \w+.*\.yaml", "манифест в сборке Kustomize"),
        (r"^namespace:\s*drone-delivery", "namespace для всех ресурсов"),
        (r"Utilization", "тип цели — утилизация"),
    ]
    hit = _match_desc(s, rules)
    if hit:
        return hit
    if s.endswith(":"):
        return "вложенная секция манифеста"
    return "поле манифеста Kubernetes"


def describe_line(line: str, lang: str) -> str:
    if lang == "go":
        return describe_go(line)
    if lang == "proto":
        return describe_proto(line)
    if lang in ("bash", "sh"):
        return describe_bash(line)
    if lang in ("yaml", "yml"):
        return describe_yaml(line)
    return "строка конфигурации"


def strip_go_proto_line(line: str) -> str:
    if "//" not in line:
        return line
    code, tail = line.split("//", 1)
    if not CYRILLIC.search(tail):
        return line
    if not code.strip():
        return line
    for seg in reversed([s.strip() for s in tail.split(";")]):
        if seg and not CYRILLIC.search(seg):
            return f"{code.rstrip()}  // {seg}"
    return code.rstrip()


def strip_yaml_line(line: str) -> str:
    if "#" not in line:
        return line
    code, tail = line.split("#", 1)
    if not code.strip():
        return line
    # В курсе inline «#» в YAML появились только из этого скрипта — снимаем полностью.
    return code.rstrip()


def strip_bash_block(body: list[str]) -> list[str]:
    """Убирает добавленные русские комментарии и дубликаты в bash-блоках."""
    cleaned: list[str] = []
    i = 0
    while i < len(body):
        line = body[i]
        stripped = line.strip()
        if not stripped:
            cleaned.append(line)
            i += 1
            continue
        if stripped.startswith("#") and CYRILLIC.search(stripped):
            desc = stripped.lstrip("#").strip()
            if desc in GENERIC_BASH_DESC:
                i += 1
                continue
            comments: list[str] = []
            j = i
            while j < len(body) and body[j].strip().startswith("#") and CYRILLIC.search(body[j]):
                cdesc = body[j].strip().lstrip("#").strip()
                if cdesc not in GENERIC_BASH_DESC:
                    comments.append(body[j])
                j += 1
            cleaned.extend(comments)
            i = j
            continue
        cleaned.append(line)
        i += 1

    out: list[str] = []
    i = 0
    while i < len(cleaned):
        line = cleaned[i]
        if (
            i + 1 < len(cleaned)
            and line.strip().startswith("#")
            and CYRILLIC.search(line)
            and cleaned[i + 1].strip()
            and not cleaned[i + 1].strip().startswith("#")
            and out
            and out[-1].rstrip().endswith("\\")
        ):
            i += 1
            continue
        out.append(line)
        i += 1
    return out


def strip_block(body: list[str], lang: str) -> list[str]:
    if lang in ("go", "proto"):
        return [strip_go_proto_line(line) for line in body]
    if lang in ("yaml", "yml"):
        return [strip_yaml_line(line) for line in body]
    if lang in ("bash", "sh"):
        return strip_bash_block(body)
    return list(body)


def annotate_go_proto(line: str, desc: str) -> str:
    if "//" in line:
        code, tail = line.split("//", 1)
        if CYRILLIC.search(tail):
            return line
        if tail.strip() and not CYRILLIC.search(tail):
            return f"{code.rstrip()}  // {desc}; {tail.strip()}"
        return f"{code.rstrip()}  // {desc}"
    return f"{line.rstrip()}  // {desc}"


def annotate_yaml(line: str, desc: str) -> str:
    if "#" in line:
        code, tail = line.split("#", 1)
        if CYRILLIC.search(tail):
            return line
        if tail.strip() and not CYRILLIC.search(tail):
            return f"{code.rstrip()}  # {desc}; {tail.strip()}"
        return f"{code.rstrip()}  # {desc}"
    return f"{line.rstrip()}  # {desc}"



def process_bash_block(body: list[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(body):
        line = body[i]
        if not line.strip():
            out.append(line)
            i += 1
            continue

        stripped = line.strip()
        if stripped.startswith("#"):
            out.append(line)
            i += 1
            continue

        # Собираем многострочную команду (заканчивается строкой без trailing \)
        cmd_start = i
        while i < len(body) and body[i].strip() and not body[i].strip().startswith("#"):
            if not body[i].rstrip().endswith("\\"):
                i += 1
                break
            i += 1
        else:
            if i < len(body) and body[i].strip() and not body[i].strip().startswith("#"):
                i += 1

        cmd_lines = body[cmd_start:i]
        first = cmd_lines[0].strip()

        has_ru_above = False
        for prev in reversed(out):
            if not prev.strip():
                continue
            has_ru_above = prev.strip().startswith("#") and CYRILLIC.search(prev)
            break
        if not has_ru_above:
            out.append(f"# {describe_bash(first)}")
        out.extend(cmd_lines)

    return out


def process_block(body: list[str], lang: str) -> list[str]:
    clean = strip_block(body, lang)
    if lang in ("go", "proto"):
        out: list[str] = []
        for line in clean:
            if not line.strip():
                out.append(line)
                continue
            if line.strip().startswith("//") and CYRILLIC.search(line):
                out.append(line)
                continue
            out.append(annotate_go_proto(line, describe_line(line, lang)))
        return out
    if lang in ("yaml", "yml"):
        return [
            line if not line.strip() else annotate_yaml(line, describe_line(line, lang))
            for line in clean
        ]
    if lang in ("bash", "sh"):
        return process_bash_block(clean)
    return [
        f"{line.rstrip()}  # {describe_line(line, lang)}" if line.strip() else line
        for line in clean
    ]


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
        print("Изменений нет (блоки уже прокомментированы).")
        return 0

    COURSE.write_text(new_text, encoding="utf-8")
    print(f"Готово: прокомментировано блоков: {n}")
    print(f"Записано: {COURSE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
