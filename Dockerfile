FROM python:3.14-slim

WORKDIR /app

# Сначала зависимости: этот слой кэшируется и не пересобирается при правках кода
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]