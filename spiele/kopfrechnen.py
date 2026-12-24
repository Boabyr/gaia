"""Kopfrechnen: 60 Sekunden, alle bekommen dieselben Aufgaben, und sie werden schwerer."""
from fehler import GehtNicht
from spiele.grundlage import Spiel

DAUER, VORLAUF = 60, 3
AUFGABEN = 200


def aufgabe(nummer: int, zufall) -> tuple[str, int]:
    """(Text, Ergebnis); alle acht Aufgaben eine Stufe schwerer."""
    stufe = min(nummer // 8, 4)
    art = zufall.choice("+-×÷" if stufe else "+-")
    if art in "+-":
        a, b = zufall.randint(5, 15 * (stufe + 1)), zufall.randint(3, 12 * (stufe + 1))
        if art == "-" and b > a:
            a, b = b, a
        return f"{a} {'−' if art == '-' else '+'} {b}", a - b if art == "-" else a + b
    a, b = zufall.randint(2, 6 + 2 * stufe), zufall.randint(3, 9 + stufe)
    return (f"{a} × {b}", a * b) if art == "×" else (f"{a * b} ÷ {a}", b)


class Kopfrechnen(Spiel):
    KUERZEL, NAME = "kopfrechnen", "Kopfrechnen"
    MIN, MAX = 1, 8

    def starte(self, jetzt):
        self.aufgaben = [aufgabe(i, self.zufall) for i in range(AUFGABEN)]
        self.stelle = dict.fromkeys(self.leute, 0)
        self.punkte = dict.fromkeys(self.leute, 0)
        self.ab, self.bis = jetzt + VORLAUF, jetzt + VORLAUF + DAUER
        self.letzte: dict[str, bool] = {}

    def zug(self, uid, d, jetzt):
        if self.fertig or jetzt >= self.bis:
            raise GehtNicht("Die Zeit ist um.")
        if uid not in self.leute or jetzt < self.ab:
            raise GehtNicht("Es geht gleich los.")
        # Die Nummer schützt vor Doppelklicks: eine alte Antwort zählt nicht für die nächste Aufgabe
        if d.get("nummer") != self.stelle[uid] or self.stelle[uid] >= AUFGABEN - 1:
            return
        richtig = str(d.get("wert", "")).strip() == str(self.aufgaben[self.stelle[uid]][1])
        self.letzte[uid] = richtig
        self.punkte[uid] += richtig
        self.stelle[uid] += 1

    def takt(self, jetzt, weg):
        if not self.fertig and jetzt >= self.bis:
            beste = max((self.punkte[u] for u in self.leute), default=0)
            self.sieger = [u for u in self.leute if self.punkte[u] == beste and beste > 0]

    def sicht(self, uid, jetzt):
        laeuft = self.ab <= jetzt < self.bis and uid in self.stelle
        return {**super().sicht(uid, jetzt), "vorlauf": max(0, round(self.ab - jetzt, 1)),
                "rest": max(0, round(self.bis - max(jetzt, self.ab), 1)), "dauer": DAUER,
                "nummer": self.stelle.get(uid, 0), "richtig": self.letzte.get(uid),
                "aufgabe": self.aufgaben[self.stelle[uid]][0] if laeuft else None,
                "punkte": {u: self.punkte[u] for u in self.leute}}
