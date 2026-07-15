#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Добавляет простые русские построчные комментарии в код/конфиг модулей 9–11.

Обрабатывает только drone-delivery-course.md, секции между
«## Модуль 9.» и «## Модуль 12.». Языки: python, sql, bash, yaml, go.
Диаграммы ```text``` и без языка не трогаем.

Запуск: python3 scripts/comment_m9_m11.py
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

COMMENT_PREFIX = {
    "python": "#",
    "sql": "--",
    "bash": "#",
    "yaml": "#",
    "go": "//",
    "dockerfile": "#",
}

FENCE_RE = re.compile(r"^```(\w+)?\n(.*?)^```", re.MULTILINE | re.DOTALL)
CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")

# (regex на строку без комментария, текст комментария) — порядок важен
RULES: dict[str, list[tuple[str, str]]] = {
    "sql": [
        (r"^CREATE TABLE IF NOT EXISTS (\w+)", "таблица"),
        (r"^CREATE TABLE (\w+)", "создание таблицы"),
        (r"^CREATE TABLE order_events_dedup", "таблица дедупликации заказов"),
        (r"^CREATE MATERIALIZED VIEW IF NOT EXISTS \w+_mv", "материализованное представление → MergeTree"),
        (r"^CREATE MATERIALIZED VIEW", "материализованное представление (триггер на INSERT)"),
        (r"parseDateTime64BestEffortOrNull", "безопасный парсинг ts из JSON"),
        (r"now64\(3\)", "текущее время если ts пуст"),
        (r"^ENGINE = Kafka", "виртуальный consumer Kafka"),
        (r"^ENGINE = MergeTree", "колоночное хранилище MergeTree"),
        (r"^ENGINE = ReplacingMergeTree", "дедупликация при merge"),
        (r"^SETTINGS$", "настройки Kafka Engine"),
        (r"kafka_broker_list", "адрес брокера Kafka в k8s"),
        (r"kafka_topic_list", "топик Kafka"),
        (r"kafka_group_name", "уникальная consumer group"),
        (r"kafka_format", "формат сообщений"),
        (r"kafka_num_consumers", "число параллельных consumer'ов"),
        (r"kafka_skip_broken_messages", "пропуск битых JSON"),
        (r"^PARTITION BY", "партиционирование по дате"),
        (r"^ORDER BY", "физический порядок / разреженный индекс"),
        (r"^TTL ", "автоудаление старых данных"),
        (r"^SELECT$", "выборка данных"),
        (r"^FROM ", "источник данных"),
        (r"^WHERE ", "фильтр строк"),
        (r"^PREWHERE ", "ранний фильтр (читает меньше столбцов)"),
        (r"^GROUP BY", "группировка для агрегатов"),
        (r"^ORDER BY hour", "сортировка по часу"),
        (r"^LIMIT ", "ограничение числа строк"),
        (r"^EXPLAIN indexes", "план чтения гранул"),
        (r"^FORMAT Vertical", "вертикальный вывод для отладки"),
        (r"JSONExtractString", "извлечь строку из JSON"),
        (r"JSONExtractInt", "извлечь число из JSON"),
        (r"toDateTime64", "конвертация unix ms → DateTime64"),
        (r"parseDateTime64BestEffort", "парсинг ISO-даты из JSON"),
        (r"LowCardinality\(String\)", "сжатие строкового enum-поля"),
        (r"Nullable\(", "поле может быть NULL"),
        (r"count\(\)", "подсчёт строк"),
        (r"countIf\(", "условный подсчёт"),
        (r"avg\(", "среднее значение"),
        (r"toStartOfHour", "округление до начала часа"),
        (r"toHour\(", "час суток (0–23)"),
        (r"today\(\)", "сегодняшняя дата"),
        (r"event_date = today\(\)", "отсечение партиций за сегодня"),
        (r"event_type = 'delivered'", "только доставленные миссии"),
        (r"event_type = 'OrderCreated'", "только созданные заказы"),
        (r"event_type = 'mission_failed'", "только проваленные миссии"),
        (r"system\.kafka_consumers", "системная таблица lag consumer'ов"),
        (r"system\.parts", "системная таблица parts на диске"),
        (r"currentDatabase\(\)", "текущая БД"),
        (r"^INSERT INTO", "вставка строк"),
        (r"^ALTER TABLE", "изменение таблицы (DELETE партиции)"),
        (r" TO (\w+) AS", "целевая таблица MV"),
        (r"\) ENGINE = Kafka", "таблица Kafka Engine"),
        (r"^-- ===", "секция схемы"),
        (r"num_messages_read", "сколько сообщений прочитано"),
        (r"formatReadableSize", "размер parts в человекочитаемом виде"),
        (r"consumer_id", "идентификатор consumer"),
        (r"assignments\.topic", "топик назначения"),
        (r"assignments\.partition_id", "номер партиции"),
        (r"assignments\.current_offset", "текущий offset"),
        (r"last_exception", "последняя ошибка consumer"),
        (r"parts_count", "число parts на диске"),
        (r"total_rows", "суммарное число строк"),
        (r"bytes_on_disk", "байты на диске"),
        (r"database,", "имя БД consumer"),
        (r"table,", "имя таблицы Kafka Engine"),
        (r"partition,", "партиция MergeTree"),
        (r"coalesce\(", "значение по умолчанию если NULL"),
        (r"nullIf\(", "NULL для пустой строки"),
        (r"CAST\(NULL", "явный NULL нужного типа"),
        (r"raw AS payload", "сырой JSON как payload"),
        (r"WHERE JSONExtractString", "фильтр по полю JSON"),
        (r"event_date \+ INTERVAL", "TTL: удалить через N дней"),
        (r"^AS$", "алиас подзапроса"),
        (r"failed / finished", "доля провалов"),
        (r"pickup_parking_id", "идентификатор паркинга"),
        (r"orders_count", "число заказов за час"),
        (r"orders_lag_1h", "лаг спроса на 1 час"),
        (r"city_zone", "зона города для join с погодой"),
        (r"temp_c", "температура, °C"),
        (r"wind_ms", "скорость ветра, м/с"),
        (r"precipitation_mm", "осадки, мм"),
        (r"avg_weight_g", "средний вес заказа, г"),
        (r"battery_pct", "заряд батареи, %"),
        (r"drone_id", "идентификатор дрона"),
        (r"event_id", "UUID события для дедупа"),
        (r"^\($", "список колонок"),
        (r"^\)$", "конец списка колонок"),
        (r"^\);$", "конец DDL"),
    ],
    "python": [
        (r"^from airflow import DAG", "импорт Airflow DAG"),
        (r"^from airflow\.operators\.python", "PythonOperator для лёгких задач"),
        (r"^from airflow\.providers\.cncf\.kubernetes", "запуск Spark в отдельном Pod"),
        (r"^from datetime import", "даты и интервалы для расписания"),
        (r"^from pyspark\.sql import SparkSession", "сессия Spark"),
        (r"^from pyspark\.sql import functions as F", "SQL-подобные функции Spark"),
        (r"^from pyspark\.sql\.window import Window", "оконные функции (лаги)"),
        (r"^from pyspark\.sql\.functions import broadcast", "broadcast join для маленькой таблицы"),
        (r"^import argparse$", "парсинг аргументов CLI"),
        (r"^import numpy as np$", "численные операции"),
        (r"^import pandas as pd$", "табличные данные"),
        (r"^import requests$", "HTTP к Open-Meteo"),
        (r"^import clickhouse_connect$", "клиент ClickHouse"),
        (r"^import shutil$", "копирование файла модели"),
        (r"^import time$", "timestamp версии модели"),
        (r"^import joblib$", "сериализация модели"),
        (r"^import xgboost as xgb$", "градиентный бустинг"),
        (r"^from clickhouse_connect import get_client", "чтение из ClickHouse"),
        (r"^from sklearn\.linear_model import Ridge", "линейный baseline"),
        (r"^from sklearn\.metrics import mean_absolute_error", "метрика MAE"),
        (r"^from fastapi import FastAPI", "HTTP inference-сервис"),
        (r"^CH_HOST =", "хост ClickHouse в k8s"),
        (r"^MIN_ORDERS =", "минимум заказов для DQ"),
        (r"^MIN_PARKINGS =", "минимум паркингов в справочнике"),
        (r"^default_args = \{", "ретраи и владелец DAG"),
        (r'^    "owner":', "владелец DAG в UI"),
        (r'^    "retries":', "число повторов при сбое"),
        (r'^    "retry_delay":', "пауза между ретраями"),
        (r"^def _ch_query", "вспомогательный SQL-запрос к CH"),
        (r"^def ingest_weather", "загрузка погоды из Open-Meteo"),
        (r"^def validate_sources", "DQ до Spark: данные не пусты"),
        (r"^def validate_agg", "DQ после load: витрина валидна"),
        (r"^def _train_stub", "заглушка обучения (модуль 11)"),
        (r"^def _publish_stub", "заглушка публикации модели"),
        (r"^def delete_partition", "DELETE партиции перед append"),
        (r"^def main\(\):", "точка входа Spark-джобы"),
        (r"^def load_dataset", "чтение demand_hourly_agg из CH"),
        (r"^def build_features", "feature engineering для обучения"),
        (r"^def encode_parking_codes", "кодирование категории паркинга"),
        (r"^def time_based_split", "разбиение по времени, не shuffle"),
        (r"^def train_and_evaluate", "обучение и сравнение baseline'ов"),
        (r"^def publish_current_model", "копия модели на PVC + CURRENT"),
        (r"^def get_bundle", "hot-reload модели из CURRENT"),
        (r"^def predict_demand", "HTTP-эндпоинт прогноза спроса"),
        (r"^def build_features_for_request", "сбор фич для inference"),
        (r"^FEATURE_COLUMNS = \[", "контракт порядка признаков"),
        (r"^with DAG\(", "объявление ночного DAG"),
        (r'^    dag_id="nightly_pipeline"', "идентификатор DAG"),
        (r'^    schedule="0 23', "cron: старт в 23:00 UTC"),
        (r"^    start_date=", "дата первого возможного run"),
        (r"^    catchup=False", "не догонять пропущенные дни"),
        (r"^    tags=", "теги в Airflow UI"),
        (r"^    ingest = PythonOperator", "задача ingest погоды"),
        (r"^    check_sources = PythonOperator", "задача validate_sources"),
        (r"^    spark_aggregate = KubernetesPodOperator", "Spark в отдельном Pod"),
        (r'^        task_id="spark_aggregate_demand"', "имя задачи ETL"),
        (r'^        namespace="drone-delivery"', "namespace в кластере k8s"),
        (r'^        image="localhost:5001/spark-jobs', "образ с PySpark"),
        (r'^        cmds=\["spark-submit"\]', "запуск через spark-submit"),
        (r'^        arguments=\[', "аргументы spark-submit"),
        (r'"--run-date", "\{\{ ds \}\}"', "data interval → дата инкремента"),
        (r"^        get_logs=True", "логи Pod в Airflow UI"),
        (r"^    check_agg = PythonOperator", "задача validate_agg"),
        (r"^    train_model = PythonOperator", "обучение (stub → модуль 11)"),
        (r"^    publish_model = PythonOperator", "публикация артефакта"),
        (r"ingest >> check_sources >>", "граф зависимостей DAG"),
        (r"^    client = clickhouse_connect", "подключение к ClickHouse"),
        (r"^    run_date = context\[\"ds\"\]", "дата data interval из Airflow"),
        (r"^    zones = \[", "зоны для запроса погоды"),
        (r"^    rows = \[\]", "накопитель строк для INSERT"),
        (r"^    for z in zones:", "цикл по городским зонам"),
        (r"^        r = requests\.get\(", "HTTP GET к Open-Meteo"),
        (r"^        r\.raise_for_status\(\)", "ошибка при не-2xx"),
        (r"^        data = r\.json\(\)", "разбор JSON ответа"),
        (r"^        for i, ts in enumerate", "почасовые точки за run_date"),
        (r"^            rows\.append\(", "одна строка weather_events"),
        (r"^    if not rows:", "пустой ответ — падаем"),
        (r"^    client\.insert\(", "batch INSERT в ClickHouse"),
        (r"xcom_push", "передать метрику следующей задаче"),
        (r"^    orders = _ch_query", "проверка числа заказов"),
        (r"^    parkings = _ch_query", "проверка справочника паркингов"),
        (r"^    if orders < MIN_ORDERS:", "fail fast: мало заказов"),
        (r"^    if parkings < MIN_PARKINGS:", "fail fast: нет паркингов"),
        (r"^    if total == 0:", "витрина пуста за дату"),
        (r"^    if null_zones > 0:", "есть строки без city_zone"),
        (r"^    parser = argparse\.ArgumentParser", "CLI для Spark-джобы"),
        (r"add_argument\(\"--clickhouse-host\"", "хост CH"),
        (r"add_argument\(\"--output-table\"", "целевая витрина"),
        (r"add_argument\(\"--run-date\"", "дата инкрементальной загрузки"),
        (r"^    args = parser\.parse_args\(\)", "разбор аргументов"),
        (r"SparkSession\.builder", "создание SparkSession"),
        (r"^    run_date = args\.run_date", "дата из Airflow {{ ds }}"),
        (r"^    orders = \($", "чтение order_events за run_date"),
        (r"spark\.read\.format\(\"jdbc\"\)", "чтение через JDBC"),
        (r'\.option\("url", jdbc\)', "URL подключения"),
        (r'\.option\("dbtable"', "имя таблицы / подзапрос"),
        (r'ClickHouseDriver', "JDBC-драйвер ClickHouse"),
        (r"^    weather = \($", "чтение weather_events за день"),
        (r"^    parkings = \($", "справочник parkings_dim"),
        (r"orders_hourly =", "агрегация заказов по часу"),
        (r'filter\(F\.col\("event_type"\)', "только OrderCreated"),
        (r"date_trunc\(\"hour\"", "округление timestamp до часа"),
        (r"groupBy\(\"hour\"", "группировка по часу и паркингу"),
        (r'F\.count\("\*"\)\.alias\("orders_count"\)', "число заказов"),
        (r'F\.avg\("weight_g"\)', "средний вес"),
        (r"weather_hourly =", "почасовая погода"),
        (r"orders_with_zone =", "join заказов с city_zone"),
        (r"F\.broadcast\(parkings", "broadcast маленького справочника"),
        (r"^    joined = ", "join заказов с погодой"),
        (r"how=\"left\"", "left join — погода может отсутствовать"),
        (r"Window\.partitionBy", "окно внутри паркинга"),
        (r'F\.lag\("orders_count", 1\)', "лаг спроса на 1 час"),
        (r"^    result = joined", "добавление лага к результату"),
        (r"delete_partition\(", "идемпотентность: DELETE перед append"),
        (r"result\.write\.format", "запись в ClickHouse"),
        (r'\.mode\("append"\)', "дозапись после DELETE"),
        (r'^if __name__ == "__main__":', "запуск из CLI"),
        (r"^    df = client\.query_df", "DataFrame из SQL"),
        (r"sort_values\(\[\"pickup_parking_id\"", "сортировка для лагов"),
        (r"hour_of_day", "час суток из timestamp"),
        (r"dayofweek", "день недели"),
        (r"hour_sin|hour_cos", "циклическое кодирование часа"),
        (r"dow_sin|dow_cos", "циклическое кодирование дня недели"),
        (r"groupby\(\"pickup_parking_id\"\)", "лаги отдельно по паркингу"),
        (r"\.shift\(1\)", "лаг 1 час"),
        (r"\.shift\(24\)", "лаг 24 часа (сутки)"),
        (r"dropna\(subset=", "убрать строки без лагов"),
        (r"pd\.factorize", "числовые коды паркингов"),
        (r"parking_map = \{", "словарь id → code"),
        (r"\.map\(parking_map\)", "применить маппинг на test"),
        (r"fillna\(-1\)", "неизвестный паркинг → -1"),
        (r"quantile\(1 - test_fraction\)", "граница train/test по времени"),
        (r"train = df\[df\[\"hour\"\] < cutoff\]", "train — прошлое"),
        (r"test = df\[df\[\"hour\"\] >= cutoff\]", "test — будущее"),
        (r"X_train, y_train =", "признаки и target для train"),
        (r"X_test, y_test =", "признаки и target для test"),
        (r"naive_1h_mae =", "MAE naive «час назад»"),
        (r"naive_24h_mae =", "MAE naive «вчера в это время»"),
        (r"Ridge\(alpha=", "линейная регрессия с L2"),
        (r"XGBRegressor\(", "основная модель XGBoost"),
        (r"n_estimators=", "число деревьев"),
        (r"max_depth=", "глубина деревьев"),
        (r"learning_rate=", "шаг обучения"),
        (r"random_state=42", "фиксированный seed"),
        (r"model\.fit\(", "обучение модели"),
        (r"ridge\.predict", "предсказание Ridge"),
        (r"model\.predict", "предсказание XGBoost"),
        (r"joblib\.dump\(", "сохранение кандидата модели"),
        (r"^    return \{", "метрики для XCom / gate"),
        (r"version = int\(time\.time\(\)\)", "версия = unix time"),
        (r"shutil\.copy\(", "копия на PVC"),
        (r'open\("/models/CURRENT"', "указатель на актуальную модель"),
        (r"^app = FastAPI\(\)", "приложение inference"),
        (r"^_bundle = None", "кэш загруженной модели"),
        (r"joblib\.load\(path\)", "загрузка .pkl с диска"),
        (r"@app\.get\(\"/predict/demand\"\)", "маршрут прогноза"),
        (r"max\(0\.0, float\(raw\)\)", "заказов не бывает < 0"),
        (r"parking_map\.get\(parking_id, -1\)", "код паркинга или -1"),
        (r"^    return \[hour_sin", "вектор фич в порядке FEATURE_COLUMNS"),
        (r"orders_with_zone = orders_hourly\.join\(broadcast", "broadcast join паркингов"),
        (r"^w = Window\.partitionBy", "окно для лага по паркингу"),
        (r"with_lags = joined\.withColumn", "колонка лага 1ч"),
        (r"^from airflow\.providers", "KubernetesPodOperator"),
        (r"^from datetime import datetime, timedelta", "datetime для DAG"),
        (r"^\}$", "конец словаря default_args"),
        (r"^\)$", "конец вызова / кортежа"),
        (r"^        zones = \[", "координаты зон погоды"),
        (r"^            params=\{", "параметры Open-Meteo API"),
        (r"^                \"latitude\"", "широта"),
        (r"^                \"longitude\"", "долгота"),
        (r"^                \"hourly\"", "почасовые метрики погоды"),
        (r"^                \"timezone\"", "часовой пояс"),
        (r"^                \"start_date\"", "начало интервала"),
        (r"^                \"end_date\"", "конец интервала"),
        (r"^            timeout=", "таймаут HTTP"),
        (r"^        \)$", "конец requests.get"),
        (r"^    \)$", "конец client.insert / JDBC"),
        (r"^        \)$", "конец spark.read"),
        (r"^    \($", "начало цепочки Spark/JDBC"),
        (r"^        \($", "вложенная цепочка"),
        (r"\.option\(\"query\"", "SQL для ALTER DELETE"),
        (r"\.option\(\"url\"", "URL JDBC-подключения"),
        (r"\.load\(\)$", "выполнить JDBC (action)"),
        (r"\.save\(\)$", "записать результат (action)"),
        (r"^    spark = ", "создать SparkSession"),
        (r"^    orders = \($", "DataFrame заказов"),
        (r"^    weather = \($", "DataFrame погоды"),
        (r"^    parkings = \($", "DataFrame справочника"),
        (r"^    orders_hourly =", "агрегация по часу"),
        (r"^    weather_hourly =", "почасовая погода"),
        (r"^    orders_with_zone =", "join с city_zone"),
        (r"^    joined = ", "join заказов и погоды"),
        (r"^    w = Window", "окно для lag"),
        (r"^    result = ", "итоговый DataFrame"),
        (r"^    \($", "начало write.format"),
        (r"^        result\.write", "запись в CH"),
        (r"^    \)$", "конец write"),
        (r"^FEATURE_COLUMNS = \[", "список признаков"),
        (r"^    \]$", "конец списка FEATURE_COLUMNS"),
        (r"^    client = get_client", "клиент ClickHouse"),
        (r"^                  temp_c", "колонки из витрины"),
        (r"^           FROM demand_hourly_agg", "обучающая таблица"),
        (r"^        ORDER BY pickup_parking_id", "сортировка для лагов"),
        (r"^    \"\)$", "конец SQL-строки"),
        (r"^    df\[\"hour_of_day\"\]", "признак часа"),
        (r"^    df\[\"dow\"\]", "признак дня недели"),
        (r"^    train = train\.copy", "копия train перед factorize"),
        (r"^    test = test\.copy", "копия test"),
        (r"^    return train, test, parking_map", "train/test + словарь"),
        (r"^    return train, test$", "разбиение выборки"),
        (r"^    return df$", "готовый DataFrame"),
        (r"^    return \{$", "словарь метрик"),
        (r"^    dst = ", "путь версии модели на PVC"),
        (r"^    global _bundle", "hot-reload кэша модели"),
        (r"^        path = ", "путь из CURRENT"),
        (r"^        _model_path = path", "запомнить загруженную версию"),
        (r"^    bundle = get_bundle", "актуальная модель"),
        (r"^    features = build_features", "вектор фич для predict"),
        (r"^    raw = bundle", "сырой прогноз XGBoost"),
        (r"^    prediction = max", "обрезка отрицательных значений"),
        (r"^    return \{\"parking_id\"", "JSON-ответ API"),
        (r"^    hour = pd\.Timestamp", "целевой час как Timestamp"),
        (r"^    row = client\.query_df", "история заказов для лагов"),
        (r"^        SELECT orders_count", "SQL: последние 24 часа"),
        (r"^        WHERE pickup_parking_id", "фильтр по паркингу"),
        (r"^        ORDER BY hour DESC", "сначала свежие часы"),
        (r"^    \"\"\", parameters=", "параметризованный SQL"),
        (r"train, test = time_based_split", "разделение по времени"),
        (r"test\[\"parking_code\"\] =", "код паркинга на test"),
        (r"KubernetesPodOperator$", "оператор Pod для Spark"),
        (r"^            \},$", "конец params Open-Meteo"),
        (r"^            \}\)$", "конец dict строки погоды"),
        (r"for r in rows\]", "строки для INSERT в CH"),
        (r"^    pass$", "заглушка publish"),
        (r"task_id=\"train_model\"", "задача обучения"),
        (r"task_id=\"publish_model\"", "задача публикации модели"),
        (r"ingest >> check_sources >>", "цепочка зависимостей DAG"),
        (r"DELETE WHERE toDate\(hour\)", "удаление партиции за run_date"),
        (r"weather\.withColumn\(\"hour\"", "почасовая погода"),
        (r"parkings\.select\(F\.col\(\"id\"\)", "id паркинга + city_zone"),
        (r"delete_partition\(spark", "идемпотентный DELETE перед append"),
        (r"^def encode_parking_codes", "кодирование паркингов только на train"),
        (r"joblib\.dump\(\{\"model\"", "сохранение модели и parking_map"),
        (r"build_features_for_request\(", "сбор фич для inference"),
        (r"\"predicted_orders\": prediction", "прогноз в JSON-ответе"),
        (r"^def build_features_for_request", "фичи для одного HTTP-запроса"),
        (r"lag1, lag24\]$", "вектор фич в порядке FEATURE_COLUMNS"),
        (r"^    \]$", "конец FEATURE_COLUMNS"),
        (r"orders_hourly\.join\(broadcast\(parkings\)", "broadcast join справочника"),
    ],
    "bash": [
        (r"^kubectl apply -f", "URL манифеста Altinity Operator"),
        (r"^clickhouse-client", "SQL-запрос через CLI ClickHouse"),
        (r"^airflow dags", "управление DAG в Airflow"),
        (r"SELECT count\(\)", "проверка числа строк"),
        (r"FROM drone_telemetry", "таблица телеметрии"),
        (r"FROM order_events", "таблица событий заказов"),
        (r"FROM drone_events", "бизнес-события дронов"),
        (r"FROM demand_hourly_agg", "витрина для ML"),
        (r"GROUP BY event_type", "разбивка по типу события"),
        (r"event_type, count\(\)", "счётчик по типам событий"),
        (r"toDate\(hour\) = today\(\)", "строки за сегодня"),
        (r"list-runs", "история запусков DAG"),
        (r"^# После успешного", "чекпоинт после DAG run"),
    ],
    "yaml": [
        (r"^apiVersion:", "версия API Kubernetes"),
        (r"ClickHouseInstallation", "тип CRD ClickHouse"),
        (r"^metadata:", "имя и namespace ресурса"),
        (r'^  name: "drone-ch"', "имя инсталляции ClickHouse"),
        (r"^spec:", "желаемая конфигурация CH"),
        (r"^  configuration:", "параметры кластера CH"),
        (r"^    clusters:", "описание кластера"),
        (r"^kind:", "тип ресурса Kubernetes"),
        (r'^  name: "drone-ch"', "имя ClickHouseInstallation"),
        (r"namespace: drone-delivery", "namespace курса"),
        (r"shardsCount:", "число шардов (1 для учебного)"),
        (r"replicasCount:", "число реплик на шард"),
    ],
    "go": [
        (r"^func \(h \*ParkingHandler\) DemandForecast", "обработчик прогноза спроса"),
        (r"r\.PathValue\(\"id\"\)", "id паркинга из URL"),
        (r"r\.URL\.Query\(\)\.Get\(\"hour_iso\"\)", "целевой час из query"),
        (r"h\.mlClient\.Get\(", "HTTP GET к ML inference"),
        (r"predict/demand", "эндпоинт прогноза"),
        (r"r\.Context\(\)", "контекст запроса для отмены"),
        (r"resp, err :=", "ответ ML-сервиса"),
        (r"^\}$", "конец функции"),
    ],
}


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


