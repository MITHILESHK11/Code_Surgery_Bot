FROM python:3.11-slim
WORKDIR /app

RUN pip install --upgrade pip

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Worker usually runs on 8081 but Cloud Run provides $PORT
EXPOSE 8081

CMD ["python", "main.py"]
