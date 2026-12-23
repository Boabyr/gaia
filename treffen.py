"""Lerntreffen mit Zusagen. Regeln ohne Discord.

daten["treffen"] = {"naechste": nr, "liste": [{nr, titel, beginn (ISO), ort, von,
                    antworten {uid: ja|vielleicht|nein}, gezaehlt, erinnert, kanal, nachricht}]}
"gezaehlt": wessen Zusage schon in die Statistik ging.
"""
from datetime import datetime, timedelta

from fehler import GehtNicht
from zeit import nach_wien

ANTWORTEN = ("ja", "vielleicht", "nein")
ERINNERN_VORHER = timedelta(minutes=60)
BLEIBT_SICHTBAR = timedelta(hours=2)
MAX_OFFEN = 5
MAX_VORAUS = timedelta(days=365)
TITEL_MAX, ORT_MAX = 80, 60


def _text(wert, hoechstens: int) -> str:
    return " ".join(str(wert or "").split())[:hoechstens]


def finde(speicher: dict, nr: int) -> dict:
    for t in speicher["liste"]:
        if t["nr"] == nr:
            return t
    raise GehtNicht("⚠️ Dieses Lerntreffen gibt es nicht mehr.")


def beginn(t: dict) -> datetime:
    return nach_wien(datetime.fromisoformat(t["beginn"]))


def setze_an(speicher: dict, uid: str, titel: str, wann: datetime | None, ort: str, jetzt: datetime) -> dict:
    titel = _text(titel, TITEL_MAX)
    if not titel:
        raise GehtNicht("⚠️ Worum geht es beim Treffen? Bitte gib einen Titel an.")
    if wann is None:
        raise GehtNicht("⚠️ Datum oder Uhrzeit verstehe ich nicht. Beispiel: `15.01.` und `18:00`.")
    if wann <= jetzt:
        raise GehtNicht("⚠️ Dieser Zeitpunkt ist schon vorbei.")
    if wann > jetzt + MAX_VORAUS:
        raise GehtNicht("⚠️ Bitte höchstens ein Jahr im Voraus.")
    if sum(t["von"] == uid for t in kommende(speicher, jetzt)) >= MAX_OFFEN:
        raise GehtNicht(f"⚠️ Du hast schon {MAX_OFFEN} Treffen angesetzt.")
    t = {"nr": speicher["naechste"], "titel": titel, "beginn": wann.isoformat(),
         "ort": _text(ort, ORT_MAX), "von": uid, "antworten": {uid: "ja"}, "gezaehlt": [uid],
         "erinnert": False, "kanal": None, "nachricht": None}
    speicher["naechste"] += 1
    speicher["liste"].append(t)
    return t


def kommende(speicher: dict, jetzt: datetime) -> list[dict]:
    return sorted((t for t in speicher["liste"] if beginn(t) + BLEIBT_SICHTBAR > jetzt), key=beginn)


def antworte(speicher: dict, nr: int, uid: str, antwort: str, jetzt: datetime) -> bool:
    """True, wenn sich etwas geändert hat."""
    if antwort not in ANTWORTEN:
        raise GehtNicht("⚠️ Möglich sind ja, vielleicht und nein.")
    t = finde(speicher, nr)
    if beginn(t) + BLEIBT_SICHTBAR <= jetzt:
        raise GehtNicht("⚠️ Dieses Lerntreffen ist schon vorbei.")
    neu = t["antworten"].get(uid) != antwort
    t["antworten"][uid] = antwort
    return neu


def streiche(speicher: dict, nr: int, uid: str, ist_mod: bool) -> dict:
    t = finde(speicher, nr)
    if t["von"] != uid and not ist_mod:
        raise GehtNicht("⛔ Absagen kann nur, wer das Treffen angesetzt hat, oder die Moderation.")
    speicher["liste"].remove(t)
    return t


def zu_erinnern(speicher: dict, jetzt: datetime) -> list[dict]:
    """Treffen, die in der nächsten Stunde beginnen; jedes genau einmal."""
    faellig = [t for t in speicher["liste"]
               if not t["erinnert"] and jetzt < beginn(t) <= jetzt + ERINNERN_VORHER]
    for t in faellig:
        t["erinnert"] = True
    return faellig


def aufraeumen(speicher: dict, jetzt: datetime) -> bool:
    bleibt = [t for t in speicher["liste"] if beginn(t) + timedelta(days=1) > jetzt]
    weg = len(bleibt) < len(speicher["liste"])
    speicher["liste"][:] = bleibt
    return weg


def wer(t: dict, antwort: str) -> list[str]:
    return [uid for uid, a in t["antworten"].items() if a == antwort]
