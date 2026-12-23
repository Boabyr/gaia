"""Stadt, Land, Fluss mit zwei Spalten für Lehrer:innen. Über strittige Antworten stimmt die Runde ab."""
from fehler import GehtNicht
from spiele.grundlage import Spiel

SPALTEN = ("Stadt", "Land", "Fluss", "Tier", "Schulsache", "Ausrede fürs Zuspätkommen")
BUCHSTABEN = "ABDEFGHIKLMNOPRSTUVWZ"
RUNDEN = 3
SCHREIBZEIT, NACHFRIST, WERTUNGSZEIT = 100, 4, 90
ANTWORT_MAX = 40
UMLAUTE = str.maketrans("ÄÖÜ", "AOU")


def beginnt_mit(antwort: str, buchstabe: str) -> bool:
    return antwort.upper().translate(UMLAUTE).startswith(buchstabe)


class StadtLandFluss(Spiel):
    KUERZEL, NAME = "stadt_land_fluss", "Stadt, Land, Fluss"
    MIN, MAX = 2, 8

    def starte(self, jetzt):
        self.buchstaben = self.zufall.sample(BUCHSTABEN, RUNDEN)
        self.runde = 0
        self.punkte = dict.fromkeys(self.leute, 0)
        self._neue_runde(jetzt)

    def _neue_runde(self, jetzt):
        self.runde += 1
        self.phase, self.bis = "schreiben", jetzt + SCHREIBZEIT
        self.gestoppt: str | None = None
        self.antworten = {u: [""] * len(SPALTEN) for u in self.leute}
        self.einspruch: dict[tuple[str, int], set[str]] = {}    # (wessen, Spalte) -> wer
        self.bereit: set[str] = set()

    @property
    def buchstabe(self) -> str:
        return self.buchstaben[self.runde - 1]

    def zug(self, uid, d, jetzt):
        if self.fertig or uid not in self.leute:
            raise GehtNicht("Du spielst gerade nicht mit.")
        art = d.get("art")
        if art in ("schreiben", "stopp") and self.phase == "schreiben":
            liste = d.get("antworten")
            if isinstance(liste, list) and len(liste) == len(SPALTEN):
                self.antworten[uid] = [" ".join(str(a or "").split())[:ANTWORT_MAX] for a in liste]
            if art == "stopp":
                if not all(self.antworten[uid]):
                    raise GehtNicht("Stopp geht erst, wenn alle Spalten ausgefüllt sind.")
                if self.gestoppt is None:
                    self.gestoppt, self.bis = uid, min(self.bis, jetzt + NACHFRIST)
        elif art == "einspruch" and self.phase == "werten":
            wer, spalte = d.get("wer"), d.get("spalte")
            if wer == uid or wer not in self.antworten or spalte not in range(len(SPALTEN)):
                raise GehtNicht("Gegen diese Antwort geht kein Einspruch.")
            self.einspruch.setdefault((wer, spalte), set()).symmetric_difference_update({uid})
            self.bereit.clear()     # neue Lage, alle schauen noch einmal hin
        elif art == "bereit" and self.phase == "werten":
            self.bereit.add(uid)
        elif art != "schreiben":    # ein verspäteter Entwurf ist kein Fehler
            raise GehtNicht("Das geht gerade nicht.")

    def takt(self, jetzt, weg):
        if self.fertig:
            return
        if self.phase == "schreiben" and jetzt >= self.bis:
            self.phase, self.bis = "werten", jetzt + WERTUNGSZEIT
        elif self.phase == "werten" and (jetzt >= self.bis or set(self.leute) - weg <= self.bereit):
            for uid, zeile in self.wertung().items():
                self.punkte[uid] = self.punkte.get(uid, 0) + sum(zeile)
            if self.runde < RUNDEN:
                self._neue_runde(jetzt)
            else:
                beste = max(self.punkte[u] for u in self.leute)
                self.sieger = [u for u in self.leute if self.punkte[u] == beste and beste > 0]

    def gueltig(self, uid: str, spalte: int) -> bool:
        antwort = self.antworten[uid][spalte]
        if not antwort or not beginnt_mit(antwort, self.buchstabe):
            return False
        return len(self.einspruch.get((uid, spalte), ())) * 2 <= len(self.leute) - 1

    def wertung(self) -> dict[str, list[int]]:
        """Einzige Antwort 20, eigene Idee 10, doppelt 5, ungültig 0."""
        ergebnis = {u: [0] * len(SPALTEN) for u in self.leute}
        for s in range(len(SPALTEN)):
            gueltig = {u: self.antworten[u][s].casefold() for u in self.leute if self.gueltig(u, s)}
            for uid, antwort in gueltig.items():
                gleiche = list(gueltig.values()).count(antwort)
                ergebnis[uid][s] = 20 if len(gueltig) == 1 else 5 if gleiche > 1 else 10
        return ergebnis

    def entferne(self, uid, jetzt):
        super().entferne(uid, jetzt)
        self.bereit.discard(uid)
        if len(self.leute) < 2 and not self.fertig:
            self.sieger = []

    def sicht(self, uid, jetzt):
        werten = self.phase == "werten" or self.fertig
        antworten = {u: self.antworten[u] for u in self.leute if werten or u == uid}
        return {**super().sicht(uid, jetzt), "spalten": SPALTEN, "runde": self.runde, "runden": RUNDEN,
                "buchstabe": self.buchstabe, "phase": self.phase, "rest": max(0, round(self.bis - jetzt)),
                "gestoppt": self.gestoppt, "antworten": antworten, "punkte": self.punkte,
                "bereit": sorted(self.bereit),
                "wertung": self.wertung() if werten else {},
                "einspruch": [[wer, s, sorted(leute)] for (wer, s), leute in self.einspruch.items() if leute]}
