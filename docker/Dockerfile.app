FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md config.example.yaml ./
COPY src ./src

RUN pip install --no-cache-dir -e ".[ssh]"
