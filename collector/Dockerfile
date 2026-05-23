FROM python:3.11-slim

WORKDIR /app

# Сначала зависимости — чтобы Docker кэшировал слой и не переустанавливал
# их при каждом изменении кода.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Затем код сервиса.
COPY sources.py normalize.py main.py ./

# Запуск сервиса сбора данных.
CMD ["python", "main.py"]
