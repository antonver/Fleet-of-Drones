#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Добавляет русские построчные комментарии в code-блоки модулей 0–2 курса."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "drone-delivery-course.md"

FENCE_RE = re.compile(r"^```(\w+)?\n(.*?)^```", re.MULTILINE | re.DOTALL)

MODULE_BOUNDS = [
    ("m0", "## Модуль 0."),
    ("m1", "## Модуль 1."),
    ("m2", "## Модуль 2."),
    ("m3", "## Модуль 3."),
]


def module_for_offset(offset: int, bounds: list[tuple[str, int]]) -> str:
    current = "m0"
    for name, pos in bounds:
        if offset >= pos:
            current = name
    return current


def comment_style(lang: str | None) -> tuple[str, str]:
    """(prefix_for_own_line, inline_suffix_prefix)"""
    lang = (lang or "").lower()
    if lang == "go":
        return "//", " // "
    if lang == "sql":
        return "--", " -- "
    if lang == "mermaid":
        return "%%", " %% "
    if lang == "json":
        return "//", " // "
    # bash, yaml, dockerfile, gitignore, makefile, text, none, proto, etc.
    return "#", " # "


def line_has_comment(line: str, lang: str | None) -> bool:
    lang = (lang or "").lower()
    if lang == "go":
        return "//" in line
    if lang == "sql":
        return "--" in line
    if lang == "mermaid":
        return "%%" in line
    if lang == "json":
        return "//" in line
    return "#" in line


def _match(patterns: list[tuple[re.Pattern[str], str]], text: str) -> str | None:
    for rx, msg in patterns:
        if rx.search(text):
            return msg
    return None


GO_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^package\s+\w+"), "объявление имени пакета"),
    (re.compile(r"^import\s+\($"), "начало блока импортов"),
    (re.compile(r"^import\s+"), "импорт одного пакета"),
    (re.compile(r"^\)$"), "конец блока импортов"),
    (re.compile(r"^type\s+\w+\s+struct"), "описание структуры данных"),
    (re.compile(r"^type\s+\w+\s+interface"), "интерфейс — контракт для реализации"),
    (re.compile(r"^type\s+ctxKey"), "собственный тип ключа context"),
    (re.compile(r"^type\s+"), "объявление нового типа"),
    (re.compile(r"^const\s*\("), "группа констант"),
    (re.compile(r"^const\s+"), "объявление константы"),
    (re.compile(r"^var\s+"), "объявление переменной уровня пакета"),
    (re.compile(r"^func\s+Test"), "тестовая функция"),
    (re.compile(r"^func\s+\([^)]+\)\s+\w+"), "метод структуры"),
    (re.compile(r"^func\s+\w+"), "объявление функции"),
    (re.compile(r"^defer\s+"), "отложенный вызов при выходе из функции"),
    (re.compile(r"^return\s+"), "возврат значения из функции"),
    (re.compile(r"^if\s+err\s*!="), "проверка ошибки"),
    (re.compile(r"^if\s+"), "условная ветка"),
    (re.compile(r"^else\s+if"), "дополнительное условие"),
    (re.compile(r"^else\s*$"), "альтернативная ветка"),
    (re.compile(r"^for\s+"), "цикл"),
    (re.compile(r"^switch\s+"), "ветвление switch"),
    (re.compile(r"^case\s+"), "вариант в switch"),
    (re.compile(r"^default\s*:"), "ветка по умолчанию"),
    (re.compile(r"^}\s*$"), "закрывающая фигурная скобка"),
    (re.compile(r"^{\s*$"), "открывающая фигурная скобка"),
    (re.compile(r"context\.WithValue"), "кладём значение в context запроса"),
    (re.compile(r"json\.NewDecoder"), "читаем JSON из тела запроса"),
    (re.compile(r"writeError"), "отправляем JSON-ошибку клиенту"),
    (re.compile(r"writeJSON"), "отправляем успешный JSON-ответ"),
    (re.compile(r"bcrypt\."), "работа с bcrypt-хэшем пароля"),
    (re.compile(r"jwt\."), "создание или разбор JWT"),
    (re.compile(r"httptest\.NewRequest"), "собираем фейковый HTTP-запрос для теста"),
    (re.compile(r"httptest\.NewRecorder"), "перехватываем ответ хендлера в тесте"),
    (re.compile(r"http\.Status"), "HTTP-статус ответа"),
    (re.compile(r"http\.Method"), "HTTP-метод запроса"),
    (re.compile(r"http\.HandlerFunc"), "оборачиваем функцию в http.Handler"),
    (re.compile(r"r\.Context\(\)"), "достаём context из запроса"),
    (re.compile(r"r\.Header\.Get"), "читаем HTTP-заголовок"),
    (re.compile(r"r\.Body"), "тело входящего запроса"),
    (re.compile(r"next\.ServeHTTP"), "передаём управление следующему handler"),
    (re.compile(r"QueryRow"), "однострочный SQL-запрос с одной строкой результата"),
    (re.compile(r"\.Scan\("), "сканируем колонки SQL в поля структуры"),
    (re.compile(r"\.Begin\("), "начинаем SQL-транзакцию"),
    (re.compile(r"\.Commit\("), "фиксируем транзакцию"),
    (re.compile(r"\.Rollback\("), "откатываем транзакцию при ошибке"),
    (re.compile(r"\.Exec\("), "выполняем SQL без возврата строк"),
    (re.compile(r"rand\.Read"), "генерируем криптостойкие случайные байты"),
    (re.compile(r"sha256\."), "хэшируем refresh-токен для хранения в БД"),
    (re.compile(r"base64\."), "кодируем байты в base64url строку"),
    (re.compile(r"errors\.Is"), "сравниваем ошибку с эталоном"),
    (re.compile(r"errors\.As"), "приводим ошибку к типу Postgres"),
    (re.compile(r"uuid\."), "работаем с UUID"),
    (re.compile(r"strings\.CutPrefix"), "отрезаем префикс Bearer из заголовка"),
    (re.compile(r"make\("), "создаём map или слайс"),
    (re.compile(r"map\[string\]"), "map для быстрого поиска"),
    (re.compile(r"`SELECT"), "SQL-запрос к таблице users"),
    (re.compile(r"`INSERT"), "SQL-вставка новой строки"),
    (re.compile(r"`UPDATE"), "SQL-обновление существующей строки"),
    (re.compile(r"t\.Fatal"), "тест провален — останавливаем выполнение"),
    (re.compile(r"t\.Fatalf"), "тест провален с форматированным сообщением"),
]

