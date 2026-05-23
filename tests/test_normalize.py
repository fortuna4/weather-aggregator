"""
test_normalize.py — модульные тесты нормализатора.

Проверяют главное по ТЗ: что данные из РАЗНЫХ по структуре источников
приводятся к ОДНОЙ единой схеме с одинаковым набором полей.
Запуск: pytest
"""

import os
import sys

# Добавляем папку collector в путь импорта, чтобы тесты видели модули.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collector"))

import normalize  # noqa: E402


# Единый набор полей, который должен быть у любой нормализованной записи.
EXPECTED_KEYS = {
    "source", "city", "temperature", "wind_speed", "humidity", "measured_at"
}


def test_open_meteo_normalization():
    """Ответ Open-Meteo приводится к единой схеме."""
    raw = {
        "current_weather": {
            "temperature": 12.5,
            "windspeed": 3.4,
            "time": "2026-05-24T10:00",
        },
        "hourly": {"relativehumidity_2m": [80, 78, 75]},
    }
    result = normalize.normalize_open_meteo("Moscow", raw)

    assert set(result.keys()) == EXPECTED_KEYS
    assert result["source"] == "open-meteo"
    assert result["city"] == "Moscow"
    assert result["temperature"] == 12.5
    assert result["wind_speed"] == 3.4
    assert result["humidity"] == 80


def test_openweathermap_normalization():
    """Ответ OpenWeatherMap (другая структура!) приводится к ТОЙ ЖЕ схеме."""
    raw = {
        "main": {"temp": 15.0, "humidity": 60},
        "wind": {"speed": 5.1},
        "dt": 1716544800,
    }
    result = normalize.normalize_openweathermap("Moscow", raw)

    assert set(result.keys()) == EXPECTED_KEYS
    assert result["source"] == "openweathermap"
    assert result["temperature"] == 15.0
    assert result["wind_speed"] == 5.1
    assert result["humidity"] == 60
    assert result["measured_at"] is not None  # timestamp переведён в ISO


def test_both_sources_have_identical_schema():
    """Ключевая проверка: схемы из обоих источников СОВПАДАЮТ."""
    om = normalize.normalize_open_meteo("Moscow", {
        "current_weather": {"temperature": 1, "windspeed": 1, "time": "t"},
        "hourly": {"relativehumidity_2m": [50]},
    })
    owm = normalize.normalize_openweathermap("Moscow", {
        "main": {"temp": 1, "humidity": 50}, "wind": {"speed": 1}, "dt": 1716544800,
    })
    assert set(om.keys()) == set(owm.keys())


def test_missing_fields_do_not_crash():
    """Если источник вернул неполные данные — нормализатор не падает."""
    result = normalize.normalize_open_meteo("Moscow", {})
    assert result["temperature"] is None
    assert set(result.keys()) == EXPECTED_KEYS
