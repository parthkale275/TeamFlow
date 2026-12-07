FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Create an unprivileged runtime user.
RUN groupadd --system teamflow \
    && useradd --system --gid teamflow --create-home teamflow

# Install the Python package.
COPY pyproject.toml ./
COPY src/ ./src/

RUN pip install --no-cache-dir .

# Alembic needs its configuration and migration scripts at runtime.
COPY alembic.ini ./
COPY migrations/ ./migrations/

USER teamflow

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn teamflow.api.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips=${FORWARDED_ALLOW_IPS:-127.0.0.1}"]
