FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements/requirements.txt /app/requirements.txt
RUN pip install --require-hashes -r requirements.txt
COPY src /app/src
WORKDIR /app/src
RUN DJANGO_SETTINGS_MODULE=core.settings.development python manage.py collectstatic --noinput
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid app --no-create-home app
USER app
EXPOSE 8000
CMD ["gunicorn", "--config", "core/gunicorn.conf.py", "core.wsgi:application"]
