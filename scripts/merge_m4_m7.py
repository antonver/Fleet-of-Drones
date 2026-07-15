#!/usr/bin/env python3
"""Merge expanded modules 4–7 (+ appendices B, C, F) into drone-delivery-course.md.

Replaces one module section at a time: from ``## Модуль N.`` through the line
before ``## Модуль N+1.``. Verifies UTF-8 after each module replacement.
Appendix patches run once after all modules are merged.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"
FRAGMENTS = Path(__file__).resolve().parent / "module_fragments"

MARKERS = {
    4: "## Модуль 4. Kafka: событийная шина заказов",
    5: "## Модуль 5. Dispatcher Service: назначение дронов заказам",
    6: "## Модуль 6. gRPC-протокол Dispatcher ↔ Drone",
    7: "## Модуль 7. Drone Simulator Service: физика, батарея, состояние",
    8: "## Модуль 8. Kubernetes: деплой всей системы в Kind",
}

APPENDIX_B = "## Приложение B. Kafka: топики, события, заголовки"
APPENDIX_C = "## Приложение C. gRPC: все сообщения и сценарии"
APPENDIX_F = "## Приложение F. Что именно слать в Kafka от дронов"


def find_bounds(text: str, module_num: int) -> tuple[int, int]:
    start = text.index(MARKERS[module_num])
    end = text.index(MARKERS[module_num + 1])
    return start, end


def line_count(chunk: str) -> int:
    return chunk.count("\n") + (0 if chunk.endswith("\n") else 1)


def char_to_line(text: str, pos: int) -> int:
    return text[:pos].count("\n") + 1


def verify_file(path: Path) -> str:
    return subprocess.run(
        ["file", "-I", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def verify_utf8(path: Path) -> None:
    path.read_text(encoding="utf-8")


def module_checks(module_num: int, chunk: str) -> list[tuple[str, bool]]:
    checks: dict[int, list[str]] = {
        4: [
            "Rebalance",
            "4A.6",
            "4A.7",
            "EnqueuePending",
            "event_id",
            "KRaft",
            "mermaid",
            "Чеклист «понял теорию»",
            "exactly-once",
        ],
        5: [
            "ReserveBestDrone",
            "assignedOrders",
            "handleOrderCreated",
            "dispatch-algo.md",
            "матрица сбоев",
            "pending_depth",
            "RetryAll",
            "Чеклист: понял теорию",
        ],
        6: [
            "protoc --decode",
            "deadlines на stream",
            "drone_id` в каждом",
            "MissionEvent",
            "Чеклист «понял теорию»",
        ],
        7: [
            "TestFSMTransitions",
            "warningThreshold",
            "emergencyThreshold",
            "checkBattery",
            "warned bool",
            "viewBox",
            "7d",
            "Чеклист «понял теорию»",
        ],
    }
    return [(label, label in chunk) for label in checks.get(module_num, [])]


def patch_appendix_b(text: str) -> str:
    intro_path = FRAGMENTS / "_appendix_b_intro.txt"
    if intro_path.exists():
        intro = intro_path.read_text(encoding="utf-8")
        pat = re.compile(
            r"## Приложение B\. Kafka: топики, события, заголовки\n\n"
            r"(?:.*?\n\n)?"
            r"### Топики \(итоговая таблица\)\n",
            re.DOTALL,
        )
        text2, n = pat.subn(intro + "\n", text, count=1)
        if n == 1:
            text = text2

    # Remove duplicate consumer-groups block if intro already includes it
    dup = (
        "\n### Consumer groups (итог)\n\n"
        "| Group | Топик | Сервис | Назначение |\n"
    )
    if "### Consumer groups (итоговая таблица)" in text and dup in text:
        text = text.replace(dup, "\n", 1)

    app_json_old = (
        "### Событие `OrderCreated` (`orders.v1`)\n\n"
        "```json\n"
        "{\n"
        '  "schema_version": 1,\n'
        '  "event_id": "uuid",\n'
        '  "event_type": "OrderCreated",\n'
    )
    app_json_new = (
        "### Событие `OrderCreated` (`orders.v1`)\n\n"
        "Поле **`event_id`** — UUID строки outbox (или отдельный UUID при публикации). "
        "Consumer при at-least-once использует его вместе с `order_id`, чтобы не обработать "
        "одно и то же событие дважды.\n\n"
        "```json\n"
        "{\n"
        '  "schema_version": 1,\n'
        '  "event_id": "uuid",\n'
        '  "event_type": "OrderCreated",\n'
    )
    if app_json_old in text and "Consumer при at-least-once" not in text:
        text = text.replace(app_json_old, app_json_new, 1)

    return text


def patch_appendix_c(text: str) -> str:
    m6_patch = Path(__file__).resolve().parent / "_extract_m6_patch.txt"
    if not m6_patch.exists():
        return text

    raw = m6_patch.read_text(encoding="utf-8")

    def pair(old_name: str, new_name: str) -> tuple[str, str] | None:
        om = re.search(rf'{old_name} = """(.*?)"""', raw, re.DOTALL)
        nm = re.search(rf'{new_name} = """(.*?)"""', raw, re.DOTALL)
        if om and nm:
            return om.group(1), nm.group(1)
        return None

    replacements = [
        ("old_app_c", "new_app_c"),
        ("old_lifecycle_tail", "new_lifecycle_tail"),
        ("old_codes", "new_codes"),
    ]
    for old_name, new_name in replacements:
        p = pair(old_name, new_name)
        if p and p[0] in text:
            text = text.replace(p[0], p[1], 1)
    return text


def patch_appendix_f(text: str) -> str:
    f_intro = f"{APPENDIX_F}\n\n"
    f_link = (
        f"{APPENDIX_F}\n\n"
        "**FSM, пороги 15%/10%, fixed timestep:** "
        "[Модуль 7](#модуль-7-drone-simulator-service-физика-батарея-состояние).\n\n"
    )
    if f_intro in text and f_link not in text:
        text = text.replace(f_intro, f_link, 1)
    return text


def main() -> int:
    if not COURSE.exists():
        print(f"ERROR: course file not found: {COURSE}", file=sys.stderr)
        return 1

    text = COURSE.read_text(encoding="utf-8")
    report: list[str] = []

    for n in range(4, 8):
        frag = FRAGMENTS / f"m{n}.md"
        if not frag.exists():
            print(f"ERROR: missing fragment {frag}", file=sys.stderr)
            return 1

        new_content = frag.read_text(encoding="utf-8")
        if not new_content.endswith("\n"):
            new_content += "\n"

        start, end = find_bounds(text, n)
        old_lines = line_count(text[start:end])
        text = text[:start] + new_content + text[end:]
        start, end = find_bounds(text, n)
        new_lines = line_count(text[start:end])

        COURSE.write_text(text, encoding="utf-8")
        verify_utf8(COURSE)
        file_info = verify_file(COURSE)

        report.append(
            f"Module {n}: {old_lines} -> {new_lines} lines "
            f"(lines {char_to_line(text, start)}-{char_to_line(text, end)} in file)"
        )
        report.append(f"  file -I: {file_info}")

        missing = [label for label, ok in module_checks(n, new_content) if not ok]
        if missing:
            report.append(f"  MISSING markers: {', '.join(missing)}")
        else:
            report.append("  markers: OK")

    text = patch_appendix_b(text)
    text = patch_appendix_c(text)
    text = patch_appendix_f(text)

    COURSE.write_text(text, encoding="utf-8")
    verify_utf8(COURSE)
    file_info = verify_file(COURSE)

    appendix_checks = [
        (
            "Appendix B: Приложение F link",
            "Приложении F" in text[text.index(APPENDIX_B):text.index(APPENDIX_C)],
        ),
        ("Appendix B: consumer groups", "clickhouse-telemetry" in text),
        ("Appendix B: event_id explanation", "Consumer при at-least-once" in text),
        ("Appendix C: gRPC codes Retry", "Retry?" in text[text.index(APPENDIX_C):text.index("## Приложение D")]),
        ("Appendix C: reconnect", "Сценарии reconnect" in text),
        ("Appendix F: M7 back-link", "модуль-7-drone-simulator" in text[text.index(APPENDIX_F):]),
    ]
    report.append("")
    report.append("Appendix patches:")
    for label, ok in appendix_checks:
        report.append(f"  {'OK' if ok else 'MISSING'}: {label}")

    total_lines = COURSE.read_text(encoding="utf-8").count("\n") + 1
    report.append("")
    report.append(f"Final file: {total_lines} lines")
    report.append(f"Final charset: {file_info}")

    final = COURSE.read_text(encoding="utf-8")
    report.append("Module line ranges:")
    for n in range(4, 8):
        s, e = find_bounds(final, n)
        report.append(
            f"  M{n}: {char_to_line(final, s)}-{char_to_line(final, e)} "
            f"({line_count(final[s:e])} lines)"
        )

    print("\n".join(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
