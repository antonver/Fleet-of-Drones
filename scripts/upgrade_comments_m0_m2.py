#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Убирает шумные построчные комментарии и оставляет только педагогические в M0–M2.

Идемпотентен: повторный запуск не дублирует комментарии и не ломает хорошие пояснения.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "drone-delivery-course.md"

M0_MARKER = "## Модуль 0."
M3_MARKER = "## Модуль 3."

M2_LEARNING_HEADING = "#### Как учить код с курса"
M2_LEARNING_BLOCK = """#### Как учить код с курса

- Не заучивай каждую строку — пойми паттерн, напиши по памяти, сравни с образцом.
- Для boilerplate (`main.go`, роутер) — скопируй один раз, дальше меняй под свои эндпоинты.
- Для бизнес-логики (`CreateOrder`, JWT) — читай построчно, объясняй вслух, перепиши без подглядывания.
"""

CYRILLIC = re.compile(r"[а-яА-ЯёЁ]")
BOX_CHARS = re.compile(r"[┌└├│┐┘┤┬┴┼─╔╗╚╝║]")
CAPTION_RE = re.compile(r"^\*(Схема|Диаграмма|Структура|Happy path|Миграция):\*")

FENCE_OPEN = re.compile(r"^```(\w+)?\s*$")

# Шум из comment_m0_m2.py и похожие «очевидные» подписи.
NOISE_PHRASES = frozenset(
    {
        "строка примера",
        "рамка ASCII-диаграммы",
        "пустая строка",
        "конец блока",
        "закрывающая фигурная скобка",
        "открывающая фигурная скобка",
        "начало блока",
        "конец блока импортов",
        "начало блока импортов",
        "объявление имени пакета",
        "продолжение списка полей",
        "описание структуры данных",
        "интерфейс — контракт для реализации",
        "объявление функции",
        "метод структуры",
        "возврат значения из функции",
        "проверка ошибки",
        "условная ветка",
        "альтернативная ветка",
        "дополнительное условие",
        "отложенный вызов при выходе из функции",
        "объявление переменной уровня пакета",
        "группа констант",
        "объявление константы",
        "объявление нового типа",
        "собственный тип ключа context",
        "скобка структуры кода",
        "направление потока данных",
        "шаг happy path от клиента",
        "элемент блок-схемы",
        "каталог backend-сервиса",
        "корень исходного репозитория",
        "целевая структура монорепо",
        "обращение к сервису на локальной машине",
        "отправляем JSON-ошибку клиенту",
        "отправляем успешный JSON-ответ",
        "читаем HTTP-заголовок",
        "передаём управление следующему handler",
        "кладём значение в context запроса",
        "достаём context из запроса",
        "читаем JSON из тела запроса",
        "работа с bcrypt-хэшем пароля",
        "создание или разбор JWT",
        "однострочный SQL-запрос с одной строкой результата",
        "сканируем колонки SQL в поля структуры",
        "SQL-запрос к таблице users",
        "SQL-вставка новой строки",
        "SQL-обновление существующей строки",
        "работаем с UUID",
        "map для быстрого поиска",
        "продолжение многострочной команды",
        "создаём каталог",
        "инициализируем Go-модуль",
        "компилируем и запускаем Go-программу",
        "запускаем unit-тесты",
        "записываем содержимое в файл",
        "создаём локальный Kubernetes-кластер Kind",
        "применяем манифесты в кластер",
        "ждём готовности pod",
        "запускаем контейнер",
        "смотрим или настраиваем Docker-сеть",
        "базовый образ этапа сборки",
        "рабочая директория внутри образа",
        "копируем исходники в образ",
        "скачиваем Go-зависимости",
        "выполняем команду при сборке образа",
        "команда запуска контейнера",
        "тип ресурса — кластер Kind",
        "версия API Kind",
        "имя кластера",
        "патч зеркала локального registry",
        "список узлов кластера",
        "узел control-plane с Ingress",
        "метка ingress-ready для nginx",
        "проброс портов на хост",
        "порт внутри контейнера узла",
        "порт на машине разработчика",
        "протокол проброса порта",
        "рабочий узел для pod",
        "цели без артефактов на диске",
        "цель: поднять Kind и ingress",
        "цель: удалить кластер Kind",
        "цель: запустить compose-стек",
        "цель: остановить compose",
        "цель: проверить инфраструктуру",
        "цель: собрать и запушить backend-образ",
        "запуск цели Makefile",
        "HTTP-запрос к API",
        "сохраняем access token в переменную shell",
        "подключаемся к Postgres и выполняем SQL",
        "создаём таблицу пользователей",
        "таблица refresh-токенов",
        "первичный ключ строки",
        "внешний ключ на users",
        "поле обязательно к заполнению",
        "значение по умолчанию",
        "уникальное значение в столбце",
        "удаляем таблицу при откате",
        "директива goose: применить миграцию",
        "директива goose: откатить миграцию",
        "отрезаем префикс Bearer из заголовка",
        "компонент Postgres",
        "вызов по gRPC",
        "пояснение к элементу дерева",
        "строка markdown-таблицы в примере",
        "компонент или топик Kafka",
        "сервис Dispatcher",
        "сервис Backend API",
        "симулятор или сущность дрона",
        "точка входа в Kubernetes",
        "цикл",
        "ветвление switch",
        "вариант в switch",
        "ветка по умолчанию",
        "импорт одного пакета",
        "тестовая функция",
        "тест провален — останавливаем выполнение",
        "тест провален с форматированным сообщением",
        "перехватываем ответ хендлера в тесте",
        "собираем фейковый HTTP-запрос для теста",
        "HTTP-статус ответа",
        "HTTP-метод запроса",
        "оборачиваем функцию в http.Handler",
        "тело входящего запроса",
        "начинаем SQL-транзакцию",
        "фиксируем транзакцию",
        "откатываем транзакцию при ошибке",
        "выполняем SQL без возврата строк",
        "генерируем криптостойкие случайные байты",
        "хэшируем refresh-токен для хранения в БД",
        "кодируем байты в base64url строку",
        "сравниваем ошибку с эталоном",
        "приводим ошибку к типу Postgres",
        "создаём map или слайс",
    }
)

