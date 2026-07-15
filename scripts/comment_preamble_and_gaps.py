#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Комментирует преамбулу курса и закрывает оставшиеся пробелы в модулях 5–11 и приложениях.

Запуск: python3 scripts/comment_preamble_and_gaps.py
Идемпотентен: повторный прогон не дублирует комментарии.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "drone-delivery-course.md"

M0_MARKER = "## Модуль 0."
FENCE_RE = re.compile(r"^(```)(\w*)\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)
CYRILLIC = re.compile(r"[а-яА-ЯёЁ]")

SKIP_LANGS = frozenset({"text", "mermaid"})

TS_STUB_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("// src/api/orders.ts", "// REST-клиент: создание заказа (POST /api/v1/orders)"),
    ("// src/api/auth.ts", "// продление сессии: refresh access-токена"),
)

PROTO_FIELD_HINTS: tuple[tuple[str, str], ...] = (
    (r"string drone_id = 1;", "идентификатор дрона в потоке"),
    (r"string serial = 1;", "серийный номер при Hello"),
    (r"int32 max_payload_g = 2;", "максимальная грузоподъёмность"),
    (r"string current_parking_id = 3;", "текущий паркинг дрона"),
    (r"double pos_x = 1;", "координата X, метры"),
    (r"double pos_y = 2;", "координата Y, метры"),
    (r"int32 battery_pct = 3;", "заряд батареи, %"),
    (r"string status = 4;", "статус FSM дрона"),
    (r"int64 ts_unix_ms = 5;", "метка времени, мс"),
    (r"string order_id = 1;", "идентификатор заказа"),
    (r"string event_type = 2;", "тип события миссии"),
    (r"string detail = 3;", "детали события"),
    (r"double pickup_x = 2;", "X точки забора"),
    (r"double pickup_y = 3;", "Y точки забора"),
    (r"double dropoff_x = 4;", "X точки доставки"),
    (r"double dropoff_y = 5;", "Y точки доставки"),
    (r"int32 weight_g = 6;", "вес груза, г"),
    (r"string parking_id = 1;", "паркинг для возврата"),
    (r"string message = 1;", "текст подтверждения Ack"),
    (r"int32 battery_pct = 1;", "порог батареи для алерта"),
    (r"string order_id = 2;", "заказ в контексте алерта"),
    (r"string reason = 1;", "причина аварийного возврата"),
)

GENERIC_BASH_DESC = frozenset({"команда shell", "продолжение команды на следующей строке"})

BASH_LINE_OVERRIDES: tuple[tuple[str, str], ...] = (
    (r"^--go-grpc_out=", "флаги генерации gRPC-stub"),
    (r"proto/drone/v1/drone\.proto", "исходный файл контракта"),
    (r'SELECT count\(\*\) FROM parkings', "проверка: паркинги засеяны"),
    (r"SELECT id, battery_pct, status FROM drones", "проверка: дроны в seed"),
    (r"kubectl logs deploy/dispatcher.*telemetry", "логи телеметрии dispatcher"),
    (r'SELECT status FROM orders ORDER BY updated_at DESC', "последний статус заказа"),
    (r"kubectl get pods -n drone-delivery", "все поды в namespace"),
    (r'curl -s -H "Host: drone.local"', "проверка Ingress с Host-заголовком"),
    (r'^-H "Authorization', "заголовок Authorization с JWT"),
    (r"^-H 'Content-Type", "заголовок Content-Type JSON"),
    (r'^-d "\{', "тело JSON заказа"),
    (r"^kcat -b", "чтение сообщений из топика Kafka"),
    (r"^clickhouse-client", "запрос к ClickHouse из CLI"),
    (r"published_at IS NOT NULL FROM outbox", "outbox опубликован в Kafka"),
    (r"SELECT status FROM orders ORDER BY created_at DESC LIMIT 5", "статусы последних заказов"),
)

HEREDOC_START = re.compile(r"<<-?\s*['\"]?EOF")
GENERIC_SHELL_SUFFIX = re.compile(r"\s+# команда shell\s*$")


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


m0 = _load_module("comment_m0_m2", ROOT / "scripts" / "comment_m0_m2.py")
m68 = _load_module("comment_m6_m8", ROOT / "scripts" / "comment_m6_m8.py")


def line_has_comment(line: str, lang: str | None) -> bool:
    return m0.line_has_comment(line, lang)


