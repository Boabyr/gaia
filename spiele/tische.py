"""Spieltische im Lehrerzimmer. Sie leben nur im Speicher, ein Neustart räumt sie ab.

Es gibt keinen eigenen Takt: Bei jeder Abfrage läuft alles nach, was seit der letzten fällig war.
"""
import time

from fehler import GehtNicht
from spiele.galgen import Galgen
from spiele.grundlage import COMPUTER, Spiel, ist_computer
from spiele.kaesekaestchen import Kaesekaestchen
from spiele.kopfrechnen import Kopfrechnen
from spiele.letzte_stunde import LetzteStunde
from spiele.schnapsen import Bauernschnapsen, Dreierschnapsen, Schnapsen
from spiele.stadt_land_fluss import StadtLandFluss

SPIELE: dict[str, type[Spiel]] = {s.KUERZEL: s for s in
                                  (LetzteStunde, Schnapsen, Dreierschnapsen, Bauernschnapsen, Galgen,
                                   StadtLandFluss, Kaesekaestchen, Kopfrechnen)}
WEG_NACH = 12           # Sekunden ohne Abfrage: gilt als nicht da
RAUS_NACH = 90          # und danach wird der Platz frei
OPTIONEN = ("fach", "wort", "hinweis")


class Tisch:
    def __init__(self, nr: int, art: str, uid: str, jetzt: float):
        self.nr, self.art = nr, art
        self.leute = [uid]          # die Erste ist Gastgeber:in
        self.computer = 0
        self.spiel: Spiel | None = None
        self.gesehen = {uid: jetzt}
        self.siege: dict[str, int] = {}
        self.gewertet = True
        self.eingeladen = False

    @property
    def regeln(self) -> type[Spiel]:
        return SPIELE[self.art]

    @property
    def laeuft(self) -> bool:
        return self.spiel is not None and not self.spiel.fertig

    def plaetze(self) -> list[str]:
        return self.leute + list(COMPUTER)[:self.computer]


