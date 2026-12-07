FROM python:3.11-slim
RUN useradd -u 10001 -m autohost && mkdir -p /app && chown 10001:10001 /app
USER 10001:10001
WORKDIR /app
