"""Gemeinsames Ziel von Montag bis Sonntag. Wer beigetragen hat, bekommt am Ende etwas ab.

daten["wochenziel"] = {"woche": Montag, "art", "leute": {uid: menge}, "geschafft": bool,
                       "offen": [text, [uid]] oder None}   # noch nicht ausgezahlte Belohnung
"""
import random
from datetime import date, timedelta

XP = 25
COINS = 10

ZIELE = {
    "lernminuten": {"ziel": 600, "text": "Zusammen 600 Minuten lernen"},
    "quiz": {"ziel": 30, "text": "Zusammen 30 Quizfragen richtig beantworten"},
    "treffen": {"ziel": 6, "text": "Zusammen sechsmal zu Lerntreffen zusagen"},
    "sprueche": {"ziel": 5, "text": "Fünf Sprüche für die Pinnwand sammeln"},
    "pflege": {"ziel": 60, "text": "Die Katzen zusammen 60-mal pflegen"},
    "nachrichten": {"ziel": 200, "text": "Zusammen 200 Nachrichten schreiben"},
}


def aktuell(daten: dict, tag: date, zufall=random.choice) -> dict:
    """Ziel dieser Woche; am Montag kommt ein neues, nie zweimal dasselbe hintereinander."""
    montag = (tag - timedelta(days=tag.weekday())).isoformat()
    w = daten["wochenziel"]
    if w.get("woche") != montag:
        art = zufall([a for a in ZIELE if a != w.get("art")])
        # "offen" bleibt stehen: am Sonntag um 23:59 geschafft zählt auch
        w.update(woche=montag, art=art, leute={}, geschafft=False)
    return w


def stand(daten: dict, tag: date) -> dict:
    w = aktuell(daten, tag)
    ziel = ZIELE[w["art"]]
    return {"text": ziel["text"], "ziel": ziel["ziel"], "ist": sum(w["leute"].values()),
            "leute": dict(w["leute"]), "geschafft": w["geschafft"],
            "tage": 7 - tag.weekday(), "xp": XP, "coins": COINS}


def zaehle(daten: dict, uid: str, art: str, menge: int, tag: date) -> None:
    w = aktuell(daten, tag)
    if w["art"] != art or w["geschafft"]:
        return
    w["leute"][uid] = w["leute"].get(uid, 0) + menge
    if sum(w["leute"].values()) >= ZIELE[art]["ziel"]:
        w["geschafft"] = True
        w["offen"] = [ZIELE[art]["text"], list(w["leute"])]


def zu_belohnen(daten: dict) -> tuple[str, list[str]]:
    """(Ziel, alle mit Beitrag), genau einmal je geschafftem Ziel; sonst ("", [])."""
    offen = daten["wochenziel"].get("offen")
    daten["wochenziel"]["offen"] = None
    return tuple(offen) if offen else ("", [])
