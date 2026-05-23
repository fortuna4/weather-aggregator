"""
normalize.py — нормализация данных.

Это ключевой этап по ТЗ. Сюда приходят сырые ответы от разных API
(с разными именами полей и разной вложенностью), а на выходе —
единая структура с фиксированным набором полей:

    source        — название источника (open-meteo / openweathermap)
    city          — город
    temperature   — температура, °C
    wind_speed    — скорость ветра, м/с
    humidity      — влажность, %
    measured_at   — время измерения по данным источника (ISO-строка)

Благодаря этому в базу данных всё ложится одинаково, независимо
от того, из какого источника пришло.
"""

from datetime import datetime, timezone


def normalize_open_meteo(city_name, raw):
    """Приводит ответ Open-Meteo к единой схеме."""
    current = raw.get("current_weather", {})

    # Влажность в Open-Meteo лежит отдельно — в почасовом массиве.
    # Берём первое доступное значение (упрощённо, для учебного проекта).
    humidity = None
    hourly = raw.get("hourly", {})
    hums = hourly.get("relativehumidity_2m")
    if hums:
        humidity = hums[0]

    return {
        "source": "open-meteo",
        "city": city_name,
        "temperature": current.get("temperature"),
        "wind_speed": current.get("windspeed"),
        "humidity": humidity,
        "measured_at": current.get("time"),
    }


def normalize_openweathermap(city_name, raw):
    """Приводит ответ OpenWeatherMap к единой схеме."""
    main = raw.get("main", {})
    wind = raw.get("wind", {})

    # OWM отдаёт время в виде Unix timestamp (секунды) -> переводим в ISO.
    measured_at = None
    dt = raw.get("dt")
    if dt is not None:
        measured_at = datetime.fromtimestamp(dt, tz=timezone.utc).isoformat()

    return {
        "source": "openweathermap",
        "city": city_name,
        "temperature": main.get("temp"),
        "wind_speed": wind.get("speed"),
        "humidity": main.get("humidity"),
        "measured_at": measured_at,
    }


# Реестр нормализаторов: имя источника -> функция-нормализатор.
# Должен совпадать по ключам с SOURCES в sources.py.
NORMALIZERS = {
    "open-meteo": normalize_open_meteo,
    "openweathermap": normalize_openweathermap,
}


def normalize(source_name, city_name, raw):
    """Выбирает нужный нормализатор по имени источника и применяет его."""
    func = NORMALIZERS[source_name]
    return func(city_name, raw)
