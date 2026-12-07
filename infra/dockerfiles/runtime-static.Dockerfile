FROM python:3.11-alpine
RUN adduser -D -u 10001 autohost && mkdir -p /app && chown 10001:10001 /app
USER 10001:10001
WORKDIR /app
