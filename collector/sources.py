"""
sources.py — парсеры источников данных.

Каждая функция обращается к своему API и возвращает СЫРОЙ ответ
(в том виде, в каком его отдаёт источник). Приведением к единому
формату занимается отдельный модуль normalize.py — это разделение
ответственности: здесь мы только "добываем", там — "причёсываем".

Два источника намеренно отдают данные в РАЗНОЙ структуре:
  - Open-Meteo:     температура в поле current_weather.temperature
  - OpenWeatherMap: температура в поле main.temp
Это и есть та самая "разнородность", ради нормализации которой
существует вся система.
"""

import os
import requests

# Список городов, по которым собираем погоду.
# Координаты нужны для Open-Meteo, имя — для OpenWeatherMap.
CITIES = [
    {"name": "Moscow",           "lat": 55.7558, "lon": 37.6176},
    {"name": "Saint Petersburg", "lat": 59.9343, "lon": 30.3351},
    {"name": "Novosibirsk",      "lat": 55.0084, "lon": 82.9357},
]

# Таймаут на сетевые запросы (секунды), чтобы сервис не зависал навсегда.
TIMEOUT = 10


def fetch_open_meteo(city):
    """
    Источник 1: Open-Meteo (https://open-meteo.com).
    Бесплатный, без API-ключа. Возвращает JSON, где текущая погода
    лежит в объекте current_weather.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": city["lat"],
        "longitude": city["lon"],
        "current_weather": True,
        "hourly": "relativehumidity_2m",
        "timezone": "auto",
    }
    response = requests.get(url, params=params, timeout=TIMEOUT)
    response.raise_for_status()  # выбросит исключение при HTTP-ошибке
    return response.json()


def fetch_openweathermap(city):
    """
    Источник 2: OpenWeatherMap (https://openweathermap.org).
    Требует бесплатный API-ключ, который читается из переменной
    окружения OWM_API_KEY (мы кладём его в .env, а не в код).
    Структура ответа отличается: температура — в main.temp,
    ветер — в wind.speed, влажность — в main.humidity.
    """
    api_key = os.getenv("OWM_API_KEY")
    if not api_key:
        raise RuntimeError("Не задан OWM_API_KEY (проверьте файл .env)")

    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city["name"],
        "appid": api_key,
        "units": "metric",  # чтобы температура была в Цельсиях
    }
    response = requests.get(url, params=params, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


# Реестр источников: имя источника -> функция-парсер.
# main.py перебирает этот словарь, поэтому добавить третий источник
# в будущем — это просто дописать сюда ещё одну строку.
SOURCES = {
    "open-meteo": fetch_open_meteo,
    "openweathermap": fetch_openweathermap,
}