PEDAGOGICAL_MARKERS = (
    "запомни:",
    "важно:",
    "почему",
    "паттерн",
    "аналог",
    "маппит",
    "нарушен",
    "единственное место",
    "не клади",
    "кэш",
    "сначала ",
    "без него",
    "в БД храним",
    "сравниваем",
    "короткий TTL",
    "каскадно",
    "генерирует Postgres",
)

# (lang|None, regex, comment) — None = любой кодовый язык
PEDAGOGICAL_RULES: list[tuple[str | None, re.Pattern[str], str]] = [
    (
        "dockerfile",
        re.compile(r"^COPY\s+go\.mod"),
        "сначала go.mod go.sum — Docker переиспользует слой, если менялся только код",
    ),
    (
        "yaml",
        re.compile(r"containerdConfigPatches"),
        "зеркало registry: без него придётся kind load docker-image на каждый билд",
    ),
    (
        "yaml",
        re.compile(r"hostPort:\s*8080"),
        "снаружи :8080 → внутри кластера nginx Ingress слушает :80",
    ),
    (
        "go",
        re.compile(r"bcrypt\.CompareHashAndPassword"),
        "сравниваем bcrypt-хэш из БД с введённым паролем, не plain text",
    ),
    (
        "go",
        re.compile(r"strings\.CutPrefix\(.*Bearer"),
        "Authorization: отрезаем префикс Bearer перед разбором JWT",
    ),
    (
        "go",
        re.compile(r"jwt\.NewWithClaims"),
        "access token — короткий TTL (~15 мин); refresh хранится отдельно в Postgres",
    ),
    (
        "go",
        re.compile(r"defer\s+.*\.Close\("),
        "запомни: defer закрывает ресурс при выходе из функции",
    ),
    (
        "sql",
        re.compile(r"REFERENCES users\(id\) ON DELETE CASCADE"),
        "при удалении user каскадно чистим связанные refresh_tokens",
    ),
    (
        "sql",
        re.compile(r"token_hash\s+TEXT"),
        "в БД храним SHA-256 хэш refresh-токена, не сам токен",
    ),
    (
        "sql",
        re.compile(r"password_hash\s+TEXT"),
        "в Postgres только bcrypt-хэш — plain password никогда не сохраняем",
    ),
    (
        "sql",
        re.compile(r"gen_random_uuid\(\)"),
        "UUID генерирует Postgres — не нужно uuid.New() в INSERT",
    ),
    (
        "go",
        re.compile(r"GetByEmail\(ctx context\.Context"),
        "ctx — дедлайн/отмена запроса; прокидывай из r.Context()",
    ),
    (
        "makefile",
        re.compile(r"^REGISTRY\s*\?="),
        "локальный registry Kind — образы пушим сюда, не в Docker Hub",
    ),
    (
        "bash",
        re.compile(r"^kind create cluster"),
        "Kind = Kubernetes в Docker; конфиг задаёт порты и зеркало registry",
    ),
    (
        "bash",
        re.compile(r"^docker run.*kind-registry"),
        "локальный registry на :5001 — Kind тянет образы через containerd mirror",
    ),
]

