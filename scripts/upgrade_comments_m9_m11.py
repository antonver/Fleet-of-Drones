#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Upgrade inline comments in modules 9–11 of drone-delivery-course.md.

1. Strips generic auto-comments (# строка примера, # строка кода, -- элемент списка, …).
2. Patches example code for DELETE+append, {{ ds }}, factorize-on-train (idempotent).
3. Adds focused pedagogical Russian comments on ENGINE/ORDER BY, Spark idempotency,
   Airflow {{ ds }}, and train-only factorize.

UTF-8 safe; safe to re-run.

Usage: python3 scripts/upgrade_comments_m9_m11.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "drone-delivery-course.md"

M9 = "## Модуль 9. ClickHouse: аналитическое хранилище событий"
M12 = "## Модуль 12. Frontend (React): личный кабинет клиента и дашборд диспетчера"

CODE_LANGS = frozenset({"python", "sql", "bash", "yaml", "go", "dockerfile"})
CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
FENCE_RE = re.compile(r"^```(\w+)?\n(.*?)^```", re.MULTILINE | re.DOTALL)

COMMENT_PREFIX = {
    "python": "#",
    "sql": "--",
    "bash": "#",
    "yaml": "#",
    "go": "//",
    "dockerfile": "#",
}

# Точные и шаблонные «шумовые» подписи от comment_m9_m11 / comment_m0_m2
NOISE_EXACT = frozenset(
    {
        "строка примера",
        "строка кода",
        "элемент списка",
        "фрагмент SQL",
        "пояснение секции",
        "конец client.insert / JDBC",
        "конец списка колонок",
        "конец списка",
        "список колонок",
        "таблица",
        "таблица Kafka Engine",
        "присваивание",
        "управляющая конструкция",
        "цепочка вызовов",
        "импорт из пакета",
        "импорт модуля",
        "декоратор",
        "возврат значения",
        "объявление функции",
        "объявление класса",
        "конец блока",
        "поле манифеста",
        "колонка в SELECT",
        "строка конфигурации",
        "короткое объявление",
        "обработчик HTTP",
        "запрос к ClickHouse",
        "команда shell",
        "продолжение команды на следующей строке",
        "пустая строка",
        "начало блока",
        "конец словаря default_args",
        "начало цепочки Spark/JDBC",
        "вложенная цепочка",
        "физический порядок / разреженный индекс",
        "колоночное хранилище MergeTree",
        "виртуальный consumer Kafka",
        "аргументы spark-submit",
        "дозапись после DELETE",
        "числовые коды паркингов",
        "имя таблицы / подзапрос",
        "чтение через JDBC",
        "URL JDBC-подключения",
        "JDBC-драйвер ClickHouse",
        "выполнить JDBC (action)",
        "записать результат (action)",
        "точка входа Spark-джобы",
        "CLI для Spark-джобы",
        "разбор аргументов",
        "создание SparkSession",
        "запуск из CLI",
        "готовый DataFrame",
        "DataFrame из SQL",
        "сортировка для лагов",
        "разбиение выборки",
        "разделение по времени",
        "предсказание XGBoost",
        "сохранение кандидата модели",
        "метрики для XCom / gate",
    }
)

NOISE_PREFIXES = (
    "конец ",
    "начало ",
    "импорт ",
    "элемент ",
    "фрагмент ",
)

# Педагогические подписи (порядок важен — более специфичные раньше)
PEDAGOGICAL: dict[str, list[tuple[str, str]]] = {
    "sql": [
        (r"^ENGINE = Kafka\b", "виртуальный consumer Kafka — CH читает топик без Go-кода"),
        (r"^ENGINE = MergeTree\b", "колоночное хранилище: INSERT → parts на диске, фоновый merge"),
        (
            r"^ORDER BY \(drone_id, ts\)",
            "ключ сортировки на диске → разреженный первичный индекс (≠ ORDER BY в SELECT)",
        ),
        (
            r"^ORDER BY \(order_id, ts\)",
            "ключ сортировки на диске → разреженный первичный индекс (≠ ORDER BY в SELECT)",
        ),
        (
            r"^ORDER BY \(pickup_parking_id, hour\)",
            "ключ сортировки на диске → быстрый фильтр по паркингу+часу (≠ ORDER BY в SELECT)",
        ),
        (r"^ORDER BY id\b", "ключ сортировки справочника на диске (≠ ORDER BY в SELECT)"),
        (r"^ORDER BY hour\b", "сортировка результата запроса (это уже SQL SELECT, не DDL MergeTree)"),
        (r"^PARTITION BY", "pruning: WHERE по дате читает только нужные партиции"),
        (r"^CREATE MATERIALIZED VIEW", "триггер на INSERT в Kafka Engine → перекладка в MergeTree"),
        (r"^TTL ", "автоудаление старых партиций по event_date"),
        (r"kafka_group_name", "уникальная consumer group на каждый Kafka Engine"),
        (r"kafka_skip_broken_messages", "не валить consumer на одном битом JSON"),
    ],
    "python": [
        (r'"\{\{ ds \}\}"', "{{ ds }} = YYYY-MM-DD data interval (не время клика Trigger в UI)"),
        (r'add_argument\("--run-date"', "дата инкремента из Airflow {{ ds }}"),
        (r'context\["ds"\]', "data interval DAG Run → run_date для фильтра и DELETE"),
        (r"^def delete_partition", "идемпотентность: ALTER DELETE партиции за run_date перед append"),
        (r"delete_partition\(", "убрать старые строки за run_date — повторный DAG run не удвоит count()"),
        (r'\.mode\("append"\)', "append после DELETE: одна версия агрегата на run_date"),
        (r"^def encode_parking_codes", "factorize только на train — иначе утечка категорий из test"),
        (r'pd\.factorize\(train\["pickup_parking_id"\]\)', "коды паркингов строим только по train"),
        (r'encode_parking_codes\(train, test\)', "после time-based split: train → map, test через parking_map"),
        (r'\.map\(parking_map\)', "test: те же коды, что на train; неизвестный паркинг → -1"),
        (r"joblib\.dump\(\{.*parking_map", "сохраняем parking_map рядом с моделью для inference"),
        (r"run_date = args\.run_date", "run_date из CLI = {{ ds }} из Airflow"),
        (r'f"\(SELECT \* FROM order_events WHERE event_date = ', "инкрементальный extract: только партиция за run_date"),
    ],
    "bash": [
        (r"clickhouse-client", "проверка данных в CH из CLI"),
    ],
    "yaml": [
        (r"ClickHouseInstallation", "CRD Altinity Operator для ClickHouse в k8s"),
    ],
    "go": [
        (r"DemandForecast", "прокси Backend → ML inference /predict/demand"),
    ],
}

def repair_dag_arguments(body: str) -> str:
    """Убрать дубликат arguments после частичного патча."""
    broken = re.compile(
        r"arguments=\[\s*"
        r'"/app/jobs/aggregate_demand\.py",\s*'
        r'"--clickhouse-host", "drone-ch",\s*'
        r'"--output-table", "demand_hourly_agg",\s*'
        r'"--run-date", "\{\{ ds \}\}",?\s*'
        r"\],?\s*"
        r'"--clickhouse-host", "drone-ch",\s*'
        r'"--output-table", "demand_hourly_agg"\],',
        re.MULTILINE,
    )
    fixed = """arguments=[
            "/app/jobs/aggregate_demand.py",
            "--clickhouse-host", "drone-ch",
            "--output-table", "demand_hourly_agg",
            "--run-date", "{{ ds }}",
        ],"""
    return broken.sub(fixed, body)


# Идемпотентные замены тела примеров (после strip, до annotate)
BLOCK_PATCHES: list[tuple[str, str, str]] = [
    (
        "python",
        'arguments=["/app/jobs/aggregate_demand.py",\n                    "--clickhouse-host", "drone-ch",\n                    "--output-table", "demand_hourly_agg"],',
        """arguments=[
            "/app/jobs/aggregate_demand.py",
            "--clickhouse-host", "drone-ch",
            "--output-table", "demand_hourly_agg",
            "--run-date", "{{ ds }}",
        ],""",
    ),
    (
        "python",
        "from pyspark.sql import functions as F\n\ndef main():",
        """from pyspark.sql import functions as F


def delete_partition(spark, host: str, table: str, run_date: str) -> None:
    (
        spark.read.format("jdbc")
        .option("url", f"jdbc:clickhouse://{host}:8123/default")
        .option("query", f"ALTER TABLE {table} DELETE WHERE toDate(hour) = '{run_date}'")
        .option("driver", "com.clickhouse.jdbc.ClickHouseDriver")
        .load()
    )


def main():""",
    ),
    (
        "python",
        'parser.add_argument("--output-table", required=True)\n    args = parser.parse_args()',
        'parser.add_argument("--output-table", required=True)\n    parser.add_argument("--run-date", required=True)\n    args = parser.parse_args()\n    run_date = args.run_date',
    ),
    (
        "python",
        'df["parking_code"], _ = pd.factorize(df["pickup_parking_id"])',
        "",
    ),
    (
        "python",
        """    parking_map = dict(zip(df["pickup_parking_id"], df["parking_code"]))
    joblib.dump({"model": model, "parking_map": parking_map}, "/tmp/model_candidate.pkl")""",
        '    joblib.dump({"model": model, "parking_map": parking_map}, "/tmp/model_candidate.pkl")',
    ),
]

TRAIN_PY_INSERT = '''def encode_parking_codes(train: pd.DataFrame, test: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    train = train.copy()
    test = test.copy()
    train["parking_code"], uniques = pd.factorize(train["pickup_parking_id"])
    parking_map = {pid: i for i, pid in enumerate(uniques)}
    test["parking_code"] = test["pickup_parking_id"].map(parking_map).fillna(-1).astype(int)
    return train, test, parking_map

'''


def verify_utf8(path: Path) -> None:
    path.read_text(encoding="utf-8")
    out = subprocess.run(
        ["file", "-I", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    if "charset=utf-8" not in out and "charset=us-ascii" not in out:
        raise SystemExit(f"UTF-8 check failed: {out.strip()}")


def is_noise_comment(text: str) -> bool:
    t = text.strip()
    if not t:
        return True
    if t in NOISE_EXACT:
        return True
    if t.startswith("— "):
        return True
    return any(t.startswith(p) for p in NOISE_PREFIXES)


def split_comment(code: str, lang: str) -> tuple[str, str | None]:
    if lang in ("python", "bash", "yaml", "dockerfile"):
        if "#" in code:
            idx = code.index("#")
            if code[:idx].count('"') % 2 == 0 and code[:idx].count("'") % 2 == 0:
                return code[:idx].rstrip(), code[idx:]
    if lang == "sql":
        if "--" in code:
            idx = code.index("--")
            return code[:idx].rstrip(), code[idx:]
    if lang == "go":
        if "//" in code:
            idx = code.index("//")
            return code[:idx].rstrip(), code[idx:]
    return code.rstrip(), None


def comment_text(comment_part: str, lang: str) -> str:
    prefix = COMMENT_PREFIX[lang]
    return comment_part.lstrip(prefix).strip()


def strip_line(line: str, lang: str) -> str:
    raw = line.rstrip("\n")
    if not raw.strip():
        return line

    stripped = raw.strip()
    prefix = COMMENT_PREFIX.get(lang, "#")

    # Полностью комментарий
    if stripped.startswith(prefix) and CYRILLIC_RE.search(stripped):
        body = comment_text(stripped, lang)
        if is_noise_comment(body) or body.startswith("—") or body.startswith("pd.factorize"):
            return "\n" if line.endswith("\n") else ""
        return line

    code_part, comment_part = split_comment(raw, lang)
    if not comment_part:
        return line

    body = comment_text(comment_part, lang)
    if CYRILLIC_RE.search(body):
        return code_part + ("\n" if line.endswith("\n") else "")
    return line


def strip_block(lang: str, body: str) -> str:
    if lang not in CODE_LANGS:
        return body
    lines = body.splitlines(keepends=True)
    out: list[str] = []
    for line in lines:
        cleaned = strip_line(line, lang)
        if cleaned or not line.strip():
            out.append(cleaned)
    # убрать лишние пустые строки подряд (макс 2)
    text = "".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def apply_block_patches(lang: str, body: str) -> str:
    if lang not in CODE_LANGS:
        return body
    result = repair_dag_arguments(body)
    for patch_lang, old, new in BLOCK_PATCHES:
        if patch_lang != lang:
            continue
        if old in result and (not new or new not in result):
            result = result.replace(old, new, 1)
    if lang == "python" and "def encode_parking_codes" not in result and "def time_based_split" in result:
        result = result.replace("def time_based_split", TRAIN_PY_INSERT + "def time_based_split", 1)
    if lang == "python" and "encode_parking_codes(train, test)" not in result and "train, test = time_based_split(df)" in result:
        result = result.replace(
            "train, test = time_based_split(df)",
            "train, test = time_based_split(df)\n    train, test, parking_map = encode_parking_codes(train, test)",
            1,
        )
    if lang == "python" and "delete_partition(spark, args" not in result and 'joined.write.format("jdbc")' in result:
        result = re.sub(
            r'\n    \(\n        joined\.write\.format\("jdbc"\)',
            '\n    delete_partition(spark, args.clickhouse_host, args.output_table, run_date)\n\n    (\n        joined.write.format("jdbc")',
            result,
            count=1,
        )
    if lang == "python":
        result = re.sub(
            r'\n\s+# простейшая категориальная кодировка.*?\n\s+# остаётся в df.*?\n\s*\n',
            "\n",
            result,
            flags=re.DOTALL,
        )
        result = re.sub(
            r'query_df\("""\s+# DataFrame из SQL',
            'query_df("""',
            result,
        )
        result = re.sub(
            r'"""\)\s+# строка кода',
            '""")',
            result,
        )
        result = re.sub(
            r'\n    parking_map = dict\(zip\(df\["pickup_parking_id"\], df\["parking_code"\]\)\)\n',
            "\n",
            result,
            count=1,
        )
    return result


def match_pedagogical(code: str, lang: str) -> str | None:
    for pattern, hint in PEDAGOGICAL.get(lang, []):
        if re.search(pattern, code):
            return hint
    return None


def annotate_line(line: str, lang: str) -> str:
    raw = line.rstrip("\n")
    if not raw.strip():
        return line

    prefix = COMMENT_PREFIX[lang]
    code_part, comment_part = split_comment(raw, lang)

    hint = match_pedagogical(code_part, lang)
    if not hint:
        return line

    if comment_part:
        body = comment_text(comment_part, lang)
        if body == hint:
            return line

    inline = f"{code_part}  {prefix} {hint}"
    return inline + ("\n" if line.endswith("\n") else "")


def annotate_block(lang: str, body: str) -> str:
    if lang not in CODE_LANGS:
        return body
    lines = body.splitlines(keepends=True)
    return "".join(annotate_line(line, lang) for line in lines)


def process_block(lang: str, body: str) -> tuple[str, bool]:
    if lang not in CODE_LANGS:
        return body, False
    original = body
    body = strip_block(lang, body)
    body = apply_block_patches(lang, body)
    body = annotate_block(lang, body)
    return body, body != original


def process_modules(text: str) -> tuple[str, int]:
    start = text.index(M9)
    end = text.index(M12)
    before = text[:start]
    chunk = text[start:end]
    after = text[end:]

    changed = 0

    def replacer(match: re.Match[str]) -> str:
        nonlocal changed
        lang = (match.group(1) or "").lower()
        body = match.group(2)
        new_body, did = process_block(lang, body)
        if did:
            changed += 1
        return f"```{match.group(1)}\n{new_body}```"

    new_chunk = FENCE_RE.sub(replacer, chunk)
    return before + new_chunk + after, changed


def main() -> int:
    if not COURSE.is_file():
        print(f"Файл не найден: {COURSE}", file=sys.stderr)
        return 1

    text = COURSE.read_text(encoding="utf-8")
    new_text, n = process_modules(text)
    if new_text == text:
        print("Изменений нет — комментарии уже обновлены.")
        verify_utf8(COURSE)
        return 0

    COURSE.write_text(new_text, encoding="utf-8")
    verify_utf8(COURSE)
    print(f"Обновлено блоков кода: {n}")
    print(f"UTF-8 OK: {COURSE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
