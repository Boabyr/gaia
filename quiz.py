"""Quiz mit Fragen aus den Fächern. Je Kanal ist höchstens eine Frage offen.

In quizfragen.json steht die richtige Antwort immer an erster Stelle, gemischt wird hier.
"""
import json
import os
import random

from fehler import GehtNicht

DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quizfragen.json")

# kanal_id -> {"antworten": [...], "richtig": nummer, "versucht": {uid}}
_offen: dict = {}


def fragen() -> dict:
    with open(DATEI, encoding="utf-8") as f:
        return json.load(f)


def kategorien() -> list[str]:
    return list(fragen())


def neue_frage(kanal_id, kategorie: str | None = None) -> dict:
    alle = fragen()
    if kategorie:
        name = next((k for k in alle if k.casefold() == kategorie.strip().casefold()), None)
        if name is None:
            raise GehtNicht(f"⚠️ Dieses Fach kenne ich nicht. Es gibt: {', '.join(alle)}.")
    else:
        name = random.choice(list(alle))
    frage = random.choice(alle[name])
    antworten = random.sample(frage["antworten"], len(frage["antworten"]))
    _offen[kanal_id] = {"antworten": antworten, "versucht": set(),
                        "richtig": antworten.index(frage["antworten"][0]) + 1}
    return {"fach": name, "frage": frage["frage"], "antworten": antworten}


def stelle_frage(kanal_id, kategorie: str | None = None) -> str:
    """Neue Frage als Text für den Chat."""
    f = neue_frage(kanal_id, kategorie)
    liste = "\n".join(f"{i}. {a}" for i, a in enumerate(f["antworten"], 1))
    return f"🧠 **{f['fach']}:** {f['frage']}\n{liste}\n_Antworte mit `!antwort <Nummer>`. Jede Person hat einen Versuch._"


def loesung(kanal_id) -> int | None:
    """Richtige Nummer der offenen Frage und Frage schließen (fürs Lehrerzimmer nach dem Versuch)."""
    offen = _offen.pop(kanal_id, None)
    return offen["richtig"] if offen else None


def ist_auswahl(kanal_id, eingabe: str) -> bool:
    """True, wenn hier eine Frage offen ist und die Eingabe eine ihrer Nummern ist."""
    offen = _offen.get(kanal_id)
    return bool(offen) and eingabe.isdecimal() and 1 <= int(eingabe) <= len(offen["antworten"])


def antworte(kanal_id, uid: str, nummer: int) -> str:
    """"richtig", "falsch" oder "schon" (diese Person hat ihren Versuch verbraucht)."""
    offen = _offen.get(kanal_id)
    if offen is None:
        raise GehtNicht("⚠️ Diese Frage ist nicht mehr offen.")
    if uid in offen["versucht"]:
        return "schon"
    offen["versucht"].add(uid)
    if nummer != offen["richtig"]:
        return "falsch"
    del _offen[kanal_id]
    return "richtig"
