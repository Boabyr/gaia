"""Zählt mit, was im Schuljahr passiert: Grundlage für Rückblick und Wochenziel.

Nur Summen, nie Inhalte. Ein Schuljahr beginnt am 1. September:
  daten["schuljahr"]["2026/27"]["leute"][uid][art] = menge
  daten["schuljahr"]["2026/27"]["monate"]["2026-12"][art] = menge
"""
from datetime import date

import wochenziel
from zeit import heute
from zustand import daten

# art -> Beschriftung im Rückblick
ARTEN = {
    "nachrichten": "Nachrichten",
    "lernminuten": "Lernminuten",
    "quiz": "richtige Quizantworten",
    "treffen": "Zusagen zu Lerntreffen",
    "spiele": "gespielte Runden",
    "sprueche": "gesammelte Sprüche",
    "pflege": "Mal die Katze gepflegt",
}


def schuljahr(tag: date) -> str:
    start = tag.year if tag.month >= 9 else tag.year - 1
    return f"{start}/{(start + 1) % 100:02d}"


def erfasse(uid: str, art: str, menge: int = 1) -> None:
    """Zählt mit; gespeichert wird vom Aufrufer."""
    if art not in ARTEN:
        raise KeyError(art)
    tag = heute()
    jahr = daten["schuljahr"].setdefault(schuljahr(tag), {"leute": {}, "monate": {}})
    for ziel in (jahr["leute"].setdefault(uid, {}), jahr["monate"].setdefault(tag.isoformat()[:7], {})):
        ziel[art] = ziel.get(art, 0) + menge
    wochenziel.zaehle(daten, uid, art, menge, tag)


def rueckblick(uid: str, tag: date | None = None) -> dict:
    """Eigene Zahlen, Summen aller und je Bereich die drei Fleißigsten."""
    name = schuljahr(tag or heute())
    jahr = daten["schuljahr"].get(name, {"leute": {}, "monate": {}})
    leute = jahr["leute"]
    bereiche = []
    for art, text in ARTEN.items():
        rang = sorted(((u, z[art]) for u, z in leute.items() if z.get(art)), key=lambda x: -x[1])
        bereiche.append({"art": art, "text": text, "ich": leute.get(uid, {}).get(art, 0),
                         "alle": sum(n for _, n in rang), "beste": rang[:3]})
    monate = [{"monat": m, "lernminuten": z.get("lernminuten", 0), "nachrichten": z.get("nachrichten", 0)}
              for m, z in sorted(jahr["monate"].items())]
    return {"schuljahr": name, "bereiche": bereiche, "monate": monate}
