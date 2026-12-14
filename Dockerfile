FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.lock ./requirements.lock
RUN python -m pip install -r requirements.lock \
    && useradd --uid 10001 --create-home tinir
COPY --chown=tinir:tinir . /app
# Collect public assets during build; this value is not a production secret.
RUN DJANGO_SECRET_KEY=collectstatic-build-only-not-for-runtime DJANGO_DEBUG=0 PGHOST=db \
    python manage.py collectstatic --noinput
USER 10001:10001
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "60", "--worker-tmp-dir", "/tmp", "--access-logfile", "-", "--access-logformat", "%(m)s %(s)s %(L)s", "--error-logfile", "-"]