BASH_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^make\s+"), "запуск цели Makefile"),
    (re.compile(r"^cd\s+"), "переходим в каталог"),
    (re.compile(r"^mkdir\s+"), "создаём каталог"),
    (re.compile(r"^go\s+mod\s+init"), "инициализируем Go-модуль"),
    (re.compile(r"^go\s+run"), "компилируем и запускаем Go-программу"),
    (re.compile(r"^go\s+test"), "запускаем unit-тесты"),
    (re.compile(r"^printf\s+"), "записываем содержимое в файл"),
    (re.compile(r"^kind\s+create"), "создаём локальный Kubernetes-кластер Kind"),
    (re.compile(r"^kind\s+get"), "список кластеров Kind"),
    (re.compile(r"^kubectl\s+apply"), "применяем манифесты в кластер"),
    (re.compile(r"^kubectl\s+wait"), "ждём готовности pod"),
    (re.compile(r"^kubectl\s+get"), "смотрим ресурсы Kubernetes"),
    (re.compile(r"^kubectl\s+describe"), "подробности pod и события"),
    (re.compile(r"^kubectl\s+logs"), "читаем логи контейнера"),
    (re.compile(r"^kubectl\s+create\s+namespace"), "создаём namespace в кластере"),
    (re.compile(r"^docker\s+run"), "запускаем контейнер"),
    (re.compile(r"^docker\s+compose"), "управляем стеком docker compose"),
    (re.compile(r"^docker\s+network"), "смотрим или настраиваем Docker-сеть"),
    (re.compile(r"^docker\s+inspect"), "детали контейнера в JSON"),
    (re.compile(r"^docker\s+build"), "собираем Docker-образ"),
    (re.compile(r"^docker\s+push"), "пушим образ в registry"),
    (re.compile(r"^psql\s+"), "подключаемся к Postgres и выполняем SQL"),
    (re.compile(r"^curl\s+"), "HTTP-запрос к API"),
    (re.compile(r"^echo\s+"), "декодируем JWT payload для отладки"),
    (re.compile(r"^\s*TOKEN="), "сохраняем access token в переменную shell"),
    (re.compile(r"^\s*-\w"), "продолжение многострочной команды"),
    (re.compile(r"^\s*-d\s"), "тело JSON для curl"),
    (re.compile(r"^\s*-H\s"), "HTTP-заголовок для curl"),
]

