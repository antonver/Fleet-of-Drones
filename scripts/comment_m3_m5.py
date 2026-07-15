#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Добавляет простые русские построчные комментарии в блоки кода модулей 3–5."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "drone-delivery-course.md"

M3_START = "## Модуль 3."
M4_START = "## Модуль 4."
M5_START = "## Модуль 5."
M6_START = "## Модуль 6."

FENCE_RE = re.compile(r"^(```)(\w*)\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)

HASH_LANGS = {
    "bash",
    "sh",
    "shell",
    "yaml",
    "yml",
    "dockerfile",
    "docker",
    "gitignore",
    "makefile",
    "toml",
    "ini",
    "hcl",
    "text",
    "",
}

SLASH_LANGS = {"go", "golang", "json", "proto", "protobuf", "javascript", "js", "typescript", "ts"}


def module_for_offset(text: str, offset: int) -> str | None:
    m3 = text.index(M3_START)
    m4 = text.index(M4_START)
    m5 = text.index(M5_START)
    m6 = text.index(M6_START)
    if m3 <= offset < m4:
        return "m3"
    if m4 <= offset < m5:
        return "m4"
    if m5 <= offset < m6:
        return "m5"
    return None


def comment_prefix(lang: str) -> str:
    lang = lang.lower()
    if lang == "sql":
        return "-- "
    if lang == "mermaid":
        return "%% "
    if lang in SLASH_LANGS:
        return "// "
    return "# "


def line_has_comment(line: str, lang: str) -> bool:
    stripped = line.lstrip()
    if not stripped:
        return True
    lang = lang.lower()
    if lang == "sql":
        return "--" in line
    if lang == "mermaid":
        return "%%" in line
    if lang in SLASH_LANGS:
        return "//" in line
    if lang in HASH_LANGS or lang == "":
        return "#" in line
    return False


def dedupe_line_comment(line: str, lang: str) -> str:
    """Убирает дублирующийся хвостовой комментарий после повторного прогона."""
    lang = lang.lower()
    sep = {
        "sql": "  -- ",
        "mermaid": "  %% ",
    }.get(lang, "  // " if lang in SLASH_LANGS else "  # ")
    first = line.find(sep)
    if first == -1:
        return line
    second = line.find(sep, first + len(sep))
    if second == -1:
        return line
    return line[:second].rstrip()


def _match_rules(stripped: str, rules: list[tuple[str, str]]) -> str | None:
    for pattern, template in rules:
        m = re.match(pattern, stripped)
        if m:
            return template.format(*m.groups()) if m.groups() else template
    return None


GO_RULES: list[tuple[str, str]] = [
    (r"^package\s+(\w+)$", "пакет {0}"),
    (r"^import\s*$", "блок импортов"),
    (r"^import\s+", "импорт зависимостей"),
    (r"^type\s+(\w+)\s+struct\b", "структура {0}"),
    (r"^type\s+(\w+)\s+interface\b", "интерфейс {0}"),
    (r"^type\s+(\w+)\s+", "тип {0}"),
    (r"^const\s*\($", "группа констант"),
    (r"^const\s+", "константа"),
    (r"^var\s*\($", "группа переменных"),
    (r"^var\s+", "переменная"),
    (r"^func\s+Test", "unit-тест"),
    (r"^func\s+\(\w+\s+\*?(\w+)\)\s+(\w+)", "метод {1} типа {0}"),
    (r"^func\s+(\w+)", "функция {0}"),
    (r"^defer\s+", "отложенный вызов при выходе"),
    (r"^return\s+", "возврат значения"),
    (r"^return$", "выход из функции"),
    (r"^if\s+err\s*!=", "проверка ошибки"),
    (r"^if\s+errors\.Is", "сравнение с sentinel-ошибкой"),
    (r"^if\s+", "условие"),
    (r"^else\s+if\s+", "дополнительное условие"),
    (r"^else\s*\{?$", "ветка иначе"),
    (r"^for\s+", "цикл"),
    (r"^switch\s+", "переключатель"),
    (r"^case\s+", "ветка case"),
    (r"^select\s*\{?$", "ожидание каналов"),
    (r"^default\s*:", "ветка default"),
    (r"^continue$", "следующая итерация"),
    (r"^break$", "выход из цикла"),
    (r"^go\s+", "запуск горутины"),
    (r"^\}$", "конец блока"),
    (r"^\{$", "начало блока"),
    (r"^\)$", "конец списка аргументов"),
    (r"^\($", "начало списка аргументов"),
    (r"^}$", "конец блока"),
    (r"^}$", "конец блока"),
]

SQL_RULES: list[tuple[str, str]] = [
    (r"^-- \+goose Up$", "миграция вверх (goose)"),
    (r"^-- \+goose Down$", "откат миграции (goose)"),
    (r"^-- name:", "директива sqlc"),
    (r"^CREATE TABLE\s+(\w+)", "создаём таблицу {0}"),
    (r"^CREATE INDEX\s+(\w+)", "индекс {0}"),
    (r"^DROP TABLE\s+", "удаляем таблицу"),
    (r"^SELECT\s+", "выборка данных"),
    (r"^INSERT INTO\s+", "вставка строки"),
    (r"^UPDATE\s+", "обновление строк"),
    (r"^FROM\s+", "источник данных"),
    (r"^WHERE\s+", "фильтр строк"),
    (r"^ORDER BY\s+", "сортировка"),
    (r"^LIMIT\s+", "ограничение числа строк"),
    (r"^FOR UPDATE", "блокировка строк"),
    (r"^RETURNING\s+", "возврат вставленных полей"),
    (r"^VALUES\s+", "значения для INSERT"),
    (r"^PRIMARY KEY", "первичный ключ"),
    (r"^REFERENCES\s+", "внешний ключ"),
    (r"^CHECK\s+", "ограничение CHECK"),
    (r"^UNIQUE", "уникальность"),
    (r"^DEFAULT\s+", "значение по умолчанию"),
    (r"^\);$", "конец определения таблицы"),
]

BASH_RULES: list[tuple[str, str]] = [
    (r"^kubectl\s+", "команда kubectl"),
    (r"^docker\s+", "команда docker"),
    (r"^curl\s+", "HTTP-запрос curl"),
    (r"^psql\s+", "запрос к Postgres"),
    (r"^go\s+test", "запуск тестов Go"),
    (r"^kcat\s+", "чтение/запись Kafka"),
    (r"^EOF$", "конец heredoc"),
    (r"^apiVersion:", "версия API Kubernetes"),
    (r"^kind:", "тип ресурса Kubernetes"),
    (r"^metadata:", "метаданные ресурса"),
    (r"^spec:", "спецификация ресурса"),
    (r"^#", "комментарий bash"),
]

YAML_RULES: list[tuple[str, str]] = [
    (r"^apiVersion:", "версия API"),
    (r"^kind:", "тип Kubernetes-ресурса"),
    (r"^metadata:", "имя и namespace"),
    (r"^  name:", "имя объекта"),
    (r"^  namespace:", "namespace"),
    (r"^  labels:", "метки"),
    (r"^spec:", "желаемое состояние"),
    (r"^  partitions:", "число партиций топика"),
    (r"^  replicas:", "число реплик"),
    (r"^  config:", "конфигурация Kafka"),
    (r"^    retention\.ms:", "время хранения сообщений"),
]

JSON_RULES: list[tuple[str, str]] = [
    (r'^"schema_version"', "версия схемы события"),
    (r'^"event_id"', "уникальный id события"),
    (r'^"event_type"', "тип события"),
    (r'^"order_id"', "идентификатор заказа"),
    (r'^"user_id"', "идентификатор пользователя"),
    (r'^"product_id"', "идентификатор товара"),
    (r'^"pickup_parking_id"', "паркинг забора"),
    (r'^"weight_g"', "вес в граммах"),
    (r'^"dropoff_[xy]"', "координата доставки"),
    (r'^"created_at"', "время создания"),
    (r"^\{$", "начало JSON-объекта"),
    (r"^\}$", "конец JSON-объекта"),
]

MERMAID_RULES: list[tuple[str, str]] = [
    (r"^sequenceDiagram$", "диаграмма последовательности"),
    (r"^participant\s+", "участник сценария"),
    (r"^.+->>.+", "синхронное сообщение"),
    (r"^.+-->>.+", "ответ/асинхронное сообщение"),
]

TEXT_RULES: list[tuple[str, str]] = [
    (r"^users\s", "связь users с orders"),
    (r"^orders\.", "связь заказа с дроном"),
    (r"^POST\s", "HTTP POST"),
    (r"^Клиент\s", "поток от клиента"),
    (r"^Backend\s", "компонент Backend"),
    (r"^dispatcher/", "корень сервиса dispatcher"),
    (r"^├──", "ветка дерева каталогов"),
    (r"^│\s+├──", "вложенная ветка"),
    (r"^│\s+└──", "последняя вложенная ветка"),
    (r"^└──", "последняя ветка"),
    (r"^[┌└├│▼]", "элемент ASCII-диаграммы"),
    (r"^in-memory", "реестр в памяти"),
    (r"^gRPC", "вызов gRPC"),
    (r"^SELECT\s", "SQL-запрос"),
    (r"^--\s", "SQL-комментарий"),
]


def describe_line(line: str, lang: str) -> str:
    stripped = line.strip()
    if not stripped:
        return "пустая строка"
    lang = lang.lower()

    if stripped in ("{", "}", "});", "},", "(", ")", "});"):
        return "граница блока"

    rules_map = {
        "go": GO_RULES,
        "golang": GO_RULES,
        "sql": SQL_RULES,
        "bash": BASH_RULES,
        "sh": BASH_RULES,
        "shell": BASH_RULES,
        "yaml": YAML_RULES,
        "yml": YAML_RULES,
        "json": JSON_RULES,
        "mermaid": MERMAID_RULES,
        "text": TEXT_RULES,
        "": TEXT_RULES,
    }
    rules = rules_map.get(lang, [])
    hit = _match_rules(stripped, rules)
    if hit:
        return hit

    # Общие эвристики по содержимому
    if ":= " in stripped or re.search(r"\w+\s*=\s*", stripped):
        return "присваивание"
    if stripped.endswith(","):
        return "поле или аргумент"
    if lang in SLASH_LANGS:
        if "`json:" in stripped:
            return "тег сериализации JSON"
        if stripped.startswith("}"):
            return "закрытие блока"
        if "err" in stripped.lower():
            return "работа с ошибкой"
        if "ctx" in stripped:
            return "контекст запроса"
        if "kafka" in stripped.lower():
            return "работа с Kafka"
        if "log." in stripped:
            return "логирование"
        return "строка кода Go"
    if lang == "sql":
        return "SQL-выражение"
    if lang in ("bash", "sh", "shell") or (lang == "" and stripped.startswith(("curl", "psql", "go ", "kcat"))):
        return "команда shell"
    if lang in ("yaml", "yml"):
        return "параметр YAML"
    if lang == "json":
        return "поле JSON"
    if lang == "mermaid":
        return "шаг диаграммы"
    if lang in ("text", ""):
        if "──" in stripped or "►" in stripped or "┐" in stripped:
            return "стрелка потока данных"
        return "строка схемы"
    return "строка конфигурации"


def append_comment(line: str, lang: str, comment: str) -> str:
    prefix = comment_prefix(lang)
    stripped = line.rstrip()
    if not stripped:
        return line
    lang = lang.lower()
    if lang in SLASH_LANGS:
        return f"{stripped}  // {comment}"
    if lang == "sql":
        return f"{stripped}  -- {comment}"
    if lang == "mermaid":
        return f"{stripped}  %% {comment}"
    return f"{stripped}  # {comment}"


def comment_block(body: str, lang: str) -> tuple[str, int]:
    lines = body.splitlines(keepends=True)
    out: list[str] = []
    changed = 0
    for line in lines:
        raw = line.rstrip("\n")
        content = dedupe_line_comment(raw, lang)
        suffix = "\n" if line.endswith("\n") else ""
        if not content.strip():
            out.append(line)
            continue
        if line_has_comment(content, lang):
            out.append(content + suffix)
            continue
        comment = describe_line(content, lang)
        new_line = append_comment(content, lang, comment)
        if not line.endswith("\n") and line == lines[-1]:
            out.append(new_line)
        else:
            out.append(new_line + "\n")
        changed += 1
    return "".join(out), changed


def process_course(text: str) -> tuple[str, dict[str, int]]:
    m3 = text.index(M3_START)
    m6 = text.index(M6_START)
    stats = {"m3": 0, "m4": 0, "m5": 0, "blocks": 0}

    parts: list[str] = []
    last = 0
    for m in FENCE_RE.finditer(text):
        start = m.start()
        parts.append(text[last:start])
        if m3 <= start < m6:
            mod = module_for_offset(text, start)
            lang = m.group(2) or ""
            new_body, n = comment_block(m.group(3), lang)
            stats[mod or "m3"] += n
            stats["blocks"] += 1
            parts.append(f"{m.group(1)}{lang}\n{new_body}```\n")
        else:
            parts.append(m.group(0))
        last = m.end()
    parts.append(text[last:])
    return "".join(parts), stats


def main() -> int:
    text = COURSE.read_text(encoding="utf-8")
    new_text, stats = process_course(text)
    if new_text != text:
        COURSE.write_text(new_text, encoding="utf-8")
    print("Модули 3–5: добавлено комментариев")
    print(f"  M3: {stats['m3']} строк")
    print(f"  M4: {stats['m4']} строк")
    print(f"  M5: {stats['m5']} строк")
    print(f"  блоков кода: {stats['blocks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
