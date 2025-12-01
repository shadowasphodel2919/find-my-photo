# =========================================================
# 1. Base image with system dependencies
# =========================================================
FROM python:3.10-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Install system-level dependencies for facenet-pytorch, faiss, opencv, torch
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libopenblas-dev \
    libomp-dev \
    libgl1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# =========================================================
# 2. Builder image — install dependencies into wheels
# =========================================================
FROM base AS builder

WORKDIR /app

COPY requirements.txt .

RUN pip install --upgrade pip && \
    pip wheel --wheel-dir /wheels -r requirements.txt

# =========================================================
# 3. Final image — minimal with only installed wheels
# =========================================================
FROM python:3.10-slim AS final

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System libs required at runtime (no compiler)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libopenblas-dev \
    libomp-dev \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Copy and install wheels
COPY --from=builder /wheels /wheels
RUN pip install /wheels/*

# Copy project
COPY . .
COPY service_account.json /app/service_account.json


# Create persistent data directory
RUN mkdir -p /app/data

# ---------------------------------------------------------
# Pre-download Facenet model weights at build time (cached)
# ---------------------------------------------------------
RUN python - <<EOF
from facenet_pytorch import InceptionResnetV1, MTCNN
InceptionResnetV1(pretrained='vggface2')  # cached in ~/.cache
MTCNN()
EOF

EXPOSE 8000

# Production-ready Uvicorn worker setup
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
