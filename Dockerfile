# Stage 1: Build Next.js standalone frontend
FROM node:20-bookworm-slim AS frontend-builder

WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci || npm install

COPY frontend/ ./
ARG AUTOHOST_INTERNAL_API_URL=http://127.0.0.1:8001
ENV AUTOHOST_INTERNAL_API_URL=$AUTOHOST_INTERNAL_API_URL
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# Stage 2: Combined Python + Node.js runtime for Railway
FROM python:3.11-slim-bookworm

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates procps git \
    && rm -rf /var/lib/apt/lists/*

# Copy Node.js 20 & npm from frontend-builder so both Next.js and user JS/TS apps run
COPY --from=frontend-builder /usr/local/bin/node /usr/local/bin/node
COPY --from=frontend-builder /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -sf ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -sf ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && ln -sf ../lib/node_modules/corepack/dist/corepack.js /usr/local/bin/corepack

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY migrations /app/migrations
COPY backend /app/backend

COPY --from=frontend-builder /app/frontend/.next/standalone /app/frontend
COPY --from=frontend-builder /app/frontend/.next/static /app/frontend/.next/static
COPY --from=frontend-builder /app/frontend/public /app/frontend/public

COPY start.sh /app/start.sh
RUN chmod +x /app/start.sh

ENV PYTHONPATH=/app/backend
ENV AUTOHOST_DATA_DIR=/app/data
ENV AUTOHOST_RUNTIME_MODE=sandbox
ENV AUTOHOST_INTERNAL_API_URL=http://127.0.0.1:8001

EXPOSE 3000

CMD ["/app/start.sh"]
