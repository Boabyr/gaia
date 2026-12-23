FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Datenbank und Lebenszeichen. Hier ein Volume einhängen, sonst sind die Daten
# nach jedem Neubau des Containers weg.
ENV DATEN_ORDNER=/data
VOLUME /data

HEALTHCHECK --interval=60s --timeout=10s --start-period=90s --retries=3 \
    CMD ["python", "healthcheck.py"]

CMD ["python", "-u", "main.py"]
