# Stage 1: Build frontend
FROM node:20-slim AS frontend
WORKDIR /app

COPY package.json ./
RUN npm install

COPY index.html vite.config.ts tsconfig.json tsconfig.app.json tsconfig.node.json eslint.config.js ./
COPY src ./src
COPY public ./public
RUN npm run build:prod

# Stage 2: Python backend
FROM python:3.13-slim

WORKDIR /app

# Install tesseract for OCR (text regions)
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-kor \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv


# Copy project files
COPY pyproject.toml uv.lock ./
COPY app ./app
COPY --from=frontend /app/dist ./dist

# Install dependencies and project
RUN uv sync --no-dev --extra cpu

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
