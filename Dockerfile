# Das Lehrerzimmer (Web-App) bauen
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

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

CMD ["python", "-u", "main.py"]