ASCII_CAPTIONS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"React SPA", re.DOTALL),
        "*Схема:* клиент → Ingress → Backend → Postgres/Kafka/Redis → Dispatcher → дроны → ClickHouse/Airflow/ML.",
    ),
    (
        re.compile(r"^Клиент → POST /api/v1/orders", re.MULTILINE),
        "*Happy path:* POST заказа → outbox/Kafka → назначение дрона → телеметрия → delivered в UI.",
    ),
    (
        re.compile(r"^drone-delivery/", re.MULTILINE),
        "*Структура:* монорепо — отдельный каталог под каждый сервис, deploy и proto.",
    ),
    (
        re.compile(r"^backend/", re.MULTILINE),
        "*Структура:* слои backend — cmd (composition root), internal по доменам, migrations.",
    ),
    (
        re.compile(r"^FleetOfDrones/", re.MULTILINE),
        "*Миграция:* исходный scaffold репозитория → целевая структура курса.",
    ),
]


def comment_style(lang: str | None) -> tuple[str, str]:
    lang = (lang or "").lower()
    if lang == "go":
        return "//", " // "
    if lang == "sql":
        return "--", " -- "
    return "#", " # "


def is_good_comment(text: str) -> bool:
    t = text.strip().rstrip(";").strip()
    if not t or not CYRILLIC.search(t):
        return False
    if t in NOISE_PHRASES:
        return False
    low = t.lower()
    if any(m in low for m in PEDAGOGICAL_MARKERS):
        return True
    if len(t) >= 42:
        return True
    if any(ch in t for ch in ("—", "→", "->")):
        return True
    return False


def is_ascii_block(lang: str | None, body: list[str]) -> bool:
    lang_key = (lang or "").lower()
    if lang_key in ("text", ""):
        return True
    joined = "".join(body)
    if BOX_CHARS.search(joined):
        return True
    if any("├──" in line or "└──" in line for line in body):
        return True
    if any("→" in line and re.search(r"(POST|GET|Kafka|Dispatcher)", line) for line in body):
        return True
    return False


def ascii_caption(body: list[str]) -> str:
    sample = "\n".join(body)
    for pattern, caption in ASCII_CAPTIONS:
        if pattern.search(sample):
            return caption
    if BOX_CHARS.search(sample):
        return "*Диаграмма:* схема компонентов и потоков данных курса."
    if "├──" in sample or "└──" in sample:
        return "*Структура:* дерево каталогов репозитория."
    return "*Диаграмма:* ASCII-схема из модуля."


def strip_ascii_line(line: str) -> str:
    """Убираем любые inline-комментарии внутри ASCII (и #, и //)."""
    if "//" in line:
        code = line.split("//", 1)[0]
        if code.strip():
            return code.rstrip() + ("\n" if line.endswith("\n") else "")
    if "#" in line:
        code = line.split("#", 1)[0]
        if code.strip() or not line.strip():
            return code.rstrip() + ("\n" if line.endswith("\n") else "")
    return line