def split_comment(code: str, lang: str) -> tuple[str, str | None]:
    """Отделить inline-комментарий от кода."""
    if lang in ("python", "bash", "yaml", "dockerfile"):
        if "#" in code:
            idx = code.index("#")
            # не трогаем # внутри строк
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


def line_has_cyrillic(text: str) -> bool:
    return bool(CYRILLIC_RE.search(text))


def match_comment(code: str, lang: str) -> str | None:
    rules = RULES.get(lang, [])
    for pattern, text in rules:
        m = re.search(pattern, code)
        if m:
            try:
                return m.expand(text) if "\\" in text else text
            except re.error:
                return text
    return None


def generic_comment(code: str, lang: str) -> str | None:
    stripped = code.strip()
    if not stripped:
        return None
    if stripped in {"(", ")", "{", "[", "},", "),", "];", "pass", "..."}:
        return None
    if stripped == "]":
        return "конец списка"
    if stripped == "}":
        return "конец блока"
    if stripped.endswith(","):
        return "элемент списка"
    if lang == "sql" and re.match(r"^\w+.*AS ", stripped, re.I):
        return "колонка в SELECT"
    if lang == "python" and stripped.startswith("import "):
        return "импорт модуля"
    if lang == "python" and stripped.startswith("from "):
        return "импорт из пакета"
    if lang == "python" and stripped.startswith("@"):
        return "декоратор"
    if lang == "python" and stripped.startswith("def "):
        return "объявление функции"
    if lang == "python" and stripped.startswith("class "):
        return "объявление класса"
    if lang == "python" and stripped.startswith("return "):
        return "возврат значения"
    if lang == "python" and stripped.startswith(("if ", "elif ", "else:", "for ", "while ", "with ", "try:", "except")):
        return "управляющая конструкция"
    if lang == "python" and "=" in stripped and not stripped.startswith("."):
        return "присваивание"
    if lang == "python" and stripped.startswith("."):
        return "цепочка вызовов"
    if lang == "sql" and re.match(r"^[a-z_]+", stripped, re.I):
        return "фрагмент SQL"
    if lang == "go" and ":=" in stripped:
        return "короткое объявление"
    if lang == "go" and stripped.startswith("func "):
        return "обработчик HTTP"
    if lang == "bash" and stripped.startswith("clickhouse-client"):
        return "запрос к ClickHouse"
    if lang == "yaml" and ":" in stripped:
        return "поле манифеста"
    return "строка кода"