def coverage_stats(text: str, start: int, end: int) -> tuple[int, int]:
    chunk = text[start:end]
    commented = total = 0
    for m in FENCE_RE.finditer(chunk):
        lang = m.group(2) or None
        if lang and lang.lower() in SKIP_LANGS:
            continue
        for line in m.group(3).splitlines():
            if not line.strip():
                continue
            total += 1
            if line_has_comment(line, lang):
                commented += 1
    return commented, total


def pct(commented: int, total: int) -> float:
    return 100.0 * commented / total if total else 100.0


def _bash_desc(stripped: str) -> str:
    for pattern, override in BASH_LINE_OVERRIDES:
        if re.search(pattern, stripped):
            return override
    return m68.describe_bash(stripped)


def _apply_bash_comment(raw: str, desc: str) -> str:
    base = GENERIC_SHELL_SUFFIX.sub("", raw.rstrip())
    if base.rstrip().endswith("\\"):
        base = base.rstrip()[:-1].rstrip()
        return f"{base} \\  # {desc}\n"
    return f"{base}  # {desc}\n"


def annotate_bash_line(line: str, *, in_heredoc: bool = False) -> tuple[str, bool]:
    raw = line.rstrip("\n")
    if not raw.strip():
        return line, False
    stripped = raw.strip()

    if in_heredoc:
        if stripped in ("EOF",) or (stripped.startswith("EOF") and not stripped.endswith("\\")):
            if "#" in raw:
                return line, False
            return _apply_bash_comment(raw, "конец heredoc"), True
        if GENERIC_SHELL_SUFFIX.search(raw):
            code = GENERIC_SHELL_SUFFIX.sub("", raw.rstrip())
            if "#" in code:
                new_line = code + "\n"
            else:
                ydesc = m68.describe_yaml(stripped)
                new_line = f"{code}  # {ydesc}\n"
            return new_line, True
        if "#" in raw:
            return line, False
        ydesc = m68.describe_yaml(stripped)
        return f"{raw}  # {ydesc}\n", True

    if stripped.startswith("#"):
        return line, False
    if "#" in raw:
        if GENERIC_SHELL_SUFFIX.search(raw):
            return _apply_bash_comment(raw, _bash_desc(stripped)), True
        return line, False

    return _apply_bash_comment(raw, _bash_desc(stripped)), True


def fix_bash_block(body: str) -> tuple[str, int]:
    lines = body.splitlines(keepends=True)
    out: list[str] = []
    changed = 0
    in_heredoc = False
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if HEREDOC_START.search(line):
            in_heredoc = True

        if (
            not in_heredoc
            and stripped.startswith("#")
            and CYRILLIC.search(stripped)
            and stripped.lstrip("#").strip() in GENERIC_BASH_DESC
            and i + 1 < len(lines)
            and lines[i + 1].strip()
            and not lines[i + 1].strip().startswith("#")
        ):
            i += 1
            continue

        new_line, did = annotate_bash_line(line, in_heredoc=in_heredoc)
        if did:
            changed += 1
        out.append(new_line)

        if in_heredoc and (
            stripped == "EOF"
            or (stripped.startswith("EOF") and not stripped.endswith("\\"))
        ):
            in_heredoc = False
        i += 1
    return "".join(out), changed


def repair_corrupted_bash(text: str) -> tuple[str, int]:
    """Чинит bash-блоки с ошибочными «# команда shell» (в т.ч. внутри heredoc)."""
    total = 0

    def replacer(match: re.Match[str]) -> str:
        nonlocal total
        lang = (match.group(2) or "").lower()
        if lang not in ("bash", "sh"):
            return match.group(0)
        body = match.group(3)
        if "команда shell" not in body:
            return match.group(0)
        new_body, n = fix_bash_block(body)
        total += n
        return f"```{match.group(2)}\n{new_body}```"

    return FENCE_RE.sub(replacer, text), total


def fix_typescript_stubs(body: str) -> tuple[str, int]:
    text = body
    changed = 0
    for old, new in TS_STUB_REPLACEMENTS:
        if old in text:
            text = text.replace(old, new)
            changed += 1
    return text, changed


def fix_proto_fields(body: str) -> tuple[str, int]:
    lines = body.splitlines(keepends=True)
    out: list[str] = []
    changed = 0
    for line in lines:
        new_line = line
        if "поле сообщения" in line:
            code_part = line.split("//")[0]
            for pattern, hint in PROTO_FIELD_HINTS:
                if re.search(pattern, code_part):
                    new_line = f"{code_part.rstrip()}  // {hint}\n"
                    changed += 1
                    break
        out.append(new_line)
    return "".join(out), changed


