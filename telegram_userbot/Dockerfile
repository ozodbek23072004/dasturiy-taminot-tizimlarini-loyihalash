# Telegram AI Userbot — ikki bosqichli obraz.
#
# 1-bosqich (builder): venv va kutubxonalar yig'iladi.
# 2-bosqich (runtime): faqat tayyor venv va kod qoladi — pip, kesh va
# kompilyatorlar obrazga tushmaydi.
#
#   docker build -t telegram-userbot:1.0 .
#   docker run --rm telegram-userbot:1.0 python -m app.main --check

# ── 1. builder ───────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build
COPY requirements.txt .

RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --upgrade pip \
 && /opt/venv/bin/pip install -r requirements.txt

# ── 2. runtime ───────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

LABEL org.opencontainers.image.title="Telegram AI Userbot" \
      org.opencontainers.image.description="AI javob beruvchi Telegram userbot va REST API" \
      org.opencontainers.image.version="1.0"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    DATA_DIR=/data \
    API_HOST=0.0.0.0 \
    AI_PROVIDER=openai \
    HISTORY_BACKEND=sqlite

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

# root emas: buzilish yuz bersa ham huquqlar cheklangan bo'ladi
RUN useradd --create-home --uid 1000 bot \
 && mkdir -p /data \
 && chown bot:bot /data

COPY --from=builder /opt/venv /opt/venv
COPY --chown=bot:bot app/ ./app/
COPY --chown=bot:bot demo/ ./demo/
COPY --chown=bot:bot scripts/ ./scripts/
COPY --chown=bot:bot bot.py conftest.py requirements.txt ./

USER bot
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"

CMD ["python", "-m", "app.api", "--panel"]