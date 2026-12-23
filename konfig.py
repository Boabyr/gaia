"""Umgebungsvariablen und feste Konstanten.

Nur DISCORD_TOKEN ist Pflicht (geprüft in main.py). Alles andere ist optional:
Ohne Kanal-ID bleibt die jeweilige Funktion still, der Bot läuft trotzdem.
"""
import os

from dotenv import load_dotenv

load_dotenv()


def _id(name: str, standard: int | None = None) -> int | None:
    """Optionale Discord-ID. Ein unbrauchbarer Wert zählt wie ein fehlender."""
    wert = (os.getenv(name) or "").strip()
    return int(wert) if wert.isdigit() else standard


TOKEN = os.getenv("DISCORD_TOKEN")
SERVER_ID = _id("SERVER_ID")  # leer: Slash-Befehle auf allen Servern des Bots anmelden

# Der Advent-Kanal stand bisher fest im Code, darum bleibt er der Standard.
ADVENT_CHANNEL_ID = _id("ADVENT_CHANNEL_ID", 1437519122043895949)
GREETINGS_CHANNEL_ID = _id("GREETINGS_CHANNEL_ID")  # Geburtstage, Feiertage, Rückkehr
WELCOME_CHANNEL_ID = _id("WELCOME_CHANNEL_ID", GREETINGS_CHANNEL_ID)
TREFFEN_CHANNEL_ID = _id("TREFFEN_CHANNEL_ID", GREETINGS_CHANNEL_ID)  # Lerntreffen, Umfragen, Wochenziel
STARBOARD_CHANNEL_ID = _id("STARBOARD_CHANNEL_ID")  # beste Beiträge
STARBOARD_STERNE = _id("STARBOARD_STERNE", 3)
# Sprachkanäle, in denen Lernzeit zählt, mit Komma getrennt. Leer: alle außer dem AFK-Kanal.
LERNKANAL_IDS = {int(teil) for teil in (os.getenv("LERNKANAL_IDS") or "").split(",") if teil.strip().isdigit()}
MODLOG_CHANNEL_ID = _id("MODLOG_CHANNEL_ID")  # sonst der Textkanal #bot-log
ROLLEN_MESSAGE_ID_ENV = os.getenv("ROLLEN_MESSAGE_ID")

# Lehrerzimmer (Discord Activity). Der Webserver startet nur mit Client-ID und Secret.
DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET")
# Öffentliche Adresse, z. B. https://gaia.example.at. Damit geht das Lehrerzimmer auch im Browser.
WEB_URL = (os.getenv("WEB_URL") or "").strip().rstrip("/")
WEB_PORT = _id("WEB_PORT", 8083)
WEB_STATIC = os.getenv("WEB_STATIC") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "web", "dist")

# Rolle, die jedes neue Mitglied bekommt. Leer: keine.
STARTROLLE = (os.getenv("STARTROLLE") or "").strip()

# Emoji -> Rollenname für /rollenmenue. Die Rollen müssen am Server genau so heißen.
reaction_role_map = {
    "🧪": "Chemie",
    "🔭": "Physik",
    "📐": "Mathematik",
    "🎵": "Musik",
}
rollen_beschreibung = {
    "🧪": "Stoffe, Reaktionen und Versuche",
    "🔭": "von der Mechanik bis zu den Sternen",
    "📐": "Beweise, Zahlen und Figuren",
    "🎵": "Theorie, Praxis und Chor",
}

# Level -> Orden (Rolle). Fehlt die Rolle am Server, entfällt der Orden ohne Meldung.
level_rewards = {
    10: "Bronzene Kreide",
    20: "Silberne Kreide",
    30: "Goldene Kreide",
    40: "Goldene Tafel",
}
