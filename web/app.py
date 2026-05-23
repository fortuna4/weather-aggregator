"""
app.py — веб-приложение (сервис визуализации/отображения).

По ТЗ нужно минимум 2 страницы. Здесь их три:
  /          — главная: последние собранные данные из БД в виде таблицы;
  /analytics — аналитика: встроенный дашборд Metabase;
  /logs      — логи: последние записи о сборе (что и когда попало в базу).

Приложение НЕ парсит данные само — оно только читает то, что collector
уже положил в PostgreSQL. Это чистое разделение ролей между сервисами.
"""

import os
import logging

import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, render_template

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("web")

# Адрес Metabase для встраивания на страницу аналитики.
# Берём из окружения, по умолчанию — путь через Nginx.
METABASE_URL = os.getenv("METABASE_URL", "/analytics-app/")


def get_db_connection():
    """Соединение с PostgreSQL (параметры из переменных окружения)."""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "postgres"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "weather"),
        user=os.getenv("DB_USER", "weather"),
        password=os.getenv("DB_PASSWORD", "weather"),
        cursor_factory=RealDictCursor,
    )


def query(sql, params=None):
    """Выполняет SELECT и возвращает список словарей. При ошибке — пустой список."""
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            result = cur.fetchall()
        conn.close()
        return result
    except Exception as e:
        log.error("Ошибка запроса к БД: %s", e)
        return []


@app.route("/")
def index():
    """Главная: самые свежие измерения по каждому городу и источнику."""
    rows = query("""
        SELECT source, city, temperature, wind_speed, humidity,
               measured_at, collected_at
        FROM weather
        ORDER BY collected_at DESC
        LIMIT 50
    """)
    # Небольшая сводка для карточек наверху страницы.
    stats = query("""
        SELECT source, COUNT(*) AS cnt, ROUND(AVG(temperature)::numeric, 1) AS avg_temp
        FROM weather
        GROUP BY source
    """)
    return render_template("index.html", rows=rows, stats=stats)


@app.route("/analytics")
def analytics():
    """Аналитика: встроенный дашборд Metabase."""
    return render_template("analytics.html", metabase_url=METABASE_URL)


@app.route("/logs")
def logs():
    """Логи: последние записи о сборе данных (по времени попадания в БД)."""
    rows = query("""
        SELECT source, city, temperature, collected_at
        FROM weather
        ORDER BY collected_at DESC
        LIMIT 100
    """)
    return render_template("logs.html", rows=rows)


@app.route("/health")
def health():
    """Технический маршрут для проверки, что сервис жив (пригодится для тестов/CI)."""
    return {"status": "ok"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