def annotate_line(line: str, lang: str) -> str:
    raw = line.rstrip("\n")
    if not raw.strip():
        return line
    if line_has_cyrillic(raw):
        return line

    prefix = COMMENT_PREFIX[lang]
    stripped = raw.strip()

    if stripped.startswith(prefix) and not line_has_cyrillic(stripped):
        hint = match_comment(stripped, lang) or "пояснение секции"
        return f"{raw} — {hint}" + ("\n" if line.endswith("\n") else "")

    code_part, comment_part = split_comment(raw, lang)
    if comment_part and line_has_cyrillic(comment_part):
        return line

    hint = match_comment(code_part, lang) or generic_comment(code_part, lang)
    if not hint:
        return line

    inline = f"{code_part}  {prefix} {hint}"
    if comment_part and not line_has_cyrillic(comment_part):
        inline = f"{code_part}  {prefix} {hint}  {comment_part.lstrip()}"
    return inline + ("\n" if line.endswith("\n") else "")


def annotate_block(lang: str, body: str) -> str:
    if lang not in CODE_LANGS:
        return body
    result = body
    for _ in range(5):
        lines = result.splitlines(keepends=True)
        new_lines = [annotate_line(line, lang) for line in lines]
        updated = "".join(new_lines)
        if updated == result:
            break
        result = updated
    return result


