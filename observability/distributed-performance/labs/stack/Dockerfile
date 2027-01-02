FROM python:3.12.11-slim
WORKDIR /app
RUN pip install --no-cache-dir opentelemetry-sdk==1.36.0 opentelemetry-exporter-otlp-proto-http==1.36.0 prometheus-client==0.22.1 redis==6.4.0 "psycopg[binary]==3.2.9" psycopg-pool==3.2.6 kafka-python==2.2.15
COPY *.py ./
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 65534
CMD ["python","shop.py"]
