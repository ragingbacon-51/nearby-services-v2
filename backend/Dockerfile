FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# collectstatic runs at build time with throwaway settings; real secrets are injected at runtime.
RUN DEBUG=1 python manage.py collectstatic --noinput \
    && useradd --system --no-create-home app \
    && chown -R app /app
USER app

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "-c", "gunicorn.conf.py"]
