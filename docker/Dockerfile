FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    COMPASS_DATA_DIR=/data COMPASS_SITE_DIR=/site DAGSTER_HOME=/data/dagster

WORKDIR /app
# Dependencies first, so a change in the code does not install them again
COPY pyproject.toml ./
RUN mkdir -p src/compass && touch src/compass/__init__.py && pip install -e ".[dagster]"
COPY src src
COPY dbt dbt
COPY reference reference
COPY docs docs
COPY docker/dagster.yaml docker/dagster.yaml

RUN useradd --create-home compass && mkdir -p /data /site && chown -R compass /data /site /app
USER compass
CMD ["compass", "run"]
