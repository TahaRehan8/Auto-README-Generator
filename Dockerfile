# ──────────────────────────────────────────────────────────────────────
# Auto ReadMe Generator — Dockerfile
# Premium Web-UI local service.
# ──────────────────────────────────────────────────────────────────────
FROM python:3.11-slim

# Install git so the container can inspect local repo metadata if needed
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory for the application
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY src/ ./src/

# Default volume mount point — users bind-mount their repo here
VOLUME ["/workspace"]

# Expose FastAPI web server port
EXPOSE 8000

# Start Uvicorn to host the premium Web UI locally
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
