"""Lernzeit: Fokus-Timer und Minuten im Lernkanal. Regeln ohne Discord.

daten["lernzeit"][uid][tag] = Minuten; daten["fokus"][uid] = {"start", "minuten", "fach"}
"""
from datetime import date, datetime, timedelta

from fehler import GehtNicht

INTERVALL = 5       # Minuten zwischen zwei Blicken in die Sprachkanäle
XP_JE_INTERVALL = 3
MIN_FOKUS, MAX_FOKUS = 5, 120
FACH_MAX = 30
KULANZ = timedelta(seconds=15)


def xp_fuer(minuten: int) -> int:
    return minuten // INTERVALL * XP_JE_INTERVALL


def buche(konten: dict, uid: str, minuten: int, tag: date) -> None:
    konto = konten.setdefault(uid, {})
    konto[tag.isoformat()] = konto.get(tag.isoformat(), 0) + minuten


def summe(konto: dict, ab: str | None = None) -> int:
    """Alle Minuten, auf Wunsch ab einem Tag (JJJJ-MM-TT)."""
    return sum(m for t, m in konto.items() if ab is None or t >= ab)


def rangliste(konten: dict, ab: str | None = None) -> list[tuple[str, int]]:
    rang = [(uid, summe(konto, ab)) for uid, konto in konten.items()]
    return sorted((r for r in rang if r[1]), key=lambda r: -r[1])


def starte(fokus: dict, uid: str, minuten: int, fach: str, jetzt: datetime) -> None:
    if uid in fokus:
        raise GehtNicht("📖 Deine Fokuszeit läuft schon.")
    if not MIN_FOKUS <= minuten <= MAX_FOKUS:
        raise GehtNicht(f"⚠️ Eine Fokuszeit dauert {MIN_FOKUS} bis {MAX_FOKUS} Minuten.")
    fokus[uid] = {"start": jetzt.isoformat(), "minuten": minuten,
                  "fach": " ".join(fach.split())[:FACH_MAX]}


def ende(eintrag: dict) -> datetime:
    return datetime.fromisoformat(eintrag["start"]) + timedelta(minutes=eintrag["minuten"])


def beende(fokus: dict, uid: str, jetzt: datetime) -> tuple[int, bool]:
    """(gelernte Minuten, ganz geschafft?)"""
    if uid not in fokus:
        raise GehtNicht("📖 Du hast gerade keine Fokuszeit laufen.")
    eintrag = fokus.pop(uid)
    # Die Uhr in der Web-App geht vielleicht ein paar Sekunden vor
    if jetzt >= ende(eintrag) - KULANZ:
        return eintrag["minuten"], True
    gelernt = max(0, int((jetzt - datetime.fromisoformat(eintrag["start"])).total_seconds() // 60))
    return gelernt, False


def abgelaufen(fokus: dict, jetzt: datetime) -> list[str]:
    return [uid for uid, eintrag in fokus.items() if ende(eintrag) <= jetzt]


def zaehlt_im_kanal(menschen: int, stumm_und_taub: bool) -> bool:
    """Allein im Kanal zählt nicht. Nur stumm zu sein ist beim Lernen in Ordnung."""
    return menschen >= 2 and not stumm_und_taub


def lesbar(minuten: int) -> str:
    stunden, rest = divmod(minuten, 60)
    return f"{stunden} h {rest} min" if stunden else f"{rest} min"
