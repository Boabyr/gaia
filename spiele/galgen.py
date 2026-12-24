"""Galgenmännchen: gemeinsam ein Wort erraten, aus der Liste oder von einer Person gestellt."""
import json
import os
import re

from fehler import GehtNicht
from spiele.grundlage import Spiel

BUCHSTABEN = "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜß"
FEHLER_MAX = 9
EIGENES = re.compile(r"[A-ZÄÖÜß][A-ZÄÖÜß \-]{1,28}[A-ZÄÖÜß]")
DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "woerter.json")


def woerter() -> dict:
    """{Fach: [[Wort, Hinweis], ...]}"""
    with open(DATEI, encoding="utf-8") as f:
        return json.load(f)


def gross(text) -> str:
    """Großschreibung ohne ß zu SS zu machen."""
    return "".join(c if c == "ß" else c.upper() for c in str(text or "").strip())


class Galgen(Spiel):
    KUERZEL, NAME = "galgen", "Galgenmännchen"
    MIN, MAX = 1, 8

    def starte(self, jetzt):
        eigenes = " ".join(gross(self.optionen.get("wort")).split())
        self.steller: str | None = None
        if eigenes:
            if len(self.leute) < 2:
                raise GehtNicht("Für ein eigenes Wort braucht es jemanden, der rät.")
            if not EIGENES.fullmatch(eigenes):
                raise GehtNicht("Das Wort darf nur aus 3 bis 30 Buchstaben bestehen.")
            self.steller = self.optionen["steller"]
            self.wort, self.fach = eigenes, "Eigenes Wort"
            self.hinweis = " ".join(str(self.optionen.get("hinweis") or "").split())[:80]
        else:
            alle = woerter()
            self.fach = self.optionen.get("fach") if self.optionen.get("fach") in alle \
                else self.zufall.choice(list(alle))
            wort, self.hinweis = self.zufall.choice(alle[self.fach])
            self.wort = gross(wort)
        self.geraten: list[str] = []
        self.fehlversuche: list[str] = []     # Buchstaben und ganze Wörter

    def geloest(self) -> bool:
        return all(c in self.geraten or c in " -" for c in self.wort)

    def zug(self, uid, d, jetzt):
        if self.fertig:
            raise GehtNicht("Dieses Wort ist schon fertig.")
        if uid == self.steller or uid not in self.leute:
            raise GehtNicht("Du kennst das Wort, du darfst nicht raten.")
        tipp = gross(d.get("tipp"))[:40]
        if len(tipp) == 1:
            if tipp not in BUCHSTABEN or tipp in self.geraten:
                raise GehtNicht("Dieser Buchstabe ist schon weg.")
            self.geraten.append(tipp)
            richtig = tipp in self.wort
        else:
            if len(tipp) < 3 or tipp in self.fehlversuche:
                raise GehtNicht("Das wurde schon versucht." if tipp in self.fehlversuche else "Rate ein ganzes Wort.")
            richtig = tipp == self.wort
            if richtig:
                self.geraten += [c for c in set(self.wort) - set(self.geraten) if c in BUCHSTABEN]
        self.merke(f"{{{uid}}} rät {tipp}: {'stimmt' if richtig else 'leider nein'}.")
        if not richtig:
            self.fehlversuche.append(tipp)
        if self.geloest():
            self.sieger = [u for u in self.leute if u != self.steller]
        elif len(self.fehlversuche) >= FEHLER_MAX:
            self.sieger = [self.steller] if self.steller else []

    def entferne(self, uid, jetzt):
        super().entferne(uid, jetzt)
        if not self.fertig and [u for u in self.leute if u != self.steller] == []:
            self.sieger = []

    def sicht(self, uid, jetzt):
        zeigen = self.fertig or uid == self.steller
        return {**super().sicht(uid, jetzt), "fach": self.fach, "hinweis": self.hinweis,
                "steller": self.steller, "max": FEHLER_MAX,
                "wort": [c if zeigen or c in self.geraten or c in " -" else None for c in self.wort],
                "geraten": self.geraten, "fehlversuche": self.fehlversuche}