DOCKERFILE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^FROM\s+"), "базовый образ этапа сборки"),
    (re.compile(r"^WORKDIR\s+"), "рабочая директория внутри образа"),
    (re.compile(r"^COPY\s+go\.mod"), "копируем файлы зависимостей — кэш слоёв"),
    (re.compile(r"^COPY\s+"), "копируем исходники в образ"),
    (re.compile(r"^RUN\s+go\s+mod"), "скачиваем Go-зависимости"),
    (re.compile(r"^RUN\s+go\s+build"), "компилируем статический бинарник"),
    (re.compile(r"^RUN\s+"), "выполняем команду при сборке образа"),
    (re.compile(r"^ENTRYPOINT"), "команда запуска контейнера"),
]

SQL_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^-- \+goose Up"), "директива goose: применить миграцию"),
    (re.compile(r"^-- \+goose Down"), "директива goose: откатить миграцию"),
    (re.compile(r"^CREATE TABLE users"), "создаём таблицу пользователей"),
    (re.compile(r"^CREATE TABLE refresh_tokens"), "таблица refresh-токенов"),
    (re.compile(r"^CREATE INDEX"), "индекс для быстрого поиска по hash"),
    (re.compile(r"^DROP TABLE"), "удаляем таблицу при откате"),
    (re.compile(r"PRIMARY KEY"), "первичный ключ строки"),
    (re.compile(r"REFERENCES users"), "внешний ключ на users"),
    (re.compile(r"NOT NULL"), "поле обязательно к заполнению"),
    (re.compile(r"DEFAULT"), "значение по умолчанию"),
    (re.compile(r"UNIQUE"), "уникальное значение в столбце"),
]

YAML_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^kind:\s*Cluster"), "тип ресурса — кластер Kind"),
    (re.compile(r"^apiVersion:"), "версия API Kind"),
    (re.compile(r"^name:"), "имя кластера"),
    (re.compile(r"^containerdConfigPatches"), "патч зеркала локального registry"),
    (re.compile(r"^\s+endpoint"), "URL registry внутри сети kind"),
    (re.compile(r"^nodes:"), "список узлов кластера"),
    (re.compile(r"role:\s*control-plane"), "узел control-plane с Ingress"),
    (re.compile(r"role:\s*worker"), "рабочий узел для pod"),
    (re.compile(r"kubeadmConfigPatches"), "метка ingress-ready для nginx"),
    (re.compile(r"extraPortMappings"), "проброс портов на хост"),
    (re.compile(r"containerPort:"), "порт внутри контейнера узла"),
    (re.compile(r"hostPort:"), "порт на машине разработчика"),
    (re.compile(r"protocol:\s*TCP"), "протокол проброса порта"),
]

MAKEFILE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^\?="), "переменная с значением по умолчанию"),
    (re.compile(r"^\.PHONY:"), "цели без артефактов на диске"),
    (re.compile(r"^cluster-up:"), "цель: поднять Kind и ingress"),
    (re.compile(r"^cluster-down:"), "цель: удалить кластер Kind"),
    (re.compile(r"^compose-up:"), "цель: запустить compose-стек"),
    (re.compile(r"^compose-down:"), "цель: остановить compose"),
    (re.compile(r"^compose-down-v:"), "цель: остановить compose и удалить тома"),
    (re.compile(r"^infra-check:"), "цель: проверить инфраструктуру"),
    (re.compile(r"^build-backend:"), "цель: собрать и запушить backend-образ"),
    (re.compile(r"^\t@echo"), "печать статуса в консоль"),
    (re.compile(r"^\tkind\s+"), "команда Kind под целью make"),
    (re.compile(r"^\tkubectl\s+"), "команда kubectl под целью make"),
    (re.compile(r"^\tdocker\s+"), "команда docker под целью make"),
    (re.compile(r"^\tpsql\s+"), "проверка доступности Postgres"),
    (re.compile(r"^\tcurl\s+"), "проверка локального registry"),
    (re.compile(r"^#\s+deploy-dev"), "закомментированная цель для модуля 8"),
]

