"""Was alle Spiele gemeinsam haben."""
import random

from fehler import GehtNicht

COMPUTER = {"pc1": "Schulwart Huber", "pc2": "Direktorin Streng", "pc3": "Praktikant Toni"}
COMPUTER_DENKT = 1.4        # Sekunden, damit man den Zug mitbekommt
ZUG_ZEIT, ZUG_ZEIT_WEG = 45, 6


def ist_computer(uid: str) -> bool:
    return uid in COMPUTER


class Spiel:
    KUERZEL = NAME = ""
    MIN, MAX = 1, 8
    MIT_COMPUTER = False

    def __init__(self, leute: list[str], jetzt: float, optionen: dict | None = None, zufall=random):
        self.leute = list(leute)
        self.optionen = optionen or {}
        self.zufall = zufall
        self.sieger: list[str] | None = None    # None, solange gespielt wird
        self.verlauf: list[str] = []            # Texte mit {uid} als Platzhalter für Namen
        self.starte(jetzt)

    def starte(self, jetzt: float) -> None:
        raise NotImplementedError

    @property
    def fertig(self) -> bool:
        return self.sieger is not None

    def merke(self, text: str) -> None:
        self.verlauf = [*self.verlauf[-5:], text]

    def takt(self, jetzt: float, weg: set[str]) -> None:
        """Alles, was ohne Zug passiert: Computer, abgelaufene Zeit."""

    def entferne(self, uid: str, jetzt: float) -> None:
        """Jemand geht mitten im Spiel."""
        self.leute.remove(uid)

    def sicht(self, uid: str, jetzt: float) -> dict:
        return {"leute": self.leute, "sieger": self.sieger, "verlauf": self.verlauf}


class RundenSpiel(Spiel):
    """Reihum: self.dran ist die Stelle in self.leute, self.seit der Beginn des Zugs."""
    dran = 0
    seit = 0.0

    @property
    def am_zug(self) -> str:
        return self.leute[self.dran]

    def pruefe_zug(self, uid: str) -> None:
        if self.fertig:
            raise GehtNicht("Dieses Spiel ist schon vorbei.")
        if uid != self.am_zug:
            raise GehtNicht("Du bist gerade nicht dran.")

    def denkzeit(self) -> float:
        return COMPUTER_DENKT

    def takt(self, jetzt: float, weg: set[str]) -> None:
        if self.fertig:
            return
        uid = self.am_zug
        frist = self.denkzeit() if ist_computer(uid) else ZUG_ZEIT_WEG if uid in weg else ZUG_ZEIT
        if jetzt - self.seit >= frist:
            self.computerzug(uid, jetzt)
            self.seit = jetzt

    def computerzug(self, uid: str, jetzt: float) -> None:
        raise NotImplementedError

    def ersetze(self, alt: str, neu: str) -> None:
        """Ein Computer übernimmt den Platz, das Spiel läuft weiter."""
        self.leute[self.leute.index(alt)] = neu

    def sicht(self, uid: str, jetzt: float) -> dict:
        return {**super().sicht(uid, jetzt), "dran": None if self.fertig else self.am_zug,
                "rest": max(0, round(ZUG_ZEIT - (jetzt - self.seit)))}
