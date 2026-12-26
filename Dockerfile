FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=7860

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fontconfig \
    libgl1 \
    libglib2.0-0 \
    fonts-dejavu-core \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p data/uploads data/thumbs data/audio outputs lyrics_cache fonts \
    && touch /app/.env && chmod 666 /app/.env \
    && chmod -R 777 /app/data /app/outputs /app/lyrics_cache /app/fonts \
    && fc-cache -fv /app/fonts || true

EXPOSE 7860

CMD ["python", "server.py", "--no-browser"]
