FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates && rm -rf /var/lib/apt/lists/*
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt
COPY setup_vision.py ./
RUN python setup_vision.py
COPY . .
RUN python manage.py collectstatic --noinput && useradd --create-home appuser
ENV DJANGO_SETTINGS_MODULE=hub.production
USER appuser
EXPOSE 8000
CMD ["python", "serve.py"]
