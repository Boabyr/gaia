"""Globaler Bot-Zustand.

Eigenes Modul, weil alle Cogs denselben Stand brauchen, aber nicht aus main.py
importieren dürfen. Beim Import passiert nichts, erst starten() legt die DB an.

Regeln: `daten` nie neu binden, nur verändern (alle Cogs halten dieselbe Referenz).
Alles in `daten` muss JSON-fähig sein, sonst scheitert speichern().
"""
import json
import logging
import os
from datetime import datetime, timedelta, timezone

from db import DB_DATEI, Datenspeicher
from katze import neue_katze
from utils import (VERLAUF_AUFBEWAHRUNG_TAGE, buche_xp, deckel_anwenden, get_level,
                   streak_zuschlag, verlauf_aufraeumen)
from zeit import heute, jetzt

# Hier liegen Datenbank, Export und Heartbeat. Im Container ein Volume.
DATEN_ORDNER = os.getenv("DATEN_ORDNER") or "."
DATEN_DATEI = os.path.join(DATEN_ORDNER, "data.json")
HEARTBEAT_DATEI = os.path.join(DATEN_ORDNER, "heartbeat")

TAGESBONUS_XP = 15

BEREICHE = {
    "user_xp": dict, "user_activity": dict, "last_seen": dict, "streaks": dict,
    "xp_log": dict, "xp_tag": dict, "xp_verlauf": dict, "xp_cooldown": dict,
    "daily_bonus": dict, "quiz_stats": dict, "coins": dict, "katzen": dict,
    "lernzeit": dict, "fokus": dict, "fokus_bonus": dict, "wochenziel": dict, "schuljahr": dict,
    "bestwerte": dict, "sprueche": list, "beitraege": dict, "treffen": lambda: {"naechste": 1, "liste": []},
    "advent_geoeffnet": dict, "advent_geloest": dict,
    "geburtstage": dict, "abwesenheiten": dict, "erinnerungen": dict,
    "verwarnungen": dict, "verbotsworte": list, "vorschlaege": list,
    "rollen": dict, "musik": dict,
}

# (uid, XP vorher, XP nachher) je Levelaufstieg, bis ihn cogs/xp.py meldet
aufstiege: list[tuple[str, int, int]] = []

daten: dict = {name: typ() for name, typ in BEREICHE.items()}
speicher: Datenspeicher | None = None


def starten(ordner: str = DATEN_ORDNER) -> None:
    """Legt den Datenspeicher an und lädt den Stand. Nur aus main.py aufrufen."""
    global speicher
    os.makedirs(ordner, exist_ok=True)
    speicher = Datenspeicher(os.path.join(ordner, DB_DATEI))
    daten.update(speicher.lade_alles())
    for name, typ in BEREICHE.items():
        daten.setdefault(name, typ())
    _uebernimm_altdaten(ordner)
    verlauf_aufraeumen(daten["xp_verlauf"],
                       (heute() - timedelta(days=VERLAUF_AUFBEWAHRUNG_TAGE)).isoformat())
    speichern()


def _uebernimm_altdaten(ordner: str) -> None:
    """Einmalig: Coins und Katzen aus den JSON-Dateien der ersten Gaia-Version."""
    if daten.get("altdaten_uebernommen"):
        return
    for datei, bereich in (("data_moodlecoins.json", "coins"), ("data_tamagotchi.json", "katzen")):
        for pfad in dict.fromkeys((os.path.join(ordner, datei), datei)):
            if not os.path.exists(pfad) or os.path.getsize(pfad) == 0:
                continue
            try:
                with open(pfad, encoding="utf-8") as f:
                    alt = json.load(f)
            except (OSError, ValueError):
                logging.exception("%s ist nicht lesbar und wird nicht übernommen", pfad)
                # Kein Merker: nach dem Reparieren der Datei klappt es beim nächsten Start
                return
            for uid, eintrag in alt.items():
                # Katzen aus der allerersten Fassung kennen weder "start" noch "gesund"
                daten[bereich].setdefault(uid, eintrag["coins"] if bereich == "coins"
                                          else {**neue_katze(jetzt()), **eintrag})
            print(f"📦 {len(alt)} Einträge aus {pfad} übernommen.")
            break
    daten["altdaten_uebernommen"] = True


def speichern() -> int:
    """Schreibt den Stand; der Datenspeicher schreibt nur Geändertes."""
    return speicher.speichere(daten)


def exportieren() -> None:
    speicher.exportiere_json(DATEN_DATEI)


def schliessen() -> None:
    speicher.schliessen()


def heartbeat_schreiben() -> None:
    """Lebenszeichen für den Docker-Healthcheck. Fehler nur loggen, nie weiterwerfen."""
    temp = HEARTBEAT_DATEI + ".tmp"
    try:
        with open(temp, "w", encoding="utf-8") as f:
            f.write(jetzt().isoformat())
        os.replace(temp, HEARTBEAT_DATEI)
    except OSError:
        logging.exception("Heartbeat konnte nicht geschrieben werden")


def add_xp(user_id: str, menge: int, quelle: str = "sonstiges") -> int:
    """Bucht XP; gibt zurück, wie viele es nach dem Tagesdeckel wirklich wurden."""
    tag = heute().isoformat()
    menge = deckel_anwenden(daten["xp_tag"], user_id, quelle, menge, tag)
    if menge <= 0:
        return 0
    vorher = daten["user_xp"].get(user_id, 0)
    daten["user_xp"][user_id] = vorher + menge
    if get_level(vorher + menge) > get_level(vorher):
        aufstiege.append((user_id, vorher, vorher + menge))
    buche_xp(daten["xp_verlauf"], user_id, tag, menge)
    speichern()
    return menge


def remove_xp(user_id: str, menge: int) -> None:
    daten["user_xp"][user_id] = max(0, daten["user_xp"].get(user_id, 0) - menge)
    speichern()


def darf_xp_bekommen(user_id: str, aktion: str) -> bool:
    """True genau einmal pro Tag, Person und Aktion."""
    log = daten["xp_log"].setdefault(user_id, {})
    if log.get(aktion) == heute().isoformat():
        return False
    log[aktion] = heute().isoformat()
    speichern()
    return True


def gesehen(user_id: str) -> None:
    daten["last_seen"][user_id] = datetime.now(timezone.utc).isoformat()


def zaehle(user_id: str, was: str) -> None:
    """Zählt "messages" oder "commands" für Profil und Aktivität."""
    eintrag = daten["user_activity"].setdefault(user_id, {})
    eintrag[was] = eintrag.get(was, 0) + 1


def tagesbonus(user_id: str) -> int:
    """Einmal pro Tag XP plus Streak-Zuschlag. 0, wenn heute schon abgeholt."""
    if daten["daily_bonus"].get(user_id) == heute().isoformat():
        return 0
    daten["daily_bonus"][user_id] = heute().isoformat()
    streak = daten["streaks"].get(user_id, {}).get("aktuell", 0)
    return add_xp(user_id, TAGESBONUS_XP + streak_zuschlag(streak), "daily")
