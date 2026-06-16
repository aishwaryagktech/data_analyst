# ── Stage 1: Python backend ────────────────────────────────────────────────
FROM python:3.11-slim AS backend

WORKDIR /app

# System deps for matplotlib
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir -e ".[dev]"

COPY . .
RUN mkdir -p data/uploads outputs/charts

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]


# ── Stage 2: React frontend (dev) ─────────────────────────────────────────
FROM node:20-alpine AS dev

WORKDIR /app
COPY frontend/package.json ./
RUN npm install
COPY frontend/ .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host"]


# ── Stage 3: React frontend (production build) ────────────────────────────
FROM node:20-alpine AS frontend-build

WORKDIR /app
COPY frontend/package.json ./
RUN npm install
COPY frontend/ .
RUN npm run build


# ── Stage 4: Production – backend serves built frontend ───────────────────
FROM python:3.11-slim AS production

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir -e .

COPY . .
COPY --from=frontend-build /app/dist ./frontend/dist

RUN mkdir -p data/uploads outputs/charts

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