class Tische:
    def __init__(self, nach_ende=lambda tisch: None, uhr=time.monotonic):
        """nach_ende(tisch) läuft genau einmal, wenn ein Spiel zu Ende ist."""
        self.nach_ende, self.uhr = nach_ende, uhr
        self._tische: dict[int, Tisch] = {}
        self._naechste = 1

    # ---- Platz nehmen ------------------------------------------------------------------

    def von(self, uid: str) -> Tisch | None:
        return next((t for t in self._tische.values() if uid in t.leute), None)

    def _meiner(self, uid: str) -> Tisch:
        t = self.von(uid)
        if t is None:
            raise GehtNicht("Du sitzt an keinem Tisch.")
        return t

    def _als_gastgeber(self, uid: str) -> Tisch:
        t = self._meiner(uid)
        if t.leute[0] != uid:
            raise GehtNicht("Das darf nur, wer den Tisch aufgemacht hat.")
        if t.laeuft:
            raise GehtNicht("Das Spiel läuft schon.")
        return t

    def neu(self, uid: str, art: str) -> Tisch:
        if art not in SPIELE:
            raise GehtNicht("Dieses Spiel gibt es nicht.")
        self.verlasse(uid)
        t = self._tische[self._naechste] = Tisch(self._naechste, art, uid, self.uhr())
        self._naechste += 1
        return t

    def tritt_bei(self, uid: str, nr) -> Tisch:
        t = self._tische.get(nr)
        if t is None:
            raise GehtNicht("Diesen Tisch gibt es nicht mehr.")
        if uid in t.leute:
            return t
        if len(t.leute) >= t.regeln.MAX:
            raise GehtNicht("An diesem Tisch ist kein Platz mehr.")
        self.verlasse(uid)
        t.leute.append(uid)
        t.gesehen[uid] = self.uhr()
        t.computer = min(t.computer, t.regeln.MAX - len(t.leute))
        return t

    def verlasse(self, uid: str) -> None:
        t = self.von(uid)
        if t:
            self._entferne(t, uid)

    def _entferne(self, t: Tisch, uid: str) -> None:
        t.leute.remove(uid)
        t.gesehen.pop(uid, None)
        if not t.leute:
            del self._tische[t.nr]
            return
        if t.laeuft and uid in t.spiel.leute:
            ersatz = next((pc for pc in COMPUTER if pc not in t.spiel.leute), None)
            if t.regeln.MIT_COMPUTER and ersatz:
                t.spiel.ersetze(uid, ersatz)
            elif not t.regeln.MIT_COMPUTER:
                t.spiel.entferne(uid, self.uhr())

    # ---- Spielen -----------------------------------------------------------------------

    def setze_computer(self, uid: str, anzahl) -> None:
        t = self._als_gastgeber(uid)
        if not t.regeln.MIT_COMPUTER or not isinstance(anzahl, int):
            raise GehtNicht("Bei diesem Spiel spielt kein Computer mit.")
        t.computer = max(0, min(anzahl, len(COMPUTER), t.regeln.MAX - len(t.leute)))

    def starte(self, uid: str, optionen: dict) -> None:
        t = self._als_gastgeber(uid)
        plaetze = t.plaetze()
        if len(plaetze) < t.regeln.MIN:
            raise GehtNicht(("Allein geht das nicht." if len(plaetze) == 1 else f"Hier braucht es {t.regeln.MIN} am Tisch.")
                            + " Hol jemanden dazu"
                            + (" oder nimm einen Computer." if t.regeln.MIT_COMPUTER else "."))
        t.spiel = t.regeln(plaetze, self.uhr(), {**{k: optionen.get(k) for k in OPTIONEN}, "steller": uid})
        t.gewertet = False

    def zug(self, uid: str, d: dict) -> None:
        t = self._meiner(uid)
        t.gesehen[uid] = self.uhr()
        self._lauf(t)
        if t.spiel is None:
            raise GehtNicht("Das Spiel hat noch nicht begonnen.")
        t.spiel.zug(uid, d, self.uhr())
        self._lauf(t)

    def _lauf(self, t: Tisch) -> None:
        if t.spiel is None:
            return
        jetzt = self.uhr()
        t.spiel.takt(jetzt, {u for u, wann in t.gesehen.items() if jetzt - wann > WEG_NACH})
        if t.spiel.fertig and not t.gewertet:
            t.gewertet = True
            for uid in t.spiel.sieger:
                t.siege[uid] = t.siege.get(uid, 0) + 1
            self.nach_ende(t)

    def aufraeumen(self) -> None:
        for t in list(self._tische.values()):
            self._lauf(t)
            for uid, wann in list(t.gesehen.items()):
                if self.uhr() - wann > RAUS_NACH:
                    self._entferne(t, uid)

    # ---- Ansichten ---------------------------------------------------------------------

    def liste(self) -> list[dict]:
        self.aufraeumen()
        return [{"nr": t.nr, "art": t.art, "leute": t.leute, "laeuft": t.laeuft,
                 "platz": len(t.leute) < t.regeln.MAX} for t in self._tische.values()]

    def sicht(self, uid: str) -> dict | None:
        t = self.von(uid)
        if t is None:
            return None
        t.gesehen[uid] = self.uhr()
        self._lauf(t)
        return {"nr": t.nr, "art": t.art, "gastgeber": t.leute[0], "leute": t.leute,
                "computer": t.computer, "min": t.regeln.MIN, "max": t.regeln.MAX,
                "mit_computer": t.regeln.MIT_COMPUTER, "siege": t.siege, "laeuft": t.laeuft,
                "eingeladen": t.eingeladen,
                "spiel": t.spiel.sicht(uid, self.uhr()) if t.spiel else None}


def menschen(uids) -> list[str]:
    return [u for u in uids if not ist_computer(u)]
