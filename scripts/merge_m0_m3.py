#!/usr/bin/env python3
"""Merge expanded modules 0–3 into drone-delivery-course.md (UTF-8 safe).

Replaces one module section at a time: from ``## Модуль N.`` through the line
before ``## Модуль N+1.``. Verifies charset after each replacement.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"
FRAGMENTS = Path(__file__).resolve().parent / "module_fragments"

MARKERS = {
    0: "## Модуль 0. Архитектура системы и roadmap",
    1: "## Модуль 1.",
    2: "## Модуль 2. Backend API (Go): аутентификация и пользователи",
    3: "## Модуль 3. Backend API (Go): паркинги, дроны, товары, заказы",
    4: "## Модуль 4. Kafka: событийная шина заказов",
}


def find_bounds(text: str, module_num: int) -> tuple[int, int]:
    start = text.index(MARKERS[module_num])
    end = text.index(MARKERS[module_num + 1])
    return start, end


def line_count(chunk: str) -> int:
    return chunk.count("\n") + (0 if chunk.endswith("\n") else 1)


def postprocess_m0(content: str) -> str:
    phase_old = "roadmap расширений (WebSocket, DLQ, Avro)."
    phase_new = (
        "roadmap расширений ([модуль 14](#модуль-14-roadmap-расширений): "
        "WebSocket — мини-задание D, DLQ — **C**, Avro/Schema Registry — **A**)."
    )
    if phase_old in content:
        content = content.replace(phase_old, phase_new)

    row_13 = "| 13 | Grafana: consumer lag, RPS, число дронов |"
    row_14 = (
        "| 14 | roadmap: минимум мини-задание **C** (DLQ) "
        "или другой трек A–H — checkpoint пройден |"
    )
    if row_14 not in content and row_13 in content:
        content = content.replace(row_13 + "\n", row_13 + "\n" + row_14 + "\n")
    return content


def char_to_line(text: str, pos: int) -> int:
    return text[:pos].count("\n") + 1


def postprocess_m2(content: str) -> str:
    stripped = content.rstrip()
    if not stripped.endswith("---"):
        content = stripped + "\n\n---\n"
    return content


def fix_toc(text: str) -> str:
    return text.replace(
        "#модуль-1-инфраструктура-kind-docker-структура-репозитория",
        "#модуль-1-инфраструктура-kind-docker-ci-скелет",
    )


def verify_file(path: Path) -> tuple[str, str]:
    file_info = subprocess.run(
        ["file", "-I", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    head_info = subprocess.run(
        ["head", "-3", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return file_info, head_info


def module_checks(module_num: int, chunk: str) -> list[tuple[str, bool]]:
    checks: dict[int, list[str]] = {
        0: [
            "Согласованность: что видит",
            "At-least-once и outbox",
            "Redis Streams",
            "gRPC bidi",
            "Failure modes",
            "Observability",
            "<details>",
            "sequenceDiagram",
            "| 14 |",
        ],
        1: [
            "CI-скелет",
            "Docker: слои",
            "compose-down-v",
            "infra-check",
            "Pod, Deployment, Service, Namespace",
            ".gitignore",
        ],
        2: [
            "RotateRefresh",
            "TestAuthMiddleware_ExpiredJWT",
            "idx_refresh_tokens_token_hash",
            "RequireRole",
            "23505",
            "Чеклист «понял теорию»",
        ],
        3: [
            "idempotency_keys",
            "SKIP LOCKED",
            "POST /orders/{id}/cancel",
            "GetOrderByIDForUser",
            "OrderService` — полный `CreateOrder`",
            "Чеклист «понял теорию»",
        ],
    }
    return [(label, label in chunk) for label in checks.get(module_num, [])]


def main() -> int:
    if not COURSE.exists():
        print(f"ERROR: course file not found: {COURSE}", file=sys.stderr)
        return 1

    text = COURSE.read_text(encoding="utf-8")
    report: list[str] = []

    for n in range(4):
        frag = FRAGMENTS / f"m{n}.md"
        if not frag.exists():
            print(f"ERROR: missing fragment {frag}", file=sys.stderr)
            return 1

        new_content = frag.read_text(encoding="utf-8")
        if n == 0:
            new_content = postprocess_m0(new_content)
        elif n == 2:
            new_content = postprocess_m2(new_content)
        if not new_content.endswith("\n"):
            new_content += "\n"

        start, end = find_bounds(text, n)
        old_lines = line_count(text[start:end])
        text = text[:start] + new_content + text[end:]
        start, end = find_bounds(text, n)
        new_lines = line_count(text[start:end])

        COURSE.write_text(text, encoding="utf-8")
        file_info, head_info = verify_file(COURSE)

        report.append(
            f"Module {n}: {old_lines} -> {new_lines} lines "
            f"(lines {char_to_line(text, start)}-{char_to_line(text, end)} in file)"
        )
        report.append(f"  file -I: {file_info}")
        report.append(f"  head -3: {head_info[:120].replace(chr(10), ' | ')!r}")

        missing = [label for label, ok in module_checks(n, new_content) if not ok]
        if missing:
            report.append(f"  MISSING markers: {', '.join(missing)}")
        else:
            report.append("  markers: OK")

    text = fix_toc(text)
    COURSE.write_text(text, encoding="utf-8")
    file_info, head_info = verify_file(COURSE)

    total_lines = COURSE.read_text(encoding="utf-8").count("\n") + 1
    report.append("")
    report.append(f"Final file: {total_lines} lines")
    report.append(f"Final charset: {file_info}")

    # Module line ranges after all merges
    final = COURSE.read_text(encoding="utf-8")
    report.append("Module line ranges:")
    for n in range(4):
        s, e = find_bounds(final, n)
        report.append(f"  M{n}: {char_to_line(final, s)}-{char_to_line(final, e)} ({line_count(final[s:e])} lines)")

    print("\n".join(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
