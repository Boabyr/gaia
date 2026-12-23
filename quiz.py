"""Quiz mit Fragen aus den Fächern. Je Kanal ist höchstens eine Frage offen.

In quizfragen.json steht die richtige Antwort immer an erster Stelle, gemischt wird hier.
"""
import json
import os
import random

DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quizfragen.json")

# kanal_id -> {"antworten": [...], "richtig": nummer, "versucht": {uid}}
_offen: dict = {}


def fragen() -> dict:
    with open(DATEI, encoding="utf-8") as f:
        return json.load(f)


def kategorien() -> list[str]:
    return list(fragen())


def stelle_frage(kanal_id: int, kategorie: str | None = None) -> str:
    alle = fragen()
    if kategorie:
        name = next((k for k in alle if k.casefold() == kategorie.strip().casefold()), None)
        if name is None:
            return f"⚠️ Diese Kategorie kenne ich nicht. Es gibt: {', '.join(alle)}."
    else:
        name = random.choice(list(alle))
    frage = random.choice(alle[name])
    antworten = random.sample(frage["antworten"], len(frage["antworten"]))
    _offen[kanal_id] = {"antworten": antworten, "versucht": set(),
                        "richtig": antworten.index(frage["antworten"][0]) + 1}
    liste = "\n".join(f"{i}. {a}" for i, a in enumerate(antworten, 1))
    return f"🧠 **{name}:** {frage['frage']}\n{liste}\n_Antworte mit `!antwort <Nummer>`. Jede Person hat einen Versuch._"


def ist_auswahl(kanal_id: int, eingabe: str) -> bool:
    """True, wenn hier eine Frage offen ist und die Eingabe eine ihrer Nummern ist."""
    offen = _offen.get(kanal_id)
    return bool(offen) and eingabe.isdecimal() and 1 <= int(eingabe) <= len(offen["antworten"])


def antworte(kanal_id: int, uid: str, nummer: int) -> str:
    """"richtig", "falsch" oder "schon" (diese Person hat ihren Versuch verbraucht)."""
    offen = _offen[kanal_id]
    if uid in offen["versucht"]:
        return "schon"
    offen["versucht"].add(uid)
    if nummer != offen["richtig"]:
        return "falsch"
    del _offen[kanal_id]
    return "richtig"
