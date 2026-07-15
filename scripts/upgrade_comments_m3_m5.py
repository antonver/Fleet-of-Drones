#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Upgrade code comments in drone-delivery-course.md for modules 3–5.

Removes noisy auto-comments (# строка примера, # граница блока, …).
Adds pedagogical Russian comments sparingly on CreateOrder/outbox, Kafka,
Dispatcher (idempotency, commit, partition keys).

Idempotent: re-run strips its own generic noise and re-applies rules.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"

M3 = "## Модуль 3. Backend API (Go): паркинги, дроны, товары, заказы"
M6 = "## Модуль 6. gRPC-протокол Dispatcher ↔ Drone"

FENCE_OPEN = re.compile(r"^```(\w+)?\s*$")
CYRILLIC = re.compile(r"[\u0400-\u04FF]")

COMMENT_MARKER = {
    "go": "//",
    "json": "//",
    "sql": "--",
    "bash": "#",
    "sh": "#",
    "yaml": "#",
    "yml": "#",
    "text": "#",
    "": "#",
}

# Trailing comments to remove (substring match on comment text, lowercased)
NOISE_SUBSTRINGS = frozenset(
    {
        "строка примера",
        "рамка ascii",
        "пустая строка",
        "граница блока",
        "конец блока",
        "закрытие блока",
        "поле или аргумент",
        "строка кода go",
        "строка кода",
        "проверка ошибки",
        "возврат значения",
        "присваивание",
        "условие",
        "цикл",
        "ветка case",
        "ожидание каналов",
        "следующая итерация",
        "выход из функции",
        "отложенный вызов при выходе",
        "тег сериализации json",
        "работа с ошибкой",
        "работа с kafka",
        "импорт зависимостей",
        "поле манифеста kubernetes",
        "параметр yaml",
        "версия api",
        "тип kubernetes-ресурса",
        "тип ресурса kubernetes",
        "метаданные ресурса",
        "спецификация ресурса",
        "имя и namespace",
        "желаемое состояние",
        "команда kubectl",
        "конец heredoc",
        "корень сервиса dispatcher",
        "ветка дерева каталогов",
        "вложенная ветка",
        "последняя вложенная ветка",
        "последняя ветка",
        "элемент ascii-диаграммы",
        "начало json-объекта",
        "конец json-объекта",
        "граница объекта json",
        "версия схемы события",
        "тип события",
        "идентификатор заказа",
        "идентификатор пользователя",
        "идентификатор товара",
        "паркинг забора",
        "вес в граммах",
        "координата доставки",
        "время создания",
        "число реплик",
        "размер pvc",
        "sql-выражение",
        "конец определения таблицы",
        "фильтр строк",
        "вставка строки",
        "обновление строк",
        "значения для insert",
        "возврат вставленных полей",
        "выборка данных",
        "удаляем таблицу",
        "http-запрос curl",
        "запрос к postgres",
        "чтение/запись kafka",
        "чтение сообщений из топика kafka",
    }
)

# Regex noise on comment text
NOISE_REGEX = re.compile(
    r"^(пакет |структура |метод |функция |интерфейс |создаём таблицу |индекс idx_|"
    r"создание таблицы|миграция вверх|откат миграции|директива sqlc)$",
    re.I,
)


@dataclass
class Stats:
    removed: int = 0
    added: int = 0
    kept: int = 0
    blocks: int = 0
    by_module: dict[str, dict[str, int]] = field(default_factory=dict)

    def bump(self, module: str, key: str, n: int = 1) -> None:
        self.by_module.setdefault(module, {})
        self.by_module[module][key] = self.by_module[module].get(key, 0) + n


def module_at(offset: int, text: str) -> str:
    m4 = text.index("## Модуль 4.")
    m5 = text.index("## Модуль 5.")
    if offset < m4:
        return "M3"
    if offset < m5:
        return "M4"
    return "M5"


def norm_lang(tag: str | None) -> str:
    if not tag:
        return ""
    t = tag.lower()
    return {"yml": "yaml", "sh": "bash"}.get(t, t)


def marker_for(lang: str) -> str:
    return COMMENT_MARKER.get(lang, "#")


def _find_slash_slash(line: str) -> int | None:
    """Index of // comment start outside Go/JSON strings and backticks."""
    in_single = in_double = in_backtick = False
    escape = False
    i = 0
    while i < len(line) - 1:
        c = line[i]
        if escape:
            escape = False
            i += 1
            continue
        if c == "\\" and (in_single or in_double):
            escape = True
            i += 1
            continue
        if not in_single and not in_double and not in_backtick:
            if c == '"':
                in_double = True
                i += 1
                continue
            if c == "'":
                in_single = True
                i += 1
                continue
            if c == "`":
                in_backtick = True
                i += 1
                continue
            if c == "/" and line[i + 1] == "/":
                return i
        else:
            if in_double and c == '"':
                in_double = False
            elif in_single and c == "'":
                in_single = False
            elif in_backtick and c == "`":
                in_backtick = False
        i += 1
    return None


def _find_hash_comment(line: str) -> int | None:
    """Index of # comment start outside double-quoted strings."""
    in_double = False
    escape = False
    i = 0
    while i < len(line):
        c = line[i]
        if escape:
            escape = False
            i += 1
            continue
        if c == "\\" and in_double:
            escape = True
            i += 1
            continue
        if not in_double:
            if c == '"':
                in_double = True
            elif c == "#":
                return i
        elif c == '"':
            in_double = False
        i += 1
    return None


def split_comment(line: str, lang: str) -> tuple[str, str | None]:
    """Return (code_part, comment_text or None)."""
    if lang in ("go", "json"):
        idx = _find_slash_slash(line)
        if idx is None:
            return line.rstrip(), None
        code = line[:idx].rstrip()
        comment = line[idx + 2 :].strip()
        return code, comment or None
    if lang == "sql":
        if line.lstrip().startswith("--"):
            return "", line.lstrip()[2:].strip() or None
        idx = line.find("--")
        if idx == -1:
            return line.rstrip(), None
        return line[:idx].rstrip(), line[idx + 2 :].strip() or None
    if lang in ("bash", "yaml", "text", ""):
        idx = _find_hash_comment(line)
        if idx is None:
            return line.rstrip(), None
        code = line[:idx].rstrip()
        comment = line[idx + 1 :].strip()
        return code, comment or None
    return line.rstrip(), None


def is_noise_comment(comment: str) -> bool:
    c = comment.strip()
    low = c.lower()
    if any(n in low for n in NOISE_SUBSTRINGS):
        return True
    if NOISE_REGEX.match(low):
        return True
    if low.startswith("пакет ") or low.startswith("структура "):
        return True
    if low.startswith("метод ") and " типа " in low:
        return True
    if low.startswith("функция "):
        return True
    if low.startswith("интерфейс "):
        return True
    if low.startswith("создаём таблицу"):
        return True
    if low.startswith("индекс "):
        return True
    return False


def is_pedagogical_comment(comment: str) -> bool:
    """Keep comments that teach non-obvious behavior."""
    c = comment.strip()
    if not CYRILLIC.search(c):
        return True  # English / technical — keep
    if is_noise_comment(c):
        return False
    keep_markers = (
        "запомни",
        "не делай",
        "не коммит",
        "at-least-once",
        "идемпотент",
        "for update",
        "outbox",
        "dual-write",
        "порядок",
        "транзакц",
        "relay",
        "partition",
        "партиц",
        "ключ",
        "offset",
        "pending",
        "poison",
        "dlq",
        "422",
        "skip",
        "retry",
        "highest battery",
        "markassigned",
        "верни именно",
        "всегда ",
        "например",
    )
    low = c.lower()
    return any(k in low for k in keep_markers)


def join_comment(code: str, lang: str, comment: str) -> str:
    m = marker_for(lang)
    sep = "  " if lang in ("go", "json", "sql") else " "
    return f"{code}{sep}{m} {comment}"


# (regex on code without comment, comment to add) — first match wins
PEDAGOGICAL: dict[str, list[tuple[str, str]]] = {
    "go": [
        (r"ErrOutOfStock", "верни именно эту ошибку — хендлер мапит на 422 out_of_stock"),
        (r"GetForUpdate", "FOR UPDATE — блокируем строку товара от гонки за сток"),
        (r"WithTx\(ctx", "одна Postgres-транзакция: сток + order + outbox"),
        (r"DecrementStock", "декремент стока внутри той же tx, что INSERT order"),
        (r"InsertOutboxEvent", "outbox в той же tx — при commit оба или ни одного"),
        (r"kafkaProducer\.Publish", "НЕ ДЕЛАЙ ТАК — dual-write: заказ в БД, Kafka может упасть"),
        (r"FetchUnpublished", "только строки с published_at IS NULL"),
        (r"producer\.Publish\(ctx, ev\)", "сначала Kafka — при сбое после ack возможен дубликат (at-least-once)"),
        (r"MarkPublished", "помечаем только после успешного publish"),
        (r"return err // не помечаем", "не помечаем published — relay повторит на следующем тике"),
        (r"RequiredAcks:\s*kafka\.RequireAll", "acks=all — брокер подтвердил запись на всех ISR"),
        (r"Balancer:\s*&kafka\.Hash\{\}", "хэш по Key — один order_id всегда в одной партиции"),
        (r"Key:\s*\[\]byte\(ev\.OrderID\)", "ключ партиции = order_id — порядок событий заказа"),
        (r"FetchMessage\(ctx\)", "ручной fetch — offset коммитим сами, не автокоммит"),
        (r"CommitMessages\(ctx, m\) // poison", "poison message — в DLQ, коммитим чтобы не застрять"),
        (r"continue // НЕ коммитим", "ошибка обработки — offset не коммитим, Kafka переиграет"),
        (r"continue // заказ в pending", "нет дрона — не ошибка; коммитим чтобы не блокировать партицию"),
        (r"TryAssign\(ctx, ev\)", "идемпотентно: повторный OrderCreated не должен назначить второй раз"),
        (r"pending\.Enqueue", "дронов нет — в очередь pending, err=nil (не poison)"),
        (r"MarkAssigned\(", "атомарно помечаем дрон занятым до SendMission"),
        (r"MarkIdle\(drone\.ID\)", "откат реестра при сбое gRPC/Kafka publish"),
        (r"return assigned // remove only", "из pending удаляем только при assigned=true"),
        (r"return false // оставляем в pending", "err!=nil — оставляем в pending для retry"),
        (r"a\.mu\.RLock\(\)", "RWMutex: читатели (Kafka, retry, HTTP) не блокируют друг друга"),
        (r"FindDrone\(ev, ev\.WeightG\)", "вес из события — сверяем с max_payload_g дрона"),
        (r"GroupID:\s*\"backend-order-status\"", "отдельная consumer group — не мешает Dispatcher"),
        (r"continue // не коммитим — retry", "ошибка UPDATE orders — не коммитим offset"),
        (r"EventType\s+string.*OrderCreated", 'всегда "OrderCreated" — контракт Appendix B'),
        (r"EventType\s+string.*OrderStatusChanged", 'всегда "OrderStatusChanged"'),
        (r"Status\s+string.*assigned\|", "статусы по Appendix B; не откатывай delivered→assigned"),
    ],
    "sql": [
        (r"FOR UPDATE", "блокировка строки товара — без неё два заказа съедят один сток"),
        (r"published_at\s+TIMESTAMPTZ", "NULL = ещё не ушло в Kafka; relay поллит эти строки"),
        (r"WHERE published_at IS NULL", "partial index — быстрый poll неопубликованных событий"),
        (r"stock_qty > 0", "защита от ухода стока в минус при гонке"),
        (r"INSERT INTO outbox_events", "в той же транзакции, что INSERT orders"),
    ],
    "json": [
        (r'"schema_version"', "версия контракта — consumer может отвергнуть неизвестную"),
        (r'"weight_g"', "Dispatcher сверяет с max_payload_g дрона"),
        (r'"idempotency_key"', "повтор POST с тем же ключом → тот же order_id, без дубликата"),
        (r'"event_type".*OrderCreated', "тип для роутинга consumer и DLQ"),
    ],
    "yaml": [
        (r"partitions:\s*6", "6 партиций orders.v1 — ключ order_id"),
        (r"retention\.ms", "7 дней — можно переиграть consumer group с начала"),
    ],
    "bash": [
        (r"outbox_events", "проверка: событие записано и relay опубликовал"),
        (r"orders\.v1", "debug: OrderCreated с user_id и weight_g"),
        (r"order-status\.v1", "статусы assigned/delivered от Dispatcher"),
        (r"published_at IS NOT NULL", "relay успешно опубликовал в Kafka"),
    ],
    "text": [],
}


def pedagogical_comment(lang: str, code: str) -> str | None:
    rules = PEDAGOGICAL.get(lang, [])
    for pattern, comment in rules:
        if re.search(pattern, code):
            return comment
    return None


def process_line(line: str, lang: str, stats: Stats, module: str) -> str:
    stripped = line.rstrip("\n")
    suffix = "\n" if line.endswith("\n") else ""

    if not stripped.strip():
        return line

    # JSON: only strip noise — never add inline comments (fragile with string values)
    if lang == "json":
        code, comment = split_comment(stripped, lang)
        if comment and is_noise_comment(comment):
            stats.removed += 1
            stats.bump(module, "removed")
            suffix = "\n" if line.endswith("\n") else ""
            return code + suffix
        return line

    # Full-line Go comment — keep if pedagogical
    if lang == "go" and stripped.lstrip().startswith("//"):
        if CYRILLIC.search(stripped) and is_noise_comment(stripped.lstrip("/").strip()):
            stats.removed += 1
            stats.bump(module, "removed")
            return suffix  # drop noise full-line comment
        return line

    code, comment = split_comment(stripped, lang)

    if comment:
        if is_pedagogical_comment(comment):
            stats.kept += 1
            stats.bump(module, "kept")
            return line
        if is_noise_comment(comment):
            stats.removed += 1
            stats.bump(module, "removed")
            # fall through — may add pedagogical below
        else:
            # unknown cyrillic — treat as keep
            stats.kept += 1
            stats.bump(module, "kept")
            return line

    # ASCII / tree diagrams: no inline comments
    if lang in ("text", "") and ("├──" in code or "└──" in code or "│" in code):
        return code + suffix

    new_comment = pedagogical_comment(lang, code)
    if new_comment:
        stats.added += 1
        stats.bump(module, "added")
        return join_comment(code, lang, new_comment) + suffix

    return code + suffix


def process_section(chunk: str, stats: Stats, text: str, chunk_start: int) -> str:
    lines = chunk.split("\n")
    out: list[str] = []
    i = 0
    pos = chunk_start

    while i < len(lines):
        line = lines[i]
        if FENCE_OPEN.match(line):
            m = FENCE_OPEN.match(line)
            lang = norm_lang(m.group(1) if m else None)
            module = module_at(pos, text)
            out.append(line)
            pos += len(line) + 1
            i += 1
            body: list[str] = []
            while i < len(lines) and lines[i].strip() != "```":
                body.append(lines[i])
                pos += len(lines[i]) + 1
                i += 1
            for raw in body:
                processed = process_line(raw + "\n", lang, stats, module)
                out.append(processed.rstrip("\n"))
            stats.blocks += 1
            stats.bump(module, "blocks")
            if i < len(lines):
                out.append(lines[i])
                pos += len(lines[i]) + 1
                i += 1
            continue

        out.append(line)
        pos += len(line) + 1
        i += 1

    return "\n".join(out)


def process_course(text: str) -> tuple[str, Stats]:
    m3_start = text.index(M3)
    m6_start = text.index(M6)
    stats = Stats()
    prefix = text[:m3_start]
    middle = text[m3_start:m6_start]
    suffix = text[m6_start:]
    new_middle = process_section(middle, stats, text, m3_start)
    return prefix + new_middle + suffix, stats


def main() -> int:
    if not COURSE.is_file():
        print(f"ERROR: not found: {COURSE}", file=sys.stderr)
        return 1

    text = COURSE.read_text(encoding="utf-8")
    new_text, stats = process_course(text)

    changed = new_text != text
    if changed:
        COURSE.write_text(new_text, encoding="utf-8")

    print("upgrade_comments_m3_m5.py")
    print(f"  file: {COURSE}")
    print(f"  changed: {changed}")
    print(f"  blocks: {stats.blocks}")
    print(f"  comments removed: {stats.removed}")
    print(f"  comments added: {stats.added}")
    print(f"  comments kept: {stats.kept}")
    for mod in ("M3", "M4", "M5"):
        s = stats.by_module.get(mod, {})
        if s:
            print(
                f"  {mod}: blocks={s.get('blocks', 0)}, "
                f"removed={s.get('removed', 0)}, added={s.get('added', 0)}, kept={s.get('kept', 0)}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
