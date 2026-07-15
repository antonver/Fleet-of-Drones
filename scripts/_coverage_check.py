#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import re
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent / "drone-delivery-course.md"
text = COURSE.read_text(encoding="utf-8")
M0 = text.index("## Модуль 0.")

FENCE_RE = re.compile(r"^```(\w+)?\n(.*?)^```", re.MULTILINE | re.DOTALL)


def line_has_comment(line: str, lang: str | None) -> bool:
    lang = (lang or "").lower()
    if lang == "go":
        return "//" in line
    if lang == "sql":
        return "--" in line
    if lang == "mermaid":
        return "%%" in line
    if lang in ("json", "typescript", "ts", "tsx", "proto"):
        return "//" in line
    return "#" in line


def count_section(start: int, end: int, label: str) -> tuple[int, int]:
    chunk = text[start:end]
    total = uncommented = 0
    gaps: list[str] = []
    for m in FENCE_RE.finditer(chunk):
        lang = m.group(1)
        if lang and lang.lower() in ("text", "mermaid"):
            continue
        body = m.group(2)
        for i, line in enumerate(body.splitlines(), 1):
            if not line.strip():
                continue
            total += 1
            if not line_has_comment(line, lang):
                uncommented += 1
                if len(gaps) < 40:
                    abs_line = text[: start + m.start()].count("\n") + i + 1
                    gaps.append(f"  md:{abs_line} [{lang}] {line[:90]}")
    pct = 100 * (total - uncommented) / total if total else 100.0
    print(f"{label}: {total - uncommented}/{total} = {pct:.1f}%")
    for g in gaps:
        print(g)
    return total, uncommented


count_section(0, M0, "preamble")
markers: list[tuple[int, str]] = []
for m in re.finditer(r"^## (Модуль \d+\.|Приложение )", text, re.M):
    markers.append((m.start(), m.group(1)))
markers.append((len(text), "END"))
for i in range(len(markers) - 1):
    s, name = markers[i]
    e = markers[i + 1][0]
    if "Модуль" in name or "Приложение" in name:
        count_section(s, e, name.strip()[:24])
