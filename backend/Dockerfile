FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_APP=run.py

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["sh", "-c", "LABBOX_AUTO_CREATE_TABLES=false LABBOX_ENABLE_SCHEDULER=false flask db upgrade && LABBOX_AUTO_CREATE_TABLES=false LABBOX_ENABLE_SCHEDULER=false flask seed-defaults && exec gunicorn --bind 0.0.0.0:5000 --workers 4 --threads 2 --timeout 120 run:app"]
