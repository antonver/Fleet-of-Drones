#!/usr/bin/env python3
"""Merge expanded modules 9–11 (+ Appendix G) into drone-delivery-course.md.

Replaces one module section at a time: from ``## Модуль N.`` through the line
before ``## Модуль N+1.``. Verifies UTF-8 after each module replacement.
Appendix G is patched once after all modules are merged.

Does NOT touch modules 0–8 or 12+.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"
FRAGMENTS = Path(__file__).resolve().parent / "module_fragments"

MARKERS = {
    9: "## Модуль 9. ClickHouse: аналитическое хранилище событий",
    10: "## Модуль 10. Airflow + PySpark: ночной ETL",
    11: "## Модуль 11. ML: прогноз спроса на основе погоды и истории заказов",
    12: "## Модуль 12. Frontend (React): личный кабинет клиента и дашборд диспетчера",
}

APPENDIX_G = "## Приложение G. ClickHouse: итоговая схема"
APPENDIX_I = "## Приложение I. Seed-данные и сиды"


def find_bounds(text: str, module_num: int) -> tuple[int, int]:
    start = text.index(MARKERS[module_num])
    end = text.index(MARKERS[module_num + 1])
    return start, end


def find_appendix_g_bounds(text: str) -> tuple[int, int]:
    start = text.index(APPENDIX_G)
    end = text.index(APPENDIX_I)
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
        9: [
            "Дерево решений: Postgres или ClickHouse",
            "index_granularity",
            "8192",
            "ReplacingMergeTree",
            "event_id",
            "PREWHERE",
            "EXPLAIN indexes = 1",
            "weather_events",
            "system.kafka_consumers",
            "system.parts",
            "Подсказки к запросам",
            "Запрос «висит», читает весь месяц",
        ],
        10: [
            "logical_date",
            "{{ ds }}",
            "ingest_weather",
            "validate_sources",
            "validate_agg",
            "PythonOperator",
            "KubernetesPodOperator",
            "DELETE WHERE toDate(hour)",
            "extract_raw_from_kafka",
            "broadcast",
            "Window.partitionBy",
            "8.",
            "дважды",
        ],
        11: [
            "часа H",
            "naive-1h",
            "naive-24h",
            "bias",
            "Чеклист утечек",
            "encode_parking_codes",
            "naive_mae",
            "ridge_mae",
            "train_mae",
            "test_mae",
            "max(0",
            "model_comparison.md",
            "pre-publish",
        ],
    }
    return [(label, label in chunk) for label in checks.get(module_num, [])]


def appendix_g_checks(chunk: str) -> list[tuple[str, bool]]:
    labels = [
        "Карта таблиц",
        "Consumer groups",
        "clickhouse-telemetry-v1",
        "clickhouse-orders-v1",
        "clickhouse-order-status-v1",
        "clickhouse-drone-events-v1",
        "ORDER BY",
        "Health SQL",
        "Ожидание",
        "TTL",
    ]
    return [(label, label in chunk) for label in labels]


def main() -> int:
    if not COURSE.exists():
        print(f"ERROR: course file not found: {COURSE}", file=sys.stderr)
        return 1

    text = COURSE.read_text(encoding="utf-8")
    report: list[str] = []

    for n in range(9, 12):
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

    appg_frag = FRAGMENTS / "appendix_g.md"
    if not appg_frag.exists():
        print(f"ERROR: missing fragment {appg_frag}", file=sys.stderr)
        return 1

    appg_new = appg_frag.read_text(encoding="utf-8")
    if not appg_new.endswith("\n"):
        appg_new += "\n"

    g_start, g_end = find_appendix_g_bounds(text)
    old_g_lines = line_count(text[g_start:g_end])
    text = text[:g_start] + appg_new + text[g_end:]
    g_start, g_end = find_appendix_g_bounds(text)
    new_g_lines = line_count(text[g_start:g_end])

    COURSE.write_text(text, encoding="utf-8")
    verify_utf8(COURSE)
    file_info = verify_file(COURSE)

    report.append("")
    report.append(
        f"Appendix G: {old_g_lines} -> {new_g_lines} lines "
        f"(lines {char_to_line(text, g_start)}-{char_to_line(text, g_end)} in file)"
    )
    report.append(f"  file -I: {file_info}")

    g_chunk = text[g_start:g_end]
    missing_g = [label for label, ok in appendix_g_checks(g_chunk) if not ok]
    if missing_g:
        report.append(f"  MISSING Appendix G markers: {', '.join(missing_g)}")
    else:
        report.append("  Appendix G markers: OK")

    total_lines = COURSE.read_text(encoding="utf-8").count("\n") + 1
    report.append("")
    report.append(f"Final file: {total_lines} lines")
    report.append(f"Final charset: {file_info}")

    final = COURSE.read_text(encoding="utf-8")
    report.append("Module line ranges:")
    for n in range(9, 12):
        s, e = find_bounds(final, n)
        report.append(
            f"  M{n}: {char_to_line(final, s)}-{char_to_line(final, e)} "
            f"({line_count(final[s:e])} lines)"
        )
    gs, ge = find_appendix_g_bounds(final)
    report.append(
        f"  Appendix G: {char_to_line(final, gs)}-{char_to_line(final, ge)} "
        f"({line_count(final[gs:ge])} lines)"
    )

    print("\n".join(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
