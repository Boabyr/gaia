"""„Letzte Stunde“: Karten ablegen nach Fach oder Zahl. Wer nur noch eine hat, sagt es an.

Karten sind Texte: "chemie-7", "physik-frei", "biologie-tausch", "mathe-plus2", "vertretung", "test".
  frei: Freistunde, die nächste Person setzt aus     tausch: Stundentausch, Richtung dreht um
  plus2: Hausübung, zwei Karten ziehen und aussetzen  vertretung: Fach wünschen
  test: Überraschungstest, Fach wünschen, vier Karten ziehen und aussetzen
"""
from fehler import GehtNicht
from spiele.grundlage import COMPUTER_DENKT, RundenSpiel

FAECHER = ("mathe", "physik", "biologie", "chemie")
FREIE = ("vertretung", "test")
STARTKARTEN = 7


def alle_karten() -> list[str]:
    karten = [k for k in FREIE for _ in range(4)]
    for fach in FAECHER:
        karten.append(f"{fach}-0")
        karten += [f"{fach}-{w}" for w in (*range(1, 10), "frei", "tausch", "plus2")] * 2
    return karten


def wert(karte: str) -> str:
    return karte.partition("-")[2]


class LetzteStunde(RundenSpiel):
    KUERZEL, NAME = "letzte_stunde", "Letzte Stunde"
    MIN, MAX = 2, 6
    MIT_COMPUTER = True

    def starte(self, jetzt):
        self.stapel = alle_karten()
        self.zufall.shuffle(self.stapel)
        self.haende = {uid: [self.stapel.pop() for _ in range(STARTKARTEN)] for uid in self.leute}
        # Die erste Karte ist immer eine Zahl, sonst müsste jemand schon vor dem ersten Zug aussetzen
        erste = next(k for k in reversed(self.stapel) if wert(k).isdigit())
        self.stapel.remove(erste)
        self.ablage = [erste]
        self.fach = erste.partition("-")[0]
        self.richtung = 1
        self.dran = self.zufall.randrange(len(self.leute))
        self.seit = jetzt
        self.gezogen: str | None = None      # gerade gezogen und spielbar
        self.vergessen: str | None = None    # eine Karte übrig und nicht angesagt

    # ---- Regeln ------------------------------------------------------------------------

    def passt(self, karte: str) -> bool:
        return karte in FREIE or karte.startswith(self.fach + "-") \
            or (self.ablage[-1] not in FREIE and wert(karte) == wert(self.ablage[-1]))

    def spielbar(self, uid: str) -> list[str]:
        if self.fertig or uid != self.am_zug:
            return []
        if self.gezogen:
            return [self.gezogen]
        return [k for k in self.haende[uid] if self.passt(k)]

    def _ziehe(self, uid: str, anzahl: int) -> list[str]:
        neu = []
        for _ in range(anzahl):
            if not self.stapel:
                self.stapel, self.ablage = self.ablage[:-1], self.ablage[-1:]
                self.zufall.shuffle(self.stapel)
            if not self.stapel:     # alle Karten sind auf den Händen
                break
            neu.append(self.stapel.pop())
        self.haende[uid] += neu
        return neu

    def _weiter(self, jetzt: float, schritte: int = 1) -> None:
        self.dran = (self.dran + self.richtung * schritte) % len(self.leute)
        self.gezogen = None
        self.seit = jetzt

    def zug(self, uid: str, d: dict, jetzt: float) -> None:
        art = d.get("art")
        if art == "erwischt" and not self.fertig and uid in self.haende:
            if self.vergessen is None or self.vergessen == uid:
                raise GehtNicht("Da gibt es gerade nichts zu melden.")
            self._ziehe(self.vergessen, 2)
            self.merke(f"{{{uid}}} erwischt {{{self.vergessen}}} ohne Ansage: zwei Karten.")
            self.vergessen = None
            return
        if art == "ansage" and self.vergessen == uid:
            self.vergessen = None
            self.merke(f"{{{uid}}}: „Letzte Stunde!“")
            return
        self.pruefe_zug(uid)
        if art == "legen":
            self._lege(uid, d.get("karte"), d.get("fach"), bool(d.get("ansage")), jetzt)
        elif art == "ziehen":
            if self.gezogen:
                raise GehtNicht("Du hast schon gezogen.")
            self.vergessen = None
            neu = self._ziehe(uid, 1)
            self.merke(f"{{{uid}}} zieht eine Karte.")
            if neu and self.passt(neu[0]):
                self.gezogen = neu[0]
            else:
                self._weiter(jetzt)
        elif art == "behalten" and self.gezogen:
            self._weiter(jetzt)
        else:
            raise GehtNicht("Das geht gerade nicht.")

    def _lege(self, uid, karte, fach, ansage: bool, jetzt: float) -> None:
        if karte not in self.spielbar(uid):
            raise GehtNicht("Diese Karte passt gerade nicht.")
        if karte in FREIE and fach not in FAECHER:
            raise GehtNicht("Welches Fach soll drankommen?")
        self.haende[uid].remove(karte)
        self.ablage.append(karte)
        self.fach = fach if karte in FREIE else karte.partition("-")[0]
        self.vergessen = None
        rest = len(self.haende[uid])
        if rest == 0:
            self.sieger = [uid]
            self.merke(f"{{{uid}}} hat alle Karten abgelegt. Schulschluss!")
            return
        if rest == 1:
            if ansage:
                self.merke(f"{{{uid}}}: „Letzte Stunde!“")
            else:
                self.vergessen = uid
        self._wirkung(uid, karte, jetzt)

    def _wirkung(self, uid: str, karte: str, jetzt: float) -> None:
        was = karte if karte in FREIE else wert(karte)
        if was == "tausch":
            self.richtung *= -1
            self.merke(f"{{{uid}}} legt einen Stundentausch.")
        # Zu zweit wirkt der Stundentausch wie eine Freistunde
        aussetzen = was in ("frei", "plus2", "test") or (was == "tausch" and len(self.leute) == 2)
        if not aussetzen:
            self._weiter(jetzt)
            return
        opfer = self.leute[(self.dran + self.richtung) % len(self.leute)]
        ziehen = {"plus2": 2, "test": 4}.get(was, 0)
        if ziehen:
            self._ziehe(opfer, ziehen)
            grund = "Hausübung" if was == "plus2" else "Überraschungstest"
            self.merke(f"{grund} für {{{opfer}}}: {ziehen} Karten.")
        elif was == "frei":
            self.merke(f"{{{opfer}}} hat eine Freistunde.")
        self._weiter(jetzt, 2)

    # ---- Computer ----------------------------------------------------------------------

    def denkzeit(self) -> float:
        return COMPUTER_DENKT * (2 if self.vergessen else 1)

    def computerzug(self, uid, jetzt):
        """Spielt auch für Leute, die zu lange brauchen."""
        if self.vergessen and self.vergessen != uid and self.zufall.random() < 0.5:
            self.zug(uid, {"art": "erwischt"}, jetzt)
            return
        karten = self.spielbar(uid)
        if not karten:
            self.zug(uid, {"art": "ziehen"}, jetzt)
            return
        # Freie Karten aufheben, solange etwas anderes passt
        karte = min(karten, key=lambda k: (k in FREIE, k == "test", self.zufall.random()))
        zaehler = {f: sum(k.startswith(f + "-") for k in self.haende[uid]) for f in FAECHER}
        self.zug(uid, {"art": "legen", "karte": karte, "fach": max(zaehler, key=zaehler.get),
                       "ansage": self.zufall.random() < 0.85}, jetzt)

    def ersetze(self, alt, neu):
        super().ersetze(alt, neu)
        self.haende[neu] = self.haende.pop(alt)
        if self.vergessen == alt:
            self.vergessen = neu

    def sicht(self, uid, jetzt):
        return {**super().sicht(uid, jetzt), "hand": sorted(self.haende.get(uid, [])),
                "spielbar": self.spielbar(uid), "gezogen": self.gezogen if self.am_zug == uid else None,
                "karten": {u: len(h) for u, h in self.haende.items()}, "oben": self.ablage[-1],
                "fach": self.fach, "richtung": self.richtung, "vergessen": self.vergessen,
                "stapel": len(self.stapel), "gelegt": len(self.ablage)}
