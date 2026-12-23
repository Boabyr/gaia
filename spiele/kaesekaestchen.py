"""Käsekästchen auf Karopapier: Wer den letzten Strich setzt, bekommt das Kästchen und zieht weiter.

Striche heißen "h-zeile-spalte" (waagrecht) und "v-zeile-spalte" (senkrecht).
"""
from fehler import GehtNicht
from spiele.grundlage import RundenSpiel

SEITE = 5


def alle_striche() -> list[str]:
    return ([f"h-{z}-{s}" for z in range(SEITE + 1) for s in range(SEITE)]
            + [f"v-{z}-{s}" for z in range(SEITE) for s in range(SEITE + 1)])


def raender(z: int, s: int) -> tuple[str, ...]:
    return f"h-{z}-{s}", f"h-{z + 1}-{s}", f"v-{z}-{s}", f"v-{z}-{s + 1}"


KAESTCHEN = {f"{z}-{s}": raender(z, s) for z in range(SEITE) for s in range(SEITE)}


class Kaesekaestchen(RundenSpiel):
    KUERZEL, NAME = "kaesekaestchen", "Käsekästchen"
    MIN, MAX = 2, 4
    MIT_COMPUTER = True

    def starte(self, jetzt):
        self.striche: dict[str, str] = {}
        self.felder: dict[str, str] = {}
        self.letzter: str | None = None
        self.dran = self.zufall.randrange(len(self.leute))
        self.seit = jetzt

    def _offen(self, feld: str) -> int:
        return sum(r not in self.striche for r in KAESTCHEN[feld])

    def zug(self, uid, d, jetzt):
        self.pruefe_zug(uid)
        strich = d.get("strich")
        if strich not in self.frei():
            raise GehtNicht("Dieser Strich geht nicht.")
        self.striche[strich] = uid
        self.letzter, self.seit = strich, jetzt
        neu = [f for f, r in KAESTCHEN.items() if strich in r and self._offen(f) == 0]
        self.felder.update(dict.fromkeys(neu, uid))
        if len(self.felder) == len(KAESTCHEN):
            punkte = self.punkte()
            self.sieger = [u for u in self.leute if punkte[u] == max(punkte.values())]
        elif not neu:
            self.dran = (self.dran + 1) % len(self.leute)

    def frei(self) -> list[str]:
        return [s for s in alle_striche() if s not in self.striche]

    def punkte(self) -> dict[str, int]:
        return {u: sum(b == u for b in self.felder.values()) for u in self.leute}

    def computerzug(self, uid, jetzt):
        def bewertung(strich):
            offen = [self._offen(f) for f, r in KAESTCHEN.items() if strich in r]
            # 0: macht ein Kästchen zu, 1: harmlos, 2: schenkt der nächsten Person eines
            return (0 if 1 in offen else 2 if 2 in offen else 1), self.zufall.random()
        self.zug(uid, {"strich": min(self.frei(), key=bewertung)}, jetzt)

    def ersetze(self, alt, neu):
        super().ersetze(alt, neu)
        for d in (self.striche, self.felder):
            for k, u in d.items():
                if u == alt:
                    d[k] = neu

    def sicht(self, uid, jetzt):
        return {**super().sicht(uid, jetzt), "seite": SEITE, "striche": self.striche,
                "felder": self.felder, "letzter": self.letzter, "punkte": self.punkte()}