GITIGNORE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^\.env$"), "не коммитим секреты из .env"),
    (re.compile(r"^\.env\.\*"), "игнорируем все варианты .env"),
    (re.compile(r"^!\.env\.example"), "но оставляем пример .env"),
    (re.compile(r"^\*\.pem$"), "не коммитим приватные ключи"),
    (re.compile(r"^dist/"), "игнорируем артефакты сборки frontend"),
    (re.compile(r"^node_modules/"), "не коммитим npm-зависимости"),
    (re.compile(r"^__pycache__/"), "кэш интерпретатора Python"),
    (re.compile(r"^\*\.pyc$"), "скомпилированные файлы Python"),
    (re.compile(r"^\.vscode/"), "локальные настройки редактора"),
    (re.compile(r"^\.idea/"), "настройки IDE JetBrains"),
    (re.compile(r"bin/"), "скомпилированные Go-бинарники"),
    (re.compile(r"^\.git$"), "не копируем git-историю в Docker-контекст"),
    (re.compile(r"^\*\.md$"), "не копируем markdown в образ"),
    (re.compile(r"^\*\*_test\.go$"), "тесты не нужны в production-образе"),
    (re.compile(r"^tmp/"), "временные файлы разработки"),
]

MERMAID_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^sequenceDiagram"), "диаграмма последовательности Mermaid"),
    (re.compile(r"^participant\s+"), "участник взаимодействия"),
    (re.compile(r"->>"), "синхронный вызов между участниками"),
    (re.compile(r"-->>"), "ответ участнику"),
    (re.compile(r"^Note\s+over"), "пояснение на диаграмме"),
]

ASCII_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^[┌└├│┐┘┤┬┴┼─]+"), "рамка ASCII-диаграммы"),
    (re.compile(r"^[│├└┌].*[│┐┘]"), "элемент блок-схемы"),
    (re.compile(r"^Topic\s+"), "топик Kafka и его партиции"),
    (re.compile(r"^├──"), "ветка дерева каталогов"),
    (re.compile(r"^└──"), "последняя ветка дерева"),
    (re.compile(r"^│"), "вертикальная связь в дереве"),
    (re.compile(r"Consumer group"), "группа потребителей Kafka"),
    (re.compile(r"partition"), "партиция журнала Kafka"),
    (re.compile(r"^t\d"), "момент времени в timeline статусов"),
    (re.compile(r"^POST\s+/"), "HTTP-запрос в цепочке"),
    (re.compile(r"^GET\s+/"), "HTTP GET в цепочке"),
    (re.compile(r"^Клиент\s*→"), "шаг happy path от клиента"),
    (re.compile(r"^М0\s"), "этапы roadmap курса"),
    (re.compile(r"^docker\s+build"), "команды сборки и push образа"),
    (re.compile(r"^Internet"), "входной трафик из интернета"),
    (re.compile(r"^FleetOfDrones"), "корень исходного репозитория"),
    (re.compile(r"^drone-delivery/"), "целевая структура монорепо"),
    (re.compile(r"^deploy/"), "каталог инфраструктурных конфигов"),
    (re.compile(r"^backend/"), "каталог backend-сервиса"),
    (re.compile(r"^dispatcher/"), "каталог dispatcher-сервиса"),
    (re.compile(r"^dronesim/"), "каталог симулятора дронов"),
    (re.compile(r"^frontend/"), "каталог React-приложения"),
    (re.compile(r"^ml/"), "каталог Python ML и Airflow"),
    (re.compile(r"^proto/"), "общие protobuf-контракты"),
    (re.compile(r"^docs/"), "документация проекта"),
    (re.compile(r"^Makefile"), "корневой Makefile с целями"),
    (re.compile(r"^\.gitignore"), "файл игнорирования для git"),
    (re.compile(r"#\s"), "пояснение к элементу дерева"),
]