def strip_code_line(line: str, lang: str | None) -> tuple[str, int]:
    """Возвращает (строка, число удалённых inline-комментариев)."""
    removed = 0
    raw = line.rstrip("\n")
    lang_key = (lang or "").lower()

    if lang_key == "go":
        if raw.strip().startswith("//") and CYRILLIC.search(raw):
            comment = raw.strip()[2:].strip()
            if not is_good_comment(comment):
                removed += 1
                return "", removed
            return line, removed
        if "//" in raw:
            code, tail = raw.split("//", 1)
            comment = tail.strip()
            if CYRILLIC.search(tail) and not is_good_comment(comment):
                removed += 1
                return code.rstrip() + ("\n" if line.endswith("\n") else ""), removed
        return line, removed

    if lang_key == "sql":
        if raw.strip().startswith("--") and CYRILLIC.search(raw):
            comment = raw.strip()[2:].strip()
            if not is_good_comment(comment):
                removed += 1
                return "", removed
            return line, removed
        if "--" in raw:
            code, tail = raw.split("--", 1)
            comment = tail.strip()
            if CYRILLIC.search(tail) and not is_good_comment(comment):
                removed += 1
                return code.rstrip() + ("\n" if line.endswith("\n") else ""), removed
        return line, removed

    # bash, yaml, dockerfile, makefile, ...
    stripped = raw.strip()
    if stripped.startswith("#") and CYRILLIC.search(stripped):
        comment = stripped.lstrip("#").strip()
        if comment in NOISE_PHRASES or (not is_good_comment(comment) and comment != stripped.lstrip("#")):
            # Оставляем осмысленные bash-заголовки вроде «# 1. Регистрация»
            if re.match(r"^\d+\.", comment) or "раскомментируй" in comment.lower():
                return line, removed
            if comment in NOISE_PHRASES or comment == "пустая строка":
                removed += 1
                return "", removed
        return line, removed

    if "#" in raw:
        code, tail = raw.split("#", 1)
        comment = tail.strip()
        if CYRILLIC.search(tail) and not is_good_comment(comment):
            if not code.strip() and comment == "пустая строка":
                removed += 1
                return "", removed
            removed += 1
            return code.rstrip() + ("\n" if line.endswith("\n") else ""), removed

    return line, removed


def line_has_comment(line: str, lang: str | None) -> bool:
    lang_key = (lang or "").lower()
    if lang_key == "go":
        return "//" in line and CYRILLIC.search(line.split("//", 1)[1])
    if lang_key == "sql":
        return "--" in line and CYRILLIC.search(line.split("--", 1)[1])
    if "#" in line:
        part = line.split("#", 1)[1]
        return bool(CYRILLIC.search(part))
    return False


def annotate_line(line: str, lang: str | None, comment: str) -> str:
    _, suffix = comment_style(lang)
    raw = line.rstrip("\n")
    if not raw.strip():
        return line
    return raw + suffix + comment + ("\n" if line.endswith("\n") else "")


def dedupe_pedagogical_comments(body: list[str], lang: str | None) -> tuple[list[str], int]:
    """Убирает повтор одной и той же педагогической подписи внутри блока."""
    seen: set[str] = set()
    out: list[str] = []
    removed = 0
    for line in body:
        if not line_has_comment(line, lang):
            out.append(line)
            continue
        tail = re.split(r"//|--|#", line, maxsplit=1)[-1].strip()
        if tail in seen:
            code = re.split(r"//|--|#", line, maxsplit=1)[0].rstrip()
            out.append(code + ("\n" if line.endswith("\n") else ""))
            removed += 1
            continue
        if tail:
            seen.add(tail)
        out.append(line)
    return out, removed


def apply_pedagogical(body: list[str], lang: str | None) -> tuple[list[str], int]:
    lang_key = (lang or "").lower()
    if is_ascii_block(lang, body):
        return body, 0

    block_comments: set[str] = set()
    for line in body:
        if line_has_comment(line, lang):
            block_comments.add(re.split(r"//|--|#", line, maxsplit=1)[-1].strip())

    out: list[str] = []
    added = 0
    since_comment = 99
    used_rule_comments: set[str] = set()

    for line in body:
        stripped = line.strip()
        if not stripped:
            out.append(line)
            since_comment += 1
            continue

        new_line = line
        if line_has_comment(line, lang) and is_good_comment(
            re.split(r"//|--|#", line, maxsplit=1)[-1]
        ):
            since_comment = 0
            out.append(new_line)
            continue

        matched = False
        for rule_lang, pattern, comment in PEDAGOGICAL_RULES:
            if rule_lang is not None and rule_lang != lang_key:
                continue
            if comment in used_rule_comments or comment in block_comments:
                continue
            if pattern.search(stripped) and since_comment >= 1:
                if line_has_comment(line, lang):
                    tail = re.split(r"//|--|#", line, maxsplit=1)[-1].strip()
                    if comment in tail or tail.endswith(comment):
                        since_comment = 0
                        matched = True
                        break
                if not line_has_comment(line, lang):
                    new_line = annotate_line(line, lang, comment)
                    added += 1
                    since_comment = 0
                    used_rule_comments.add(comment)
                    block_comments.add(comment)
                    matched = True
                break

        if not matched:
            since_comment += 1
        out.append(new_line)

    return out, added


