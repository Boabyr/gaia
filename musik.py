"""Musik im Sprachkanal: Warteschlange, Abstimmung und Sammlung. Ohne Discord.

Vereinfacht nach spieler.py vom Suffkoppbot. Die Warteschlange liegt nur im Speicher,
die Sammlung in daten["musik"]: Video-ID -> {"titel", "von", "am", "stern"}.
"""
import itertools
import math
import random
import re
import time
from collections import deque
from urllib.parse import parse_qs, urlparse

from fehler import GehtNicht

SCHLANGE_MAX = 50
SAMMLUNG_MAX = 500
HOECHSTLAENGE = 3 * 60 * 60     # Lernmusik dauert gern länger
LAUTSTAERKEN = (0.1, 0.2, 0.4, 0.6, 0.8)
GAIA = "gaia"                   # statt einer User-ID, wenn Gaia selbst aussucht
VID = re.compile(r"[A-Za-z0-9_-]{11}")


def video_id(text) -> str:
    """Video-ID aus einem YouTube-Link (oder die ID selbst)."""
    text = str(text or "").strip().strip("<>")
    if VID.fullmatch(text):
        return text
    try:
        url = urlparse(text if "://" in text else f"https://{text}")
        host = re.sub(r"^(www|m|music)\.", "", url.hostname or "")
    except ValueError:
        host = ""
    vid = ""
    if host == "youtu.be":
        vid = url.path.strip("/").split("/")[0]
    elif host == "youtube.com":
        teile = url.path.strip("/").split("/")
        vid = teile[1] if len(teile) > 1 and teile[0] in ("shorts", "live", "embed") \
            else parse_qs(url.query).get("v", [""])[0]
    if not VID.fullmatch(vid):
        raise GehtNicht("⚠️ Das ist kein Link zu einem YouTube-Video.")
    return vid


def noetige_stimmen(menschen: int) -> int:
    return 1 if menschen <= 1 else max(2, math.ceil(menschen / 2))


def merke(sammlung: dict, vid: str, uid: str, titel: str | None, am: str) -> None:
    eintrag = sammlung.setdefault(vid, {"titel": None, "von": uid, "am": am, "stern": False})
    eintrag["titel"] = titel or eintrag["titel"]
    if len(sammlung) > SAMMLUNG_MAX:
        ohne_stern = [v for v, e in sammlung.items() if not e["stern"] and v != vid]
        if ohne_stern:
            del sammlung[min(ohne_stern, key=lambda v: sammlung[v]["am"])]


class Spieler:
    def __init__(self, uhr=time.monotonic):
        self.uhr = uhr
        self.schlange: list[dict] = []          # {"vid", "von"} in der Reihenfolge der Wünsche
        self.laedt: dict | None = None          # dessen Ton gerade geholt wird
        self.aktuell: dict | None = None        # {"vid", "von", "dauer", "start", "kennung"}
        self.pause_bei: float | None = None
        self.stufe = 2
        self.auswahl = False                    # Gaia sucht aus den Sternen aus, wenn nichts wartet
        self.stimmen: set[str] = set()
        self.hinweis: str | None = None
        self._zuletzt: deque[str] = deque(maxlen=10)
        self._dran: dict[str, int] = {}         # uid -> wann zuletzt dran, für die faire Reihenfolge
        self._zaehler = itertools.count(1)

    def dazu(self, uid: str, vid: str) -> None:
        if any(e["vid"] == vid for e in (*self.schlange, self.laedt or {"vid": None})):
            raise GehtNicht("⚠️ Dieses Stück wartet schon.")
        if len(self.schlange) >= SCHLANGE_MAX:
            raise GehtNicht("⚠️ Die Warteschlange ist voll.")
        self.schlange.append({"vid": vid, "von": uid})

    def reihenfolge(self) -> list[dict]:
        """Reihum nach Person, damit niemand den Abend allein füllt."""
        je_person: dict[str, list[dict]] = {}
        for e in self.schlange:
            je_person.setdefault(e["von"], []).append(e)
        leute = sorted(je_person, key=lambda u: self._dran.get(u, 0))      # sorted ist stabil
        return [e for runde in itertools.zip_longest(*(je_person[u] for u in leute)) for e in runde if e]

    def weg(self, uid: str, vid, darf_alles: bool) -> None:
        eintrag = next((e for e in self.schlange if e["vid"] == vid), None)
        if eintrag is None:
            raise GehtNicht("⚠️ Dieses Stück wartet nicht mehr.")
        if eintrag["von"] != uid and not darf_alles:
            raise GehtNicht("⛔ Das hat jemand anderes ausgesucht.")
        self.schlange.remove(eintrag)

    def naechstes(self, sammlung: dict) -> dict | None:
        """Nimmt das nächste Stück aus der Schlange oder sucht eines mit Stern aus."""
        if self.schlange:
            eintrag = self.reihenfolge()[0]
            self.schlange.remove(eintrag)
            self._dran[eintrag["von"]] = next(self._zaehler)
            return eintrag
        sterne = [vid for vid, e in sammlung.items() if e["stern"]] if self.auswahl else []
        neu = [vid for vid in sterne if vid not in self._zuletzt]
        return {"vid": random.choice(neu or sterne), "von": GAIA} if sterne else None

    def gescheitert(self, vid: str) -> None:
        self._zuletzt.append(vid)

    def starte(self, eintrag: dict, dauer: float) -> int:
        self.beende()
        kennung = next(self._zaehler)
        self.aktuell = {**eintrag, "dauer": dauer, "start": self.uhr(), "kennung": kennung}
        self._zuletzt.append(eintrag["vid"])
        return kennung

    def beende(self) -> None:
        self.aktuell, self.pause_bei = None, None
        self.stimmen.clear()

    def position(self) -> float:
        return self.pause_bei if self.pause_bei is not None else self.uhr() - self.aktuell["start"]

    def pausiere(self) -> None:
        self.pause_bei = self.position()

    def setze_fort(self) -> None:
        self.aktuell["start"], self.pause_bei = self.uhr() - self.pause_bei, None

    def stimme(self, uid: str, menschen: set[str], darf_alles: bool) -> bool:
        """Will das nächste Stück. True, wenn dieses jetzt endet."""
        self.stimmen.add(uid)
        return darf_alles or uid == self.aktuell["von"] or self.genug_stimmen(menschen)

    def genug_stimmen(self, menschen: set[str]) -> bool:
        self.stimmen &= menschen        # wer gegangen ist, zählt nicht mehr
        return bool(self.stimmen) and len(self.stimmen) >= noetige_stimmen(len(menschen))
