"""Pinnwand: gesammelte Sprüche und die besten Beiträge (Starboard)."""
import random

from fehler import GehtNicht

SPRUCH_MAX = 500
BEITRAEGE_MAX = 100     # ältere fallen von der Pinnwand, im Kanal bleiben sie


def spruch_neu(sprueche: list, uid: str, text: str, von: str, datum: str) -> int:
    """Hängt einen Spruch auf und gibt seine Nummer zurück."""
    text = str(text or "").strip()
    if not text:
        raise GehtNicht("⚠️ Der Spruch ist leer.")
    if len(text) > SPRUCH_MAX:
        raise GehtNicht(f"⚠️ Höchstens {SPRUCH_MAX} Zeichen.")
    nr = max((s["nr"] for s in sprueche), default=0) + 1
    sprueche.append({"nr": nr, "uid": uid, "text": text, "von": von, "datum": datum})
    return nr


def spruch_zufall(sprueche: list, uid: str | None = None) -> dict:
    auswahl = [s for s in sprueche if uid is None or s["uid"] == uid]
    if not auswahl:
        raise GehtNicht("📭 Hier hängt noch kein Spruch. Den ersten sammelst du mit `!spruch neu`.")
    return random.choice(auswahl)


def spruch_weg(sprueche: list, nr: int, uid: str, ist_mod: bool) -> None:
    """Löschen dürfen: wer es gesagt hat, wer es aufgehängt hat und die Moderation."""
    s = next((s for s in sprueche if s["nr"] == nr), None)
    if s is None:
        raise GehtNicht("⚠️ Diesen Spruch gibt es nicht.")
    if uid not in (s["uid"], s["von"]) and not ist_mod:
        raise GehtNicht("⛔ Diesen Spruch darfst du nicht abnehmen.")
    sprueche.remove(s)


def merke_beitrag(beitraege: dict, nachricht: str, eintrag: dict) -> None:
    beitraege[nachricht] = eintrag
    for alt in sorted(beitraege, key=int)[:-BEITRAEGE_MAX]:
        del beitraege[alt]
