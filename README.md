# 🌍 Gaia

Discord-Bot für Lehrer:innen und Lehramtsstudierende, die gemeinsam lernen und sich austauschen.
Der technische Unterbau stammt vom Suffkoppbot (`Boabyr/discord-bots`).

## Was Gaia kann

Fast alle Befehle gehen mit `/` und mit `!`. `/hilfe` zeigt sie nach Bereichen.

- **XP und Level:** Nachrichten und Quiz bringen XP, dazu Ranglisten, Profil und Tagesbonus (`!daily`).
- **MoodleCoins:** Währung für Shop (`!shop`, `!buy`) und Tierarzt.
- **Quiz:** Fragen aus Chemie, Physik, Mathematik, Musik und Pädagogik (`!quiz`, `!antwort`).
- **Katze:** `!fuettern`, `!streicheln`, `!spielen`, `!arzt`, `!status`.
- **Adventkalender:** 24 Türchen (`!tuerchen`), täglich um 8 Uhr auch im Advent-Kanal.
- **Alltag:** Erinnerungen, Geburtstage, Feiertage, Abwesenheiten, Umfragen.
- **Moderation:** Verwarnungen, Stummschalten, Verbotswörter, Protokoll, Fach-Rollen per Reaktion.

XP und Coins gibt es für höchstens eine Nachricht pro Minute, Befehle zählen nicht.

## Einrichtung

Im [Discord-Entwicklerportal](https://discord.com/developers/applications) unter „Bot“ müssen
**Message Content Intent** und **Server Members Intent** eingeschaltet sein. Der Bot braucht am
Server die Rechte, Rollen zu verwalten, Nachrichten zu verwalten, Mitglieder im Timeout zu halten
und das Audit-Log zu lesen. Seine Rolle muss über allen Rollen stehen, die er vergibt.

```bash
pip install -r requirements.txt
export DISCORD_TOKEN="DEIN_TOKEN"   # oder in eine Datei .env
python main.py
```

Mit Docker (das Volume hält die Daten, ohne es sind sie nach einem Neubau weg):

```bash
docker build -t gaia .
docker run -d --name gaia --restart unless-stopped --env-file .env -v gaia-daten:/data gaia
```

### Umgebungsvariablen

Nur `DISCORD_TOKEN` ist Pflicht.

| Variable | Wofür |
|---|---|
| `SERVER_ID` | Slash-Befehle nur auf diesem Server anmelden (sonst auf allen) |
| `GREETINGS_CHANNEL_ID` | Geburtstage, Feiertage, Rückkehr aus der Abwesenheit |
| `WELCOME_CHANNEL_ID` | Begrüßung neuer Mitglieder (sonst wie `GREETINGS_CHANNEL_ID`) |
| `ADVENT_CHANNEL_ID` | tägliches Türchen |
| `MODLOG_CHANNEL_ID` | Moderationsprotokoll (sonst der Kanal `#bot-log`) |
| `STARTROLLE` | Name der Rolle für neue Mitglieder |
| `DATEN_ORDNER` | Ort der Datenbank (Standard: aktueller Ordner, im Container `/data`) |

### Rollen am Server

Der Bot legt keine Rollen an. Diese Namen erwartet er, wenn du die Funktion nutzen willst:

- Fächer (`!rollenmenue`): Chemie, Physik, Mathematik, Musik
- Shop: VIP, Event-Manager
- Orden ab Level 10, 20, 30 und 40: Bronzene Kreide, Silberne Kreide, Goldene Kreide, Goldene Tafel

Anpassen lässt sich das in `konfig.py` und `shop.py`.

### Daten aus der ersten Version

Liegen `data_moodlecoins.json` und `data_tamagotchi.json` beim ersten Start im Arbeitsordner oder im
`DATEN_ORDNER`, übernimmt Gaia Coins und Katzen einmalig in die Datenbank `gaia.db`.

## Aufbau

- `main.py`: Start, Cogs, Slash-Befehle
- `cogs/`: Discord-Seite der Funktionen
- `katze.py`, `quiz.py`, `adventkalender.py`, …: Regeln ohne Discord
- `zustand.py`, `db.py`: gemeinsamer Stand, gespeichert in SQLite
- `quizfragen.json`, `adventkalender.json`, `sprueche.py`: Inhalte

Tests: `python -m unittest`
