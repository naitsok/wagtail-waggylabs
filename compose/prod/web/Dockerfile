ARG PYTHON_VERSION=3.14

####################
# FRONTEND BUILDER #
####################

FROM node:22-bookworm-slim AS frontend-builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY frontend ./frontend
COPY scripts ./scripts
COPY waggylabs/static ./waggylabs/static
RUN npm run build && npm run build:vendor


###########
# BUILDER #
###########

# pull official base image
FROM python:${PYTHON_VERSION}-slim-bookworm AS builder

# set work directory
WORKDIR /app

# set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# install system dependencies
RUN apt-get update --yes --quiet && apt-get install --yes --quiet --no-install-recommends \
  build-essential \
  libpq-dev \
  libjpeg62-turbo-dev \
  zlib1g-dev \
  libwebp-dev
RUN apt-get clean && \
  rm -rf /var/lib/apt/lists/*

# install python dependencies
RUN pip install --upgrade pip
COPY ./requirements.txt .
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /app/wheels -r requirements.txt


#########
# FINAL #
#########

FROM python:${PYTHON_VERSION}-slim-bookworm AS base

# create directory for the app user
RUN mkdir -p /home/app

# create the app user
RUN addgroup --system app && useradd -r -u 101 -g app app

# create the appropriate directories
ENV HOME=/home/app
ENV APP_HOME=/home/app/web
RUN mkdir $APP_HOME
RUN mkdir $APP_HOME/staticfiles
RUN mkdir $APP_HOME/mediafiles
WORKDIR $APP_HOME

# Install runtime system packages required by Wagtail and Django.
RUN apt-get update --yes --quiet && apt-get install --yes --quiet --no-install-recommends \
  libpq5 \
  libjpeg62-turbo \
  zlib1g \
  libwebp7
RUN apt-get clean && \
  rm -rf /var/lib/apt/lists/*

# install dependencies
COPY --from=builder /app/wheels /wheels
COPY --from=builder /app/requirements.txt .
RUN pip install --upgrade pip
RUN pip install --no-cache /wheels/*

# copy entrypoint.sh
COPY ./compose/prod/web/entrypoint.sh .
RUN sed -i 's/\r$//g'  $APP_HOME/entrypoint.sh
RUN chmod +x  $APP_HOME/entrypoint.sh

# copy start.sh
COPY ./compose/prod/web/start.sh .
RUN sed -i 's/\r$//g'  $APP_HOME/start.sh
RUN chmod +x  $APP_HOME/start.sh

# copy project
COPY ./waggylabs ./waggylabs
COPY --from=frontend-builder /app/waggylabs/static/waggylabs/js/bundle.js $APP_HOME/waggylabs/static/waggylabs/js/bundle.js
COPY --from=frontend-builder /app/waggylabs/static/waggylabs/vendor $APP_HOME/waggylabs/static/waggylabs/vendor
COPY ./waggylabs_site ./waggylabs_site
COPY ./manage.py ./manage.py

# chown all the files to the app user
RUN chown -R app:app $APP_HOME

# change to the app user
USER app

# run entrypoint.sh
ENTRYPOINT ["/home/app/web/entrypoint.sh"]
CMD ["./start.sh"]
