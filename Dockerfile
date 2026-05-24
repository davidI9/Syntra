# ── Build stage: Frontend ──────────────────────────────────────────────────────
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY src/frontend/package*.json ./
RUN npm ci
COPY src/frontend/ ./
RUN npm run build

# ── Runtime stage: Backend + Frontend ─────────────────────────────────────────
FROM python:3.11-slim AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip

WORKDIR /app/backend

# Copy config and requirements
COPY src/backend/pyproject.toml src/backend/requirements.txt ./

# Install dependencies from requirements.txt
RUN pip install -r requirements.txt

# Copy source code
COPY src/backend/ ./

# Copy frontend assets  
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

ENV BACKEND_HOST=0.0.0.0
ENV BACKEND_PORT=8000

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