def process_preamble_block(body: str, lang: str | None) -> tuple[str, int]:
    stats = {"lines": 0}
    new_body = m0.process_block(body, lang, stats)
    return new_body, stats["lines"]


def process_gap_block(body: str, lang: str | None) -> tuple[str, int]:
    """Только точечные правки: bash без #, заглушки TS, proto в приложении C."""
    lang_l = (lang or "").lower()
    if lang_l in ("bash", "sh"):
        return fix_bash_block(body)
    if lang_l in ("typescript", "ts", "tsx"):
        return fix_typescript_stubs(body)
    if lang_l == "proto":
        return fix_proto_fields(body)
    return body, 0


def module_bounds(text: str) -> dict[str, tuple[int, int]]:
    markers: list[tuple[str, int]] = []
    for m in re.finditer(r"^## (Модуль \d+\.|Приложение [A-Z]\.)", text, re.M):
        markers.append((m.group(1), m.start()))
    markers.append(("END", len(text)))
    bounds: dict[str, tuple[int, int]] = {}
    for i in range(len(markers) - 1):
        name, start = markers[i]
        end = markers[i + 1][1]
        if name.startswith("Модуль"):
            num = re.search(r"\d+", name)
            if num:
                bounds[f"m{num.group()}"] = (start, end)
        elif name.startswith("Приложение"):
            letter = name.split()[1].rstrip(".")
            bounds[f"app_{letter}"] = (start, end)
    return bounds


def process_region(
    text: str,
    start: int,
    end: int,
    handler,
) -> tuple[str, int]:
    chunk = text[start:end]
    total_changed = 0

    def replacer(match: re.Match[str]) -> str:
        nonlocal total_changed
        lang = match.group(2) or None
        if lang and lang.lower() in SKIP_LANGS:
            return match.group(0)
        body = match.group(3)
        new_body, n = handler(body, lang)
        if new_body != body:
            total_changed += n
        return f"```{lang or ''}\n{new_body}```"

    new_chunk = FENCE_RE.sub(replacer, chunk)
    return text[:start] + new_chunk + text[end:], total_changed


def verify_utf8(path: Path) -> None:
    try:
        path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise SystemExit(f"UTF-8 verify failed: {exc}") from exc


def main() -> int:
    text = COURSE.read_text(encoding="utf-8")
    m0_start = text.index(M0_MARKER)
    bounds = module_bounds(text)

    mod_keys = [f"m{i}" for i in range(5, 12)]
    gap_keys = [f"m{i}" for i in range(5, 13)] + ["app_C", "app_I"]

    print("=== До ===")
    pre_c, pre_t = coverage_stats(text, 0, m0_start)
    print(f"preamble: {pre_c}/{pre_t} = {pct(pre_c, pre_t):.1f}%")
    mod_before: dict[str, float] = {}
    for key in mod_keys:
        if key not in bounds:
            continue
        c, t = coverage_stats(text, bounds[key][0], bounds[key][1])
        mod_before[key] = pct(c, t)
        print(f"{key}: {c}/{t} = {mod_before[key]:.1f}%")

    text, n_pre = process_region(text, 0, m0_start, process_preamble_block)

    text, n_repair = repair_corrupted_bash(text)

    gap_changed = 0
    for key in gap_keys:
        if key not in bounds:
            continue
        s, e = bounds[key]
        text, n = process_region(text, s, e, process_gap_block)
        gap_changed += n

    if text != COURSE.read_text(encoding="utf-8"):
        COURSE.write_text(text, encoding="utf-8")

    verify_utf8(COURSE)
    text = COURSE.read_text(encoding="utf-8")

    print("\n=== После ===")
    pre_c, pre_t = coverage_stats(text, 0, m0_start)
    print(f"preamble: {pre_c}/{pre_t} = {pct(pre_c, pre_t):.1f}%")
    for key in mod_keys:
        if key not in bounds:
            continue
        c, t = coverage_stats(text, bounds[key][0], bounds[key][1])
        print(f"{key}: {c}/{t} = {pct(c, t):.1f}%")

    print(f"\nИзменено: preamble ~{n_pre} строк, repair ~{n_repair} строк, gaps ~{gap_changed} строк")
    return 0


if __name__ == "__main__":
    sys.exit(main())
