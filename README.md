# 🌍 Gaia

Discord-Bot für Lehrer:innen und Lehramtsstudierende, die gemeinsam lernen und sich austauschen.
Der technische Unterbau stammt vom Suffkoppbot (`Boabyr/discord-bots`).

## Was Gaia kann

Fast alle Befehle gehen mit `/` und mit `!`. `/hilfe` zeigt sie nach Bereichen.

- **Lehrerzimmer (`/lehrerzimmer`):** Oberfläche in Discord für fast alles, was unten steht, dazu
  Spiele, Schuljahresrückblick und die Katze am Fensterbrett.
- **Spiele im Lehrerzimmer:** Letzte Stunde (Kartenspiel nach Art von UNO, auch gegen Computer),
  Schnapsen zu zweit, Dreierschnapsen und Bauernschnapsen (Doppeldeutsche mit Schulmotiven, Computer
  füllen leere Plätze), Galgenmännchen, Stadt, Land, Fluss, Käsekästchen (auch gegen Computer) und Kopfrechnen.
- **Gemeinsam lernen:** Lerntreffen mit Zusagen (`!treffen`), Fokuszeit und Lernzeit im Sprachkanal
  (`!lernen`), ein gemeinsames Wochenziel (`!wochenziel`).
- **Musik (`!musik`):** Stücke von YouTube im Sprachkanal, mit gemeinsamer Warteschlange, Abstimmung und
  Sammlung. Technik vom Suffkoppbot.
- **Pinnwand:** Sprüche sammeln (`!spruch`), Beiträge mit genug ⭐ kommen von selbst dazu.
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
**Message Content Intent** und **Server Members Intent** eingeschaltet sein. Den Presence Intent
braucht Gaia nicht.

Am Server braucht Gaia diese Rechte, **nicht** „Administrator“:

| Wofür | Rechte |
|---|---|
| Schreiben | Kanäle ansehen, Nachrichten senden, Nachrichten in Threads senden, Links einbetten, Dateien anhängen, Nachrichtenverlauf lesen, Reaktionen hinzufügen |
| Moderation | Nachrichten verwalten, Mitglieder im Timeout halten, Audit-Log einsehen |
| Fächer, Shop, Orden | Rollen verwalten |
| Musik | Verbinden, Sprechen |

Dieser Link lädt Gaia genau damit ein (CLIENT_ID ersetzen):
`https://discord.com/oauth2/authorize?client_id=CLIENT_ID&scope=bot+applications.commands&permissions=1374661242048`

Die Rolle von Gaia muss über allen Rollen stehen, die Gaia vergibt.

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
| `TREFFEN_CHANNEL_ID` | Lerntreffen, Umfragen, Wochenziel, Spieleinladungen (sonst wie `GREETINGS_CHANNEL_ID`) |
| `STARBOARD_CHANNEL_ID` | Kanal für die besten Beiträge; ohne ihn bleibt das aus |
| `STARBOARD_STERNE` | so viele ⭐ braucht ein Beitrag (Standard 3) |
| `LERNKANAL_IDS` | Sprachkanäle, in denen Lernzeit zählt, mit Komma getrennt (sonst alle außer dem AFK-Kanal) |
| `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET` | schalten das Lehrerzimmer ein, siehe [Anleitung](docs/lehrerzimmer-einrichten.md) |
| `WEB_URL` | öffentliche Adresse, damit das Lehrerzimmer auch im Browser geht |
| `WEB_PORT` | Port des Webservers (Standard 8083) |
| `JUKEBOX_PROXY` | HTTP-Proxy für YouTube, wenn YouTube die Adresse des Servers sperrt |
| `YTDLP_COOKIES` | Notlösung dafür: Cookie-Datei für yt-dlp |
| `STARTROLLE` | Name der Rolle für neue Mitglieder |
| `DATEN_ORDNER` | Ort der Datenbank (Standard: aktueller Ordner, im Container `/data`) |

### Rollen am Server

`/einrichten` legt fehlende Rollen an, ohne jedes Recht, und dazu `#bot-log`, falls Gaia noch keinen
Kanal fürs Moderationsprotokoll hat. Den Kanal sehen nur Besitzer, Administratoren und Gaia. Dafür
braucht Gaia einmalig „Kanäle verwalten“. Diese Rollennamen erwartet der Bot:

- Fächer (`!rollenmenue`): Chemie, Physik, Mathematik, Musik
- Shop: VIP, Event-Manager
- Orden ab Level 10, 20, 30 und 40: Bronzene Kreide, Silberne Kreide, Goldene Kreide, Goldene Tafel

Heißen sie bei euch anders, ordnet die Moderation sie im Lehrerzimmer unter „Direktion“ zu.
`/rollenscan` liest alle Rollen aus und schickt sie als Datei `rollen-scan.md`: mit Reihenfolge,
Rechten, Kanal-IDs und allem, was Gaia noch fehlt, aber ohne Namen von Mitgliedern. Dieselbe Datei
liegt nach jedem Start im `DATEN_ORDNER`.

Weitere Fächer, Orden und Artikel trägst du in `konfig.py` und `shop.py` ein.

### Musik

Braucht `ffmpeg`, `deno` und `yt-dlp`, das Docker-Image bringt alles mit. Prüfen:
`docker exec gaia sh /app/scripts/musik-selbsttest.sh`. Sperrt YouTube den Server, hilft
`JUKEBOX_PROXY` (Anleitung im Repo `discord-bots`, `docs/jukebox-heimtunnel.md`).

### Daten aus der ersten Version

Liegen `data_moodlecoins.json` und `data_tamagotchi.json` beim ersten Start im Arbeitsordner oder im
`DATEN_ORDNER`, übernimmt Gaia Coins und Katzen einmalig in die Datenbank `gaia.db`.

## Aufbau

- `main.py`: Start, Cogs, Slash-Befehle
- `cogs/`: Discord-Seite der Funktionen
- `katze.py`, `quiz.py`, `adventkalender.py`, …: Regeln ohne Discord
- `dienste.py`: was Mitglieder tun können, einmal für Befehle und Lehrerzimmer
- `webserver.py`, `cogs/lehrerzimmer.py`: Anmeldung und Schnittstelle, `web/`: die Web-App (Vite, React)
- `spiele/`: Spielregeln und Tische
- `zustand.py`, `db.py`: gemeinsamer Stand, gespeichert in SQLite
- `quizfragen.json`, `adventkalender.json`, `spiele/woerter.json`, `sprueche.py`: Inhalte

Tests: `python -m unittest`. Web-App prüfen und bauen: `cd web && npm ci && npm run build`
