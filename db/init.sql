-- init.sql — схема базы данных.
-- Этот файл PostgreSQL выполняет АВТОМАТИЧЕСКИ при первом запуске
-- контейнера (мы примонтируем его в /docker-entrypoint-initdb.d/).
-- Повторно при перезапусках он не запускается, пока том с данными цел.

-- Основная (и единственная обязательная по ТЗ) таблица.
CREATE TABLE IF NOT EXISTS weather (
    id           SERIAL PRIMARY KEY,          -- первичный ключ (требование ТЗ)
    source       VARCHAR(50)  NOT NULL,        -- источник: open-meteo / openweathermap
    city         VARCHAR(100) NOT NULL,        -- город
    temperature  REAL,                         -- температура, °C
    wind_speed   REAL,                         -- скорость ветра, м/с
    humidity     REAL,                         -- влажность, %
    measured_at  VARCHAR(40),                  -- время измерения по данным источника
    collected_at TIMESTAMPTZ NOT NULL DEFAULT now(),  -- когда мы это собрали

    -- Ограничение уникальности: одна и та же запись (источник+город+время
    -- измерения) не должна попадать в базу дважды. На него опирается
    -- ON CONFLICT DO NOTHING в коде collector'а для отсечения дублей.
    CONSTRAINT uq_weather UNIQUE (source, city, measured_at)
);

-- Индекс для ускорения выборок по источнику и городу (для аналитики/Metabase).
CREATE INDEX IF NOT EXISTS idx_weather_source_city ON weather (source, city);
