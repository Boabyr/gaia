# Das Lehrerzimmer (Web-App) bauen
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# yt-dlp braucht für YouTube eine JavaScript-Laufzeit
FROM denoland/deno:bin-2.9.10 AS deno

FROM python:3.14-slim

WORKDIR /app

# ffmpeg spielt die Musik ab und bringt libopus mit, tini räumt verwaiste Prozesse von yt-dlp weg
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg tini \
    && rm -rf /var/lib/apt/lists/*
COPY --from=deno /deno /usr/local/bin/deno

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# Bewusst ohne feste Version und nach dem Code: YouTube ändert ständig etwas, so holt jeder Neubau
# mit geändertem Code die neueste. Im Betrieb aktualisiert der Bot sie täglich selbst.
RUN pip install --no-cache-dir -U "yt-dlp[default]"

# Nicht unter /app: Wer den Quellordner dorthin einhängt, würde die gebaute Web-App verdecken
COPY --from=web /web/dist /opt/lehrerzimmer
ENV WEB_STATIC=/opt/lehrerzimmer
EXPOSE 8083

# Datenbank und Lebenszeichen. Hier ein Volume einhängen, sonst sind die Daten
# nach jedem Neubau des Containers weg.
ENV DATEN_ORDNER=/data
VOLUME /data

HEALTHCHECK --interval=60s --timeout=10s --start-period=90s --retries=3 \
    CMD ["python", "healthcheck.py"]

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["python", "-u", "main.py"]
