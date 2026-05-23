"""
main.py — точка входа сервиса сбора данных (collector).

Связывает всё воедино по циклу:
  1. перебирает источники (sources.SOURCES) и города (sources.CITIES);
  2. парсит сырые данные;
  3. нормализует их к единой схеме (normalize.normalize);
  4. сохраняет в PostgreSQL, не допуская дублей.

Запускается периодически (интервал задаётся переменной окружения
COLLECT_INTERVAL, по умолчанию 600 секунд = 10 минут). Между циклами
сервис "спит", поэтому контейнер работает постоянно.
"""

import os
import time
import logging

import psycopg2
from psycopg2.extras import execute_values

import sources
import normalize

# Настройка логирования: пишем в stdout, чтобы логи было видно
# через `docker compose logs collector`.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("collector")


def get_db_connection():
    """
    Открывает соединение с PostgreSQL. Параметры берутся из переменных
    окружения, которые docker-compose прокидывает в контейнер.
    """
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "postgres"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "weather"),
        user=os.getenv("DB_USER", "weather"),
        password=os.getenv("DB_PASSWORD", "weather"),
    )


def collect_once(conn):
    """Один полный цикл сбора: все источники по всем городам."""
    rows = []

    for source_name, fetch_func in sources.SOURCES.items():
        for city in sources.CITIES:
            try:
                raw = fetch_func(city)
                record = normalize.normalize(source_name, city["name"], raw)
                rows.append(record)
                log.info(
                    "OK %s / %s: temp=%s",
                    source_name, city["name"], record["temperature"],
                )
            except Exception as e:
                # Если один источник упал — не роняем весь цикл,
                # просто логируем и идём дальше.
                log.error("FAIL %s / %s: %s", source_name, city["name"], e)

    if rows:
        save_rows(conn, rows)


def save_rows(conn, rows):
    """
    Пакетная вставка в таблицу weather.

    Дубли отсекаются на уровне БД: в таблице есть UNIQUE-ограничение
    (source, city, measured_at), а здесь используется
    ON CONFLICT DO NOTHING — повторная запись тех же данных просто
    игнорируется без ошибки. Это и есть "обработка повторяющихся данных"
    из ТЗ.
    """
    sql = """
        INSERT INTO weather
            (source, city, temperature, wind_speed, humidity, measured_at)
        VALUES %s
        ON CONFLICT (source, city, measured_at) DO NOTHING
    """
    values = [
        (
            r["source"], r["city"], r["temperature"],
            r["wind_speed"], r["humidity"], r["measured_at"],
        )
        for r in rows
    ]
    with conn.cursor() as cur:
        execute_values(cur, sql, values)
    conn.commit()
    log.info("Записано строк (без учёта дублей): %d", len(values))


def main():
    interval = int(os.getenv("COLLECT_INTERVAL", "600"))
    log.info("Collector запущен. Интервал сбора: %d сек.", interval)

    # При старте ждём, пока БД будет готова принимать соединения
    # (postgres может подниматься чуть дольше, чем collector).
    conn = None
    while conn is None:
        try:
            conn = get_db_connection()
        except Exception as e:
            log.warning("БД ещё не готова (%s). Повтор через 3 сек...", e)
            time.sleep(3)
    log.info("Соединение с БД установлено.")

    # Основной бесконечный цикл сбора.
    while True:
        try:
            collect_once(conn)
        except Exception as e:
            log.error("Ошибка цикла сбора: %s", e)
            # Переустанавливаем соединение на случай обрыва.
            try:
                conn = get_db_connection()
            except Exception:
                pass
        time.sleep(interval)


if __name__ == "__main__":
    main()