def fix_artifacts(text: str) -> str:
    """Убрать артефакты ранних прогонов и дубли комментариев."""
    text = (
        text.replace("таблица \\1", "таблица")
        .replace("создать таблицу \\1", "таблица дедуп")
        .replace("целевая таблица \\1", "целевая таблица")
    )
    out_lines: list[str] = []
    for line in text.splitlines(keepends=True):
        cleaned = line
        for _ in range(8):
            new = re.sub(r"(  (?:#|//|--) [^\n#]+) \1", r"\1", cleaned)
            if new == cleaned:
                break
            cleaned = new
        out_lines.append(cleaned)
    return "".join(out_lines)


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
        if lang not in CODE_LANGS:
            return match.group(0)
        new_body = annotate_block(lang, body)
        if new_body != body:
            changed += 1
        return f"```{match.group(1)}\n{new_body}```"

    new_chunk = FENCE_RE.sub(replacer, chunk)
    new_chunk = fix_artifacts(new_chunk)
    return before + new_chunk + after, changed


def main() -> None:
    text = COURSE.read_text(encoding="utf-8")
    new_text, n = process_modules(text)
    if n == 0:
        print("Нет изменений — все блоки уже прокомментированы?")
        return
    COURSE.write_text(new_text, encoding="utf-8")
    verify_utf8(COURSE)
    print(f"Прокомментировано блоков: {n}")
    print(f"UTF-8 OK: {COURSE}")


if __name__ == "__main__":
    main()
