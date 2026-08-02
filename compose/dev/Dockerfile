# syntax=docker/dockerfile:1

# Comments are provided throughout this file to help you get started.
# If you need more help, visit the Dockerfile reference guide at
# https://docs.docker.com/engine/reference/builder/

ARG PYTHON_VERSION=3.14
FROM python:${PYTHON_VERSION}-slim-bookworm as base

# Prevents Python from writing pyc files.
ENV PYTHONDONTWRITEBYTECODE=1

# Keeps Python from buffering stdout and stderr to avoid situations where
# the application crashes without emitting any logs due to buffering.
ENV PYTHONUNBUFFERED=1

# Install system packages required by Wagtail and Django.
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update --yes --quiet && apt-get install --yes --quiet --no-install-recommends \
    build-essential \
    libpq-dev \
    default-libmysqlclient-dev \
    libjpeg62-turbo-dev \
    zlib1g-dev \
    libwebp-dev

WORKDIR /app

RUN pip install --upgrade pip

COPY ./requirements.txt .

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

COPY ./compose/dev/entrypoint.sh ./entrypoint.sh

RUN sed -i 's/\r$//g' ./entrypoint.sh && chmod +x ./entrypoint.sh

COPY ./compose/dev/start.sh ./start.sh

RUN sed -i 's/\r$//g' ./start.sh && chmod +x ./start.sh

# Copy application code
COPY ./waggylabs ./waggylabs
COPY ./waggylabs_site ./waggylabs_site
COPY ./manage.py ./manage.py

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]

# Run the application.
# CMD gunicorn 'waggylabs_site.wsgi' --bind=0.0.0.0:8000