def process_code_block(body: list[str], lang: str | None) -> tuple[list[str], int, int]:
    removed = 0
    added = 0

    if is_ascii_block(lang, body):
        clean = [strip_ascii_line(line) for line in body]
        removed += sum(
            1 for a, b in zip(body, clean) if a != b and (a.strip() or b.strip())
        )
        return clean, removed, 0

    clean: list[str] = []
    for line in body:
        new_line, n = strip_code_line(line, lang)
        removed += n
        if (lang or "").lower() == "sql" and re.search(r"^\s*SELECT\b", new_line) and "bcrypt-хэш" in new_line:
            code = new_line.split("--", 1)[0].rstrip()
            new_line = code + ("\n" if line.endswith("\n") else "")
            removed += 1
        clean.append(new_line)

    clean, added = apply_pedagogical(clean, lang)
    clean, deduped = dedupe_pedagogical_comments(clean, lang)
    removed += deduped
    return clean, removed, added

def ensure_m2_learning_section(chunk: str) -> tuple[str, bool]:
    if M2_LEARNING_HEADING in chunk:
        return chunk, False
    anchor = "> Если хочешь попробовать Gin — мини-задание в [Модуле 14](#мини-задание-gin-перепиши-роутер-на-gin)."
    if anchor not in chunk:
        anchor = "### Пример"
    return chunk.replace(anchor, M2_LEARNING_BLOCK + "\n" + anchor, 1), True


def process_chunk(chunk: str) -> tuple[str, dict[str, int], list[tuple[str, str]]]:
    lines = chunk.splitlines(keepends=True)
    out: list[str] = []
    stats = {"removed": 0, "added": 0, "captions": 0, "m2_section": 0}
    examples: list[tuple[str, str]] = []

    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.startswith("```"):
            out.append(line)
            i += 1
            continue

        lang_match = FENCE_OPEN.match(line.strip())
        lang = lang_match.group(1) if lang_match else None

        body: list[str] = []
        i += 1
        while i < len(lines) and not lines[i].startswith("```"):
            body.append(lines[i])
            i += 1

        before_sample = "".join(body[:3])
        new_body, removed, added = process_code_block(body, lang)
        stats["removed"] += removed
        stats["added"] += added

        if is_ascii_block(lang, new_body):
            caption = ascii_caption(new_body)
            existing_caps: list[str] = []
            while out and CAPTION_RE.match(out[-1].strip()):
                existing_caps.insert(0, out.pop().strip())
            if existing_caps == [caption]:
                out.append(caption + "\n")
            else:
                stats["removed"] += len(existing_caps)
                out.append(caption + "\n")
                stats["added"] += 1
                stats["captions"] += 1

        if removed > 0 and len(examples) < 3:
            after_sample = "".join(new_body[:3])
            examples.append((before_sample[:200], after_sample[:200]))

        out.append(line)
        out.extend(new_body)
        if i < len(lines):
            out.append(lines[i])  # closing ```
        i += 1

    return "".join(out), stats, examples


def process_course(text: str) -> tuple[str, dict[str, int], list[tuple[str, str]]]:
    m0 = text.index(M0_MARKER)
    m3 = text.index(M3_MARKER)
    prefix = text[:m0]
    chunk = text[m0:m3]
    suffix = text[m3:]

    chunk, m2_added = ensure_m2_learning_section(chunk)
    chunk, stats, examples = process_chunk(chunk)
    if m2_added:
        stats["m2_section"] = 1
        stats["added"] += 1

    return prefix + chunk + suffix, stats, examples


def main() -> int:
    text = COURSE.read_text(encoding="utf-8")
    new_text, stats, examples = process_course(text)

    if new_text != text:
        COURSE.write_text(new_text, encoding="utf-8")

    print("UTF-8 verify:", COURSE.read_text(encoding="utf-8")[:30])
    print(f"lines_removed: {stats['removed']}")
    print(f"lines_added: {stats['added']} (captions={stats['captions']}, m2_section={stats['m2_section']})")
    print("\nBefore / after examples:")
    for idx, (before, after) in enumerate(examples, 1):
        print(f"\n--- Example {idx} BEFORE ---")
        print(before)
        print(f"--- Example {idx} AFTER ---")
        print(after)

    return 0


if __name__ == "__main__":
    sys.exit(main())
