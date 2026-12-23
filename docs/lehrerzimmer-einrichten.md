# Lehrerzimmer einrichten

Der Webserver des Lehrerzimmers läuft im Bot mit. Er startet nur, wenn `DISCORD_CLIENT_ID` und
`DISCORD_CLIENT_SECRET` gesetzt sind; ohne sie laufen alle Befehle wie gewohnt.
`gaia.example.at` steht hier für deine eigene Adresse.

## Zwei Eingänge

- **In Discord** (Activity): Solange Discord die App nicht verifiziert hat, dürfen sie nur Mitglieder
  des Entwicklerteams und eingeladene Tester öffnen, und nur auf Servern mit weniger als 25 Mitgliedern
  ([Discord: Verified and Unverified Activities](https://support-dev.discord.com/hc/en-us/articles/26576097154199-What-are-Verified-and-Unverified-Activities)).
- **Im Browser**: Mit gesetzter `WEB_URL` melden sich alle Mitglieder des Servers mit ihrem
  Discord-Konto an. Diese Grenzen gelten dort nicht.

Mit `WEB_URL` zeigt `/lehrerzimmer` beide Knöpfe.

## 1. Adresse

`gaia.example.at` muss per HTTPS auf Port 8083 des Bots zeigen. Mit dem Nginx Proxy Manager:
DNS-Eintrag auf den Server, dann ein Proxy Host auf `http://gaia:8083` mit Zertifikat und „Force SSL“.
Der Container muss im selben Docker-Netz wie der Proxy Manager liegen. Port 8083 nicht veröffentlichen.

## 2. Entwicklerportal

Unter <https://discord.com/developers/applications> die App von Gaia öffnen:

1. **OAuth2:** Client-ID kopieren, Client-Secret erzeugen. Unter „Redirects“ zwei Adressen eintragen:
   `https://127.0.0.1` (Platzhalter für die Activity) und `https://gaia.example.at/`
   (für den Browser, mit Schrägstrich am Ende).
2. **Activities → Settings:** Activities einschalten.
3. **Activities → URL Mappings:** Prefix `/`, Target `gaia.example.at` (ohne `https://`).

## 3. Umgebungsvariablen

```bash
DISCORD_CLIENT_ID=…
DISCORD_CLIENT_SECRET=…          # gehört nie ins Repo
WEB_URL=https://gaia.example.at
```

Danach den Container neu anlegen. Ein bloßer Neustart liest die Variablen nicht neu ein.

## 4. Prüfen

- Im Protokoll steht „Lehrerzimmer: Webserver läuft auf Port 8083“.
- `https://gaia.example.at/api/konfig` nennt die Client-ID und `"browser": true`.
- `https://gaia.example.at/api/stand` antwortet mit 401.
- `/lehrerzimmer` in Discord: „Im Browser“ führt nach der Anmeldung in den Heute-Bereich.

## Entwickeln

`cd web && npm ci && npm run dev` startet die Oberfläche auf Port 5173 und reicht `/api` an den Bot
auf Port 8083 weiter.
