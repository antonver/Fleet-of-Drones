#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add stdlib-vs-Gin rationale (Module 2) and Gin mini-assignment (Module 14).

Edits drone-delivery-course.md via utf-8 ONLY (never str replace on the .md
directly from the agent — Cyrillic must not be corrupted).
"""
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MD = ROOT / "drone-delivery-course.md"
ANCHOR = "мини-задание-gin-перепиши-роутер-на-gin"

M2_HEADING = "#### Почему stdlib net/http, а не Gin/chi"
M14_HEADING = "### Мини-задание: Gin — перепиши роутер на Gin (2–3 часа)"

M2_BLOCK = (
    "#### Почему stdlib net/http, а не Gin/chi\n"
    "\n"
    "Курс намеренно использует **только стандартную библиотеку** `net/http` + `http.NewServeMux()` (Go 1.22+), без Gin/chi/Echo.\n"
    "\n"
    "- **Причина 1 — учим основы.** Фреймворк скрывает, как `http.Handler`, `http.ResponseWriter`, `*http.Request`, middleware-обёртки и контекст работают под капотом. Stdlib заставляет тебя это понять — а это переносится на ЛЮБОЙ фреймворк и на сам Go.\n"
    "- **Причина 2 — Go 1.22+ ServeMux уже достаточен.** Поддержка метод+путь (`\"POST /api/v1/auth/login\"`), path params (`/orders/{id}`), группировка через sub-mux. Для учебного проекта CRUD+auth этого хватает с запасом.\n"
    "- **Причина 3 — меньше зависимостей = меньше сюрпризов.** Gin добавляет `Context`, свой binding, свой error-handling. На курсе ты и так учишь pgx, Kafka, gRPC, K8s — ещё один слой абстракции тут только мешает.\n"
    "- **Когда ПЕРЕХОДИТЬ на Gin/chi:** (а) много boilerplate в middleware-цепочках; (б) нужен удобный binding/validation из коробки; (в) команда уже знает фреймворк и stdlib становится «тормозом». Для прод-проекта среднего размера chi (близок к stdlib) или Gin — нормальный выбор. Это не «правильно/неправильно», а trade-off.\n"
    "\n"
    "| | stdlib net/http | Gin | chi |\n"
    "|---|---|---|---|\n"
    "| Зависимости | 0 | 1 | 1 |\n"
    "| Middleware | ручные обёртки | встроенные | встроенные |\n"
    "| Binding/Validation | вручную | `ShouldBindJSON` | вручную + lib |\n"
    "| Path params | Go 1.22+ `/{id}` | `:id` | `{id}` |\n"
    "| Учит основам Go | да | частично | да |\n"
    "\n"
    "> Если хочешь попробовать Gin — мини-задание в [Модуле 14](#" + ANCHOR + ").\n"
    "\n"
)

M14_BLOCK = (
    "<a id=\"" + ANCHOR + "\"></a>\n"
    + M14_HEADING + "\n"
    + "\n"
    "1. Замени `http.NewServeMux()` в `internal/httpapi/router.go` на `gin.Engine()` (модуль 2).\n"
    "2. Перенеси middleware-цепочку (Logging → Recover → Auth) на gin middleware (`r.Use(...)`).\n"
    "3. Binding: `c.ShouldBindJSON(&req)` вместо ручного `json.NewDecoder`.\n"
    "4. Checkpoint: `POST /auth/login` и `GET /users/me` работают так же; `go test ./...` зелёный.\n"
    "5. Сравни в `docs/frameworks.md`: сколько строк сэкономил Gin, что стало менее явным (контекст, error flow).\n"
    "\n"
)

TOC_PARENT = "- [ ] [Модуль 14. Roadmap расширений](#модуль-14-roadmap-расширений)"
TOC_CHILD = (
    "  - [ ] [Мини-задание: Gin — перепиши роутер на Gin](#" + ANCHOR + ")"
)


def find_line(lines, needle, start=0):
    for i in range(start, len(lines)):
        if lines[i].rstrip("\n") == needle:
            return i
    raise RuntimeError(f"line not found: {needle!r}")


def find_match(lines, pred, start=0):
    for i in range(start, len(lines)):
        if pred(lines[i]):
            return i
    raise RuntimeError("match not found")


def main():
    text = MD.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)

    m14_toc_idx = find_line(lines, TOC_PARENT)
    m2_idx = find_match(
        lines,
        lambda l: l.startswith("## Модуль 2. Backend API (Go): аутентификация и пользователи"),
    )
    teoriya_idx = find_match(lines, lambda l: l.startswith("### Теория"), m2_idx)
    primer_idx = find_match(lines, lambda l: l.startswith("### Пример"), teoriya_idx)

    m14_idx = find_match(lines, lambda l: l.startswith("## Модуль 14. Roadmap расширений"))
    b_idx = find_match(lines, lambda l: l.startswith("### Мини-задание B: GitOps deploy"), m14_idx)
    after_b_idx = find_match(
        lines, lambda l: l.startswith("Когда базовая версия (модули 0–13)"), b_idx
    )

    # Idempotency checks
    has_m2 = any(l.startswith(M2_HEADING) for l in lines)
    has_m14 = any(l.startswith(M14_HEADING) for l in lines)
    has_toc_child = any(l.rstrip("\n") == TOC_CHILD for l in lines)

    inserted = []
    if not has_m2:
        block = M2_BLOCK if M2_BLOCK.endswith("\n") else M2_BLOCK + "\n"
        lines.insert(primer_idx, block)
        inserted.append(("Module 2 rationale", primer_idx + 1))
    else:
        sys.stderr.write("Module 2 rationale already present, skipping insert\n")

    # recompute m14 indices after possible M2 insert (M2 is before M14, so shift)
    after_b_idx = find_match(
        lines, lambda l: l.startswith("Когда базовая версия (модули 0–13)"), m14_idx
    )

    if not has_m14:
        block = M14_BLOCK if M14_BLOCK.endswith("\n") else M14_BLOCK + "\n"
        lines.insert(after_b_idx, block)
        inserted.append(("Module 14 mini-assignment", after_b_idx + 1))
    else:
        sys.stderr.write("Module 14 mini-assignment already present, skipping insert\n")

    if not has_toc_child:
        m14_toc_idx = find_line(lines, TOC_PARENT)
        lines.insert(m14_toc_idx + 1, TOC_CHILD + "\n")
        inserted.append(("TOC sub-bullet", m14_toc_idx + 2))
    else:
        sys.stderr.write("TOC sub-bullet already present, skipping insert\n")

    out = "".join(lines)
    MD.write_text(out, encoding="utf-8")

    # Verify utf-8 round-trip
    _ = MD.read_bytes().decode("utf-8")
    print("utf-8 OK")
    print(f"inserted: {inserted}")


if __name__ == "__main__":
    main()