def describe_generic(line: str) -> str:
    s = line.strip()
    if not s:
        return "пустая строка"
    if s in ("{", "}", "(", ")"):
        return "скобка структуры кода"
    if s.endswith("{"):
        return "начало блока"
    if s.endswith("}"):
        return "конец блока"
    if s.endswith(","):
        return "продолжение списка полей"
    if s.startswith("|"):
        return "строка markdown-таблицы в примере"
    if "→" in s or "->" in s:
        return "направление потока данных"
    if "localhost" in s:
        return "обращение к сервису на локальной машине"
    if "Kafka" in s or "kafka" in s:
        return "компонент или топик Kafka"
    if "Postgres" in s or "postgres" in s:
        return "компонент Postgres"
    if "Dispatcher" in s:
        return "сервис Dispatcher"
    if "Backend" in s:
        return "сервис Backend API"
    if "Drone" in s or "дрон" in s.lower():
        return "симулятор или сущность дрона"
    if "Ingress" in s:
        return "точка входа в Kubernetes"
    if "gRPC" in s:
        return "вызов по gRPC"
    return "строка примера"


def describe_line(line: str, lang: str | None) -> str:
    lang_key = (lang or "none").lower()
    stripped = line.strip()

    if not stripped:
        return "пустая строка"

    pattern_map = {
        "go": GO_PATTERNS,
        "bash": BASH_PATTERNS,
        "sh": BASH_PATTERNS,
        "dockerfile": DOCKERFILE_PATTERNS,
        "sql": SQL_PATTERNS,
        "yaml": YAML_PATTERNS,
        "yml": YAML_PATTERNS,
        "makefile": MAKEFILE_PATTERNS,
        "gitignore": GITIGNORE_PATTERNS,
        "mermaid": MERMAID_PATTERNS,
        "text": ASCII_PATTERNS,
        "none": ASCII_PATTERNS,
    }
    patterns = pattern_map.get(lang_key, ASCII_PATTERNS)
    hit = _match(patterns, stripped)
    if hit:
        return hit
    return describe_generic(stripped)


def annotate_line(line: str, lang: str | None) -> tuple[str, bool]:
    """Возвращает (новая_строка, была_ли_изменена)."""
    if line_has_comment(line, lang):
        return line, False

    raw = line.rstrip("\n")
    if not raw.strip():
        _, suffix = comment_style(lang)
        return raw + suffix + "пустая строка" + "\n", True

    comment = describe_line(raw, lang)
    _, suffix = comment_style(lang)
    return raw + suffix + comment + "\n", True


def process_block(body: str, lang: str | None, stats: dict[str, int]) -> str:
    lines = body.splitlines(keepends=True)
    out: list[str] = []
    for line in lines:
        new_line, changed = annotate_line(line, lang)
        out.append(new_line)
        if changed:
            stats["lines"] += 1
    return "".join(out)


def process_course(text: str) -> tuple[str, dict[str, int]]:
    bounds = []
    for name, marker in MODULE_BOUNDS:
        bounds.append((name, text.index(marker)))

    m0_start = bounds[0][1]
    m3_start = bounds[-1][1]
    prefix = text[:m0_start]
    chunk = text[m0_start:m3_start]
    suffix = text[m3_start:]

    stats = {name: {"blocks": 0, "lines": 0} for name, _ in MODULE_BOUNDS[:-1]}

    def replacer(match: re.Match[str]) -> str:
        lang = match.group(1)
        body = match.group(2)
        offset = m0_start + match.start()
        mod = module_for_offset(offset, bounds)
        if mod not in stats:
            return match.group(0)
        new_body = process_block(body, lang, stats[mod])
        if new_body != body:
            stats[mod]["blocks"] += 1
        return f"```{lang or ''}\n{new_body}```"

    new_chunk = FENCE_RE.sub(replacer, chunk)
    return prefix + new_chunk + suffix, stats


def main() -> int:
    text = COURSE.read_text(encoding="utf-8")
    new_text, stats = process_course(text)
    if new_text != text:
        COURSE.write_text(new_text, encoding="utf-8")

    print("UTF-8 verify:", COURSE.read_text(encoding="utf-8")[:20])
    for mod in ("m0", "m1", "m2"):
        s = stats[mod]
        print(f"{mod}: blocks_changed={s['blocks']}, lines_changed={s['lines']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
