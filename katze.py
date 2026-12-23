"""Regeln der virtuellen Katze. Ohne Discord, damit später auch eine Web-Oberfläche sie nutzen kann.

Eine Katze je Person liegt in daten["katzen"][uid]:
  start, fuettern {tag: anzahl}, kuscheln, spielen (ISO-Zeit oder None),
  name, fell (beide optional), gesund (bool), event (str oder None), last_event_check (Tag)
Zeiten ohne Zeitzone (aus der ersten Version) gelten als UTC, so lief der Container.
"""
import random
from datetime import datetime, timedelta

from fehler import GehtNicht
from zeit import jetzt as wien_jetzt, nach_wien

MAX_FUTTER = 3
PAUSE = {"kuscheln": timedelta(hours=2), "spielen": timedelta(hours=1)}
COINS = {"fuettern": 5, "kuscheln": 3, "spielen": 4}
BONUS_EVENT = {"kuscheln": "kuscheltag", "spielen": "bonus_spielen"}
ARZT_KOSTEN = 10
FELLE = ("grau", "rot", "schwarz", "weiss", "dreifarbig")
NAME_MAX = 20

# Tägliches Los; der Rest auf 1 ist ein ganz normaler Tag.
EVENTS = [("bonus_spielen", 0.10), ("kuscheltag", 0.07), ("mürrisch", 0.05),
          ("schlaeft_frueh", 0.05), ("krank", 0.05)]
SELBSTHEILUNG = 0.02

EVENT_TEXT = {
    "bonus_spielen": "Heute ist sie besonders verspielt: doppelte Coins beim Spielen.",
    "kuscheltag": "Heute ist Kuscheltag: doppelte Coins beim Streicheln.",
    "mürrisch": "Heute ist sie mürrisch und will nicht gestreichelt werden.",
    "schlaeft_frueh": "Heute geht sie schon um 20 Uhr schlafen.",
}


def neue_katze(jetzt: datetime) -> dict:
    return {"start": jetzt.isoformat(), "fuettern": {}, "kuscheln": None, "spielen": None,
            "gesund": True, "event": None}


def hole(katzen: dict, uid: str, jetzt: datetime | None = None, zufall=lambda: random.random()) -> dict:
    """Katze der Person, legt sie bei Bedarf an und lost einmal am Tag das Ereignis aus."""
    jetzt = jetzt or wien_jetzt()
    katze = katzen.setdefault(uid, neue_katze(jetzt))
    tag = jetzt.date().isoformat()
    if katze.get("last_event_check") != tag:
        katze["last_event_check"] = tag
        # Nur der heutige Zähler wird gebraucht, sonst wächst der Eintrag endlos
        katze["fuettern"] = {t: n for t, n in katze.get("fuettern", {}).items() if t == tag}
        _tageslos(katze, zufall)
    return katze


def _tageslos(katze: dict, zufall) -> None:
    katze["event"] = None
    if not katze["gesund"]:
        if zufall() < SELBSTHEILUNG:
            katze["gesund"] = True
        return
    los = zufall()
    for name, chance in EVENTS:
        if los < chance:
            if name == "krank":
                katze["gesund"] = False
            else:
                katze["event"] = name
            return
        los -= chance


def alter(katze: dict, jetzt: datetime | None = None) -> tuple[str, int]:
    """(Lebensphase, Alter in Tagen)"""
    tage = ((jetzt or wien_jetzt()) - nach_wien(datetime.fromisoformat(katze["start"]))).days
    monate = tage // 30
    phase = ("Kitten" if monate < 2 else "Jungkatze" if monate < 6
             else "Erwachsene Katze" if monate < 12 else "Senior")
    return phase, tage


def schlaeft(katze: dict, jetzt: datetime | None = None) -> bool:
    stunde = (jetzt or wien_jetzt()).hour
    return stunde < 6 or stunde >= (20 if katze["event"] == "schlaeft_frueh" else 22)


def pflege(katze: dict, aktion: str, jetzt: datetime | None = None) -> int:
    """Führt "fuettern", "kuscheln" oder "spielen" aus und gibt die verdienten Coins zurück."""
    jetzt = jetzt or wien_jetzt()
    if schlaeft(katze, jetzt):
        raise GehtNicht("😴 Deine Katze schläft gerade. Versuch es ab 6 Uhr wieder.")
    if not katze["gesund"]:
        raise GehtNicht("🤒 Deine Katze ist krank. Geh mit `!arzt` zum Tierarzt.")

    if aktion == "fuettern":
        tag = jetzt.date().isoformat()
        if katze["fuettern"].get(tag, 0) >= MAX_FUTTER:
            raise GehtNicht("🐱 Deine Katze ist satt und will heute nichts mehr essen.")
        katze["fuettern"][tag] = katze["fuettern"].get(tag, 0) + 1
        return COINS[aktion]

    if aktion == "kuscheln" and katze["event"] == "mürrisch":
        raise GehtNicht("🐱 Deine Katze ist heute mürrisch und will nicht kuscheln.")
    pause_bis = frei_ab(katze, aktion)
    if pause_bis and jetzt < pause_bis:
        raise GehtNicht(f"🐱 Deine Katze braucht eine Pause. Ab {pause_bis:%H:%M} Uhr geht es wieder.")
    katze[aktion] = jetzt.isoformat()
    return COINS[aktion] * (2 if katze["event"] == BONUS_EVENT[aktion] else 1)


def frei_ab(katze: dict, aktion: str) -> datetime | None:
    """Ende der Pause nach dem Streicheln oder Spielen."""
    return nach_wien(datetime.fromisoformat(katze[aktion])) + PAUSE[aktion] if katze.get(aktion) else None


def anpassen(katze: dict, name: str, fell: str) -> None:
    if fell not in FELLE:
        raise GehtNicht("⚠️ Diese Fellfarbe gibt es nicht.")
    katze["name"] = " ".join(str(name or "").split())[:NAME_MAX]
    katze["fell"] = fell


def heile(katze: dict) -> None:
    katze["gesund"] = True
