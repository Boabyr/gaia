"""Adventkalender: Türchen aus adventkalender.json, einmal pro Tag und Person belohnt.

Fakten und Aktionen geben die Coins beim Öffnen, Quiz-Türchen erst für die richtige Antwort.
"""
import json
import os
from datetime import date

DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "adventkalender.json")


def ist_advent(tag: date) -> bool:
    return tag.month == 12 and 1 <= tag.day <= 24


def tuerchen(tag: date) -> dict | None:
    if not ist_advent(tag):
        return None
    with open(DATEI, encoding="utf-8") as f:
        return json.load(f).get(str(tag.day))


def _einmal(merker: dict, uid: str, tag: date) -> bool:
    if merker.get(uid) == tag.isoformat():
        return False
    merker[uid] = tag.isoformat()
    return True


def oeffne(daten: dict, uid: str, tag: date) -> int:
    """Coins fürs Öffnen: 0 beim zweiten Mal und bei Quiz-Türchen."""
    inhalt = tuerchen(tag)
    if inhalt is None or not _einmal(daten["advent_geoeffnet"], uid, tag) or inhalt["type"] == "quiz":
        return 0
    return inhalt["reward"]


def beantworte(daten: dict, uid: str, tag: date, antwort: str) -> tuple[str, int]:
    """("richtig" | "schon" | "falsch" | "kein_quiz", Coins)"""
    inhalt = tuerchen(tag)
    if inhalt is None or inhalt["type"] != "quiz":
        return "kein_quiz", 0
    gueltig = {a.casefold() for a in [inhalt["answer"], *inhalt.get("alternativen", [])]}
    if antwort.strip().casefold() not in gueltig:
        return "falsch", 0
    if not _einmal(daten["advent_geloest"], uid, tag):
        return "schon", 0
    return "richtig", inhalt["reward"]
