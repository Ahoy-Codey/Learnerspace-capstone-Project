# syntax=docker/dockerfile:1
#
# FIXES vs. original:
#   * ENTRYPOINT in exec form hard-coded --server.port=8501, so the process
#     could never honour Render's injected $PORT (exec form does no shell
#     expansion). Replaced with a CMD that expands ${PORT:-8501}.
#   * Removed `build-essential` (+ ~250 MB, slow builds). Every pinned package
#     ships a manylinux wheel for py3.11, so no compiler is needed.
#   * Removed `curl` – the HEALTHCHECK now uses python; Render ignores Docker
#     HEALTHCHECK anyway and uses healthCheckPath from render.yaml.
#   * Added PYTHONUNBUFFERED / PYTHONDONTWRITEBYTECODE so logs stream to the
#     Render dashboard and the image stays smaller.
#   * Combined with the new .dockerignore, `COPY . .` no longer bakes .env,
#     .git, venvs or local data into the image.

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    MEMORY_BANK_PATH=/app/data/memory_bank.json

WORKDIR /app

# Install dependencies first so this layer is cached between code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Now copy the application code (filtered by .dockerignore).
COPY . .

# Writable data dir (becomes the Render disk mount point when enabled).
RUN mkdir -p /app/data

# Documentation only – Render detects the port the process actually binds.
EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import os,urllib.request,sys; sys.exit(0 if urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('PORT','8501')}/_stcore/health\", timeout=4).status==200 else 1)"

# Shell form so ${PORT} is expanded. Render sets PORT (default 10000);
# locally it falls back to 8501.
CMD ["sh", "-c", "exec streamlit run app.py --server.port=${PORT:-8501} --server.address=0.0.0.0"]
