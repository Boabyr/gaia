"""Zentrale Zeitzonen-Hilfen: Der Container läuft in UTC, gemeint ist immer Wiener Zeit."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Vienna")


def jetzt() -> datetime:
    """Aktueller Zeitpunkt in Wiener Zeit."""
    return datetime.now(TZ)


def heute():
    """Aktuelles Datum in Wiener Zeit."""
    return jetzt().date()


def nach_wien(wert: datetime) -> datetime:
    """Rechnet ein datetime nach Wien um; naive Werte gelten als UTC."""
    if wert.tzinfo is None:
        wert = wert.replace(tzinfo=timezone.utc)
    return wert.astimezone(TZ)
