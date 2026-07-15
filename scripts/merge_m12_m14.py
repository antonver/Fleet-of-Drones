#!/usr/bin/env python3
"""Merge expanded modules 12–14 + cross-cutting sections into drone-delivery-course.md.

Replaces one section at a time using marker boundaries. Verifies UTF-8 after each
write. Does NOT touch modules 0–11 or appendices.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"
FRAGMENTS = Path(__file__).resolve().parent / "module_fragments"

MARKERS = {
    12: "## Модуль 12. Frontend (React): личный кабинет клиента и дашборд диспетчера",
    13: "## Модуль 13. Observability: Prometheus, Grafana, трейсинг",
    14: "## Модуль 14. Roadmap расширений",
    15: "## Сквозной сценарий: от клика до ML (когда всё собрано)",
    16: "## Как двигаться по курсу",
    17: "## Приложение A. Полный каталог REST API",
}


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
        12: [
            "Ментальная модель React",
            "parseApiError",
            "Error Boundary",
            "queryClient.clear()",
            "Поллинг vs WebSocket",
            "Чеклист «понял теорию»",
            "AuthProvider",
            "useMutation",
        ],
        13: [
            "error budget",
            "alert fatigue",
            "histogram_quantile",
            "traceparent",
            "OTel Collector",
            "DispatcherKafkaLagHigh",
            "RED",
            "Чеклист «понял теорию»",
        ],
        14: [
            "Ops / Scale / Product",
            "После курса",
            "#### C:",
            "Saga",
            "Schema Registry",
            "GitOps",
            "shadow deploy",
        ],
    }
    return [(label, label in chunk) for label in checks.get(module_num, [])]


def cross_checks(scenario: str, howto: str) -> list[tuple[str, bool]]:
    return [
        ("Stress path 13–15", "Stress path" in scenario or "шаги 13–15" in scenario),
        ("kill Dispatcher", "kill Dispatcher" in scenario),
        ("DLQ poison", "DLQ" in scenario and "poison" in scenario.lower()),
        ("Три фазы", "Три фазы" in howto or "три фазы" in howto),
        ("MVP (0–12)", "MVP (0–12)" in howto),
        ("Обвязка (13)", "Обвязка (13)" in howto),
        ("Расширения (14)", "Расширения (14)" in howto),
    ]


def merge_cross_sections(text: str) -> tuple[str, dict[str, int]]:
    scenario_path = FRAGMENTS / "_cross_scenario.txt"
    howto_path = FRAGMENTS / "_cross_howto.txt"
    if not scenario_path.exists() or not howto_path.exists():
        raise FileNotFoundError("missing _cross_scenario.txt or _cross_howto.txt")

    scenario = scenario_path.read_text(encoding="utf-8")
    howto = howto_path.read_text(encoding="utf-8")
    if not scenario.endswith("\n"):
        scenario += "\n"
    if not howto.endswith("\n"):
        howto += "\n"

    stats: dict[str, int] = {}
    for key, num in [("scenario", 15), ("howto", 16)]:
        start, end = find_bounds(text, num)
        old_lines = line_count(text[start:end])
        new_content = scenario if key == "scenario" else howto
        text = text[:start] + new_content + text[end:]
        start, end = find_bounds(text, num)
        stats[key] = line_count(text[start:end])
        stats[f"{key}_old"] = old_lines

    return text, stats


def main() -> int:
    if not COURSE.exists():
        print(f"ERROR: course file not found: {COURSE}", file=sys.stderr)
        return 1

    text = COURSE.read_text(encoding="utf-8")
    report: list[str] = []

    # M9–11 status (informational only — we do not modify them)
    m9_11_markers = {
        9: ("## Модуль 9.", "## Модуль 10."),
        10: ("## Модуль 10.", "## Модуль 11."),
        11: ("## Модуль 11.", "## Модуль 12."),
    }
    for n, (start_m, end_m) in m9_11_markers.items():
        s = text.index(start_m)
        e = text.index(end_m)
        report.append(
            f"M{n} (unchanged): {line_count(text[s:e])} lines "
            f"({char_to_line(text, s)}-{char_to_line(text, e)})"
        )
    report.append("")

    for n in range(12, 15):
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

    text, cross_stats = merge_cross_sections(text)
    COURSE.write_text(text, encoding="utf-8")
    verify_utf8(COURSE)
    file_info = verify_file(COURSE)

    scenario = FRAGMENTS / "_cross_scenario.txt"
    howto = FRAGMENTS / "_cross_howto.txt"
    scenario_text = scenario.read_text(encoding="utf-8")
    howto_text = howto.read_text(encoding="utf-8")

    report.append("")
    report.append(
        f"Cross scenario: {cross_stats['scenario_old']} -> {cross_stats['scenario']} lines"
    )
    report.append(f"Cross howto: {cross_stats['howto_old']} -> {cross_stats['howto']} lines")
    report.append(f"  file -I: {file_info}")

    missing_cross = [label for label, ok in cross_checks(scenario_text, howto_text) if not ok]
    if missing_cross:
        report.append(f"  MISSING cross markers: {', '.join(missing_cross)}")
    else:
        report.append("  cross markers: OK")

    total_lines = COURSE.read_text(encoding="utf-8").count("\n") + 1
    report.append("")
    report.append(f"Final file: {total_lines} lines")
    report.append(f"Final charset: {file_info}")

    final = COURSE.read_text(encoding="utf-8")
    report.append("Module line ranges:")
    for n in range(12, 15):
        s, e = find_bounds(final, n)
        report.append(
            f"  M{n}: {char_to_line(final, s)}-{char_to_line(final, e)} "
            f"({line_count(final[s:e])} lines)"
        )
    s15, e15 = find_bounds(final, 15)
    s16, e16 = find_bounds(final, 16)
    report.append(
        f"  Cross scenario: {char_to_line(final, s15)}-{char_to_line(final, e15)} "
        f"({line_count(final[s15:e15])} lines)"
    )
    report.append(
        f"  Cross howto: {char_to_line(final, s16)}-{char_to_line(final, e16)} "
        f"({line_count(final[s16:e16])} lines)"
    )

    print("\n".join(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
