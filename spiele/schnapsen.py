"""Schnapsen zu zweit, Dreierschnapsen und Bauernschnapsen mit Doppeldeutschen.

Karten sind Texte: "eichel-A" (Ass), "laub-X" (Zehner), "herz-K" (König), "schelle-O" (Ober), "eichel-U" (Unter).
Gerechnet wird mit Plätzen (Stellen in self.leute), damit ein Computer jederzeit jemanden ersetzen kann.
Ein Spiel ist ein ganzes Bummerl: Es werden so viele Blätter gespielt, bis jemand das Ziel erreicht.
Wer 66 Augen hat, gewinnt das Blatt sofort, „Genug“ sagen muss niemand.
"""
from typing import NamedTuple

from fehler import GehtNicht
from spiele.grundlage import COMPUTER_DENKT, RundenSpiel, ist_computer

FARBEN = {"eichel": "Eichel", "laub": "Laub", "herz": "Herz", "schelle": "Schelle"}
WERT = {"U": 2, "O": 3, "K": 4, "X": 10, "A": 11}
RANG, RANG_ZEHNERGANG = "UOKXA", "AUOKX"
GENUG = 66
PAUSE = 12          # Sekunden Abrechnung, wenn nicht alle auf „Weiter“ tippen
KONTRA = ("", "Kontra", "Rekontra", "Subkontra")


class Ansage(NamedTuple):
    name: str
    wert: int
    wer: str            # vorhand, eigene (Vorhand und Partner), gegner, fremde (alle außer Vorhand), alle
    trumpf: bool
    ziel: str           # normal, nichts (kein Stich), alles (jeder Stich), schnell (66 in den ersten Stichen)
    erklaert: str


ANSAGEN = {
    "normal": Ansage("Normales Spiel", 1, "vorhand", True, "normal", "66 Augen, ein bis drei Punkte"),
    "bettler": Ansage("Bettler", 4, "alle", False, "nichts", "kein einziger Stich, ohne Trumpf"),
    "schnapser": Ansage("Schnapser", 6, "eigene", True, "schnell", "die ersten {n} Stiche und 66 Augen"),
    "gang": Ansage("Gang", 9, "alle", False, "alles", "alle Stiche, ohne Trumpf"),
    "zehnergang": Ansage("Zehnergang", 10, "alle", False, "alles", "alle Stiche, der Zehner ist hoch, das Ass nieder"),
    "kontraschnapser": Ansage("Kontraschnapser", 12, "gegner", True, "schnell", "Schnapser gegen die Vorhand"),
    "bauernschnapser": Ansage("Bauernschnapser", 12, "eigene", True, "alles", "alle Stiche mit Trumpf"),
    "farbengang": Ansage("Farbengang", 18, "fremde", False, "alles", "alle fünf Karten einer Farbe"),
    "kontrabauernschnapser": Ansage("Kontrabauernschnapser", 24, "gegner", True, "alles", "Bauernschnapser gegen die Vorhand"),
    "herrenschnapser": Ansage("Herrenschnapser", 24, "vorhand", True, "alles", "alle fünf Trümpfe"),
}


def farbe(karte: str) -> str:
    return karte.partition("-")[0]


def bild(karte: str) -> str:
    return karte.partition("-")[2]


def augen(karte: str) -> int:
    return WERT[bild(karte)]


def alle_karten() -> list[str]:
    return [f"{f}-{b}" for f in FARBEN for b in WERT]


class Schnapsrunde(RundenSpiel):
    """Alles, was die drei Arten gemeinsam haben. Eine Art muss nur austeilen und werten."""
    MIT_COMPUTER = True
    ZIEL = 24
    SCHNELL = 3         # so viele Stiche hat ein Schnapser

    def starte(self, jetzt):
        self.punkte = [0] * len(self.leute)
        self.geber = self.zufall.randrange(len(self.leute))
        self._neues_blatt(jetzt)

    # ---- Austeilen ---------------------------------------------------------------------

    def _neues_blatt(self, jetzt: float) -> None:
        n = len(self.leute)
        self.geber = (self.geber + 1) % n
        self.vorhand = self.dran = self.spieler = (self.geber + 1) % n
        self.seit = jetzt
        self.stapel = alle_karten()
        self.zufall.shuffle(self.stapel)
        self.stich: list[tuple[int, str]] = []
        self.letzter: dict | None = None        # der vorige Stich, bleibt zum Anschauen liegen
        self.gefallen: list[str] = []
        self.augen, self.stiche = [0] * n, [0] * n
        self.trumpf: str | None = None
        self.ansage = "normal"
        self.kontra = 0
        self.paar: str | None = None            # angesagt, König oder Ober muss jetzt fallen
        self.bereit: set[int] = set()
        self.ergebnis: dict | None = None
        self.teile_aus()

    def teile_aus(self) -> None:
        raise NotImplementedError

    # ---- Wer mit wem -------------------------------------------------------------------

    def partei(self, platz: int) -> set[int]:
        """Alle, die in diesem Blatt mit diesem Platz zusammenspielen."""
        return {platz} if platz == self.spieler else set(range(len(self.leute))) - {self.spieler}

    def spielen_mit(self) -> list[int]:
        return list(range(len(self.leute)))

    def _summe(self, liste: list[int], platz: int) -> int:
        return sum(liste[p] for p in self.partei(platz))

    # ---- Stiche ------------------------------------------------------------------------

    @property
    def rang(self) -> str:
        return RANG_ZEHNERGANG if self.ansage == "zehnergang" else RANG

    def sticht(self, neu: str, alt: str) -> bool:
        if farbe(neu) == farbe(alt):
            return self.rang.index(bild(neu)) > self.rang.index(bild(alt))
        return farbe(neu) == self.trumpf

    def fuehrt(self) -> tuple[int, str]:
        beste = self.stich[0]
        for platz, karte in self.stich[1:]:
            if self.sticht(karte, beste[1]):
                beste = platz, karte
        return beste

    def streng(self) -> bool:
        """Farb- und Stichzwang."""
        return True

    def erlaubt(self, platz: int) -> list[str]:
        hand = self.haende[platz]
        if not self.stich:
            return [k for k in hand if farbe(k) == self.paar and bild(k) in "OK"] if self.paar else list(hand)
        if not self.streng():
            return list(hand)
        beste = self.fuehrt()[1]
        for f in (farbe(self.stich[0][1]), self.trumpf):
            gleiche = [k for k in hand if farbe(k) == f]
            if gleiche:
                return [k for k in gleiche if self.sticht(k, beste)] or gleiche
        return list(hand)

    def spielbar(self, uid: str) -> list[str]:
        return self.erlaubt(self.dran) if self.phase == "spiel" and not self.fertig and uid == self.am_zug else []

    def paare(self, platz: int) -> list[str]:
        """Farben mit König und Ober, die gerade angesagt werden dürfen."""
        art = ANSAGEN[self.ansage]
        if self.stich or self.paar or not self.trumpf or art.ziel not in ("normal", "schnell") \
                or (art.ziel == "schnell" and platz != self.spieler):
            return []
        hand = self.haende[platz]
        return [f for f in FARBEN if f"{f}-K" in hand and f"{f}-O" in hand]

    def _lege(self, karte: str, jetzt: float) -> None:
        platz = self.dran
        if karte not in self.haende[platz]:
            raise GehtNicht("Diese Karte hast du nicht.")
        if karte not in self.erlaubt(platz):
            raise GehtNicht("Von deinem Paar muss jetzt König oder Ober fallen." if self.paar
                            else "Diese Karte darfst du gerade nicht legen: Farbe bekennen, stechen, wenn es geht.")
        self.haende[platz].remove(karte)
        self.paar = None
        self.stich.append((platz, karte))
        self.gefallen.append(karte)
        self.seit = jetzt
        reihe = self.spielen_mit()
        if len(self.stich) < len(reihe):
            self.dran = reihe[(reihe.index(platz) + 1) % len(reihe)]
            return
        sieger = self.fuehrt()[0]
        self.augen[sieger] += sum(augen(k) for _, k in self.stich)
        self.stiche[sieger] += 1
        self.letzter = {"karten": self.stich, "sieger": sieger}
        self.stich = []
        self.dran = sieger
        self._pruefe_ende(jetzt)
        if self.phase == "spiel":
            self.nach_stich(sieger)

    def nach_stich(self, sieger: int) -> None:
        """Nur zu zweit: nachziehen."""

    def _sage_paar(self, f: str, jetzt: float) -> None:
        if f not in self.paare(self.dran):
            raise GehtNicht("Dieses Paar kannst du gerade nicht ansagen.")
        wert = 40 if f == self.trumpf else 20
        self.augen[self.dran] += wert
        self.paar = f
        self.seit = jetzt
        self.merke(f"{{{self.am_zug}}} sagt {wert} in {FARBEN[f]} an.")
        self._pruefe_ende(jetzt)

    # ---- Ende des Blatts ---------------------------------------------------------------

    def _pruefe_ende(self, jetzt: float) -> None:
        s, ziel = self.spieler, ANSAGEN[self.ansage].ziel
        leer = not any(self.haende[p] for p in self.spielen_mit())
        fremd = sum(self.stiche) - self.stiche[s]
        geschafft = None
        if ziel == "nichts":
            geschafft = False if self.stiche[s] else True if leer else None
        elif ziel == "alles":
            geschafft = False if fremd else True if leer else None
        elif ziel == "schnell":
            if fremd:
                geschafft = False
            elif self.stiche[s] and self.augen[s] >= GENUG:
                geschafft = True
            elif self.stiche[s] >= self.SCHNELL:
                geschafft = False
        else:
            self._pruefe_normal(leer, jetzt)
            return
        if geschafft is not None:
            sieger = self.partei(s) if geschafft else set(range(len(self.leute))) - self.partei(s)
            self._schluss(sieger, ANSAGEN[self.ansage].wert, f"{ANSAGEN[self.ansage].name} {'geschafft' if geschafft else 'verloren'}", jetzt)

    def _pruefe_normal(self, leer: bool, jetzt: float) -> None:
        for platz in range(len(self.leute)):
            if self._summe(self.stiche, platz) and self._summe(self.augen, platz) >= GENUG:
                sieger = self.partei(platz)
                self._schluss(sieger, self.blattwert(platz), f"{self._summe(self.augen, platz)} Augen", jetzt)
                return
        if leer:
            self.ohne_genug(jetzt)

    def ohne_genug(self, jetzt: float) -> None:
        self._schluss(self.partei(self.letzter["sieger"]), 1, "Letzter Stich", jetzt)

    def blattwert(self, sieger: int) -> int:
        gegner = next(p for p in range(len(self.leute)) if p not in self.partei(sieger))
        if not self._summe(self.stiche, gegner):
            return 3
        return 1 if self._summe(self.augen, gegner) >= 33 else 2

    def zuschlag(self) -> int:
        return 0

    def _schluss(self, sieger: set[int], wert: int, grund: str, jetzt: float) -> None:
        wert = (wert + self.zuschlag()) * 2 ** self.kontra
        for p in sieger:
            self.punkte[p] += wert
        namen = " und ".join(f"{{{self.leute[p]}}}" for p in sorted(sieger))
        mehr = f" mit {KONTRA[self.kontra]}" if self.kontra else ""
        self.ergebnis = {"grund": grund + mehr, "wert": wert, "sieger": [self.leute[p] for p in sorted(sieger)]}
        self.merke(f"{grund}{mehr}: {wert} {'Punkt' if wert == 1 else 'Punkte'} für {namen}.")
        self.phase, self.seit = "abrechnung", jetzt
        beste = max(self.punkte)
        if beste >= self.ZIEL:
            self.sieger = [u for u, p in zip(self.leute, self.punkte) if p == beste]
            if any(p == 0 for p in self.punkte):
                self.merke("Schneider! Da hat jemand gar keinen Punkt gemacht.")

    # ---- Züge --------------------------------------------------------------------------

    def moeglich(self, platz: int) -> list[dict]:
        """Alles, was man außer Kartenlegen gerade tun darf. Die Web-App macht daraus Knöpfe."""
        if self.phase != "spiel" or platz != self.dran:
            return []
        return [{"art": "paar", "farbe": f, "text": f"{40 if f == self.trumpf else 20} in {FARBEN[f]} ansagen"}
                for f in self.paare(platz)]

    def zug(self, uid: str, d: dict, jetzt: float) -> None:
        art = d.get("art")
        if art == "weiter" and self.phase == "abrechnung" and not self.fertig and uid in self.leute:
            self.bereit.add(self.leute.index(uid))
            return
        if self.phase == "abrechnung" and not self.fertig:
            raise GehtNicht("Gleich kommt das nächste Blatt.")
        self.pruefe_zug(uid)
        if art == "legen" and self.phase == "spiel":
            self._lege(str(d.get("karte")), jetzt)
        elif art == "paar" and self.phase == "spiel":
            self._sage_paar(str(d.get("farbe")), jetzt)
        else:
            self.sonderzug(art, d, jetzt)

    def sonderzug(self, art, d: dict, jetzt: float) -> None:
        raise GehtNicht("Das geht gerade nicht.")

    def takt(self, jetzt: float, weg: set[str]) -> None:
        if self.phase != "abrechnung":
            super().takt(jetzt, weg)
        elif not self.fertig:
            warten = [p for p, u in enumerate(self.leute) if not ist_computer(u) and u not in weg and p not in self.bereit]
            if jetzt - self.seit >= PAUSE or (not warten and jetzt - self.seit >= COMPUTER_DENKT * 2):
                self._neues_blatt(jetzt)

    # ---- Computer ----------------------------------------------------------------------

    def _sicher(self, hand: list[str], rang: str = RANG) -> list[str]:
        """Karten, über denen in ihrer Farbe nichts mehr draußen ist."""
        return [k for k in hand if all(f"{farbe(k)}-{b}" in hand or f"{farbe(k)}-{b}" in self.gefallen
                                       for b in rang[rang.index(bild(k)) + 1:])]

    def _billig(self, karte: str):
        return farbe(karte) == self.trumpf, augen(karte), self.zufall.random()

    def _waehle_karte(self, platz: int) -> str:
        karten = self.erlaubt(platz)
        ziel = ANSAGEN[self.ansage].ziel
        if ziel == "nichts":
            if platz != self.spieler or not self.stich:
                return min(karten, key=lambda k: self.rang.index(bild(k)))
            drunter = [k for k in karten if not self.sticht(k, self.fuehrt()[1])]
            return max(drunter or karten, key=lambda k: self.rang.index(bild(k)))
        if not self.stich:
            if not self.streng():
                return min(karten, key=self._billig)
            sicher = self._sicher(karten, self.rang)
            # Erst die hohen Trümpfe, dann was sonst sicher geht, sonst etwas Kleines
            return max(sicher, key=lambda k: (farbe(k) == self.trumpf, augen(k))) if sicher else min(karten, key=self._billig)
        wer, beste = self.fuehrt()
        stechen = [k for k in karten if self.sticht(k, beste)]
        letzter = len(self.stich) == len(self.spielen_mit()) - 1
        if wer in self.partei(platz) and (letzter or beste in self._sicher([beste])):
            rest = [k for k in karten if k not in stechen]
            return max(rest or karten, key=lambda k: (farbe(k) != self.trumpf, augen(k)))
        lohnt = [k for k in stechen if self.streng() or farbe(k) != self.trumpf or sum(augen(x) for _, x in self.stich) >= 10]
        if lohnt:
            if letzter:     # so viele Augen wie möglich heimbringen, aber Trümpfe sparen
                return max(lohnt, key=lambda k: (farbe(k) != self.trumpf, augen(k) if farbe(k) != self.trumpf else -augen(k)))
            return max(lohnt, key=lambda k: self.rang.index(bild(k)))
        return min(karten, key=self._billig)

    def computerzug(self, uid, jetzt):
        paare = self.paare(self.dran)
        if paare:
            self.zug(uid, {"art": "paar", "farbe": self.trumpf if self.trumpf in paare else paare[0]}, jetzt)
        else:
            self.zug(uid, {"art": "legen", "karte": self._waehle_karte(self.dran)}, jetzt)

    # ---- Ansicht -----------------------------------------------------------------------

    def _sortiert(self, hand: list[str]) -> list[str]:
        reihe = list(FARBEN)
        return sorted(hand, key=lambda k: (farbe(k) != self.trumpf, reihe.index(farbe(k)), -RANG.index(bild(k))))

    def sichtbare_hand(self, platz: int) -> list[str]:
        return self._sortiert(self.haende[platz])

    def sicht(self, uid, jetzt):
        platz = self.leute.index(uid) if uid in self.leute else None
        name = lambda p: None if p is None else self.leute[p]
        nach_name = lambda liste: dict(zip(self.leute, liste))
        art = ANSAGEN[self.ansage]
        return {**super().sicht(uid, jetzt),
                "dran": None if self.fertig or self.phase == "abrechnung" else self.am_zug,
                "phase": self.phase, "trumpf": self.trumpf, "ziel": self.ZIEL,
                "hand": self.sichtbare_hand(platz) if platz is not None else [],
                "spielbar": self.spielbar(uid),
                "moeglich": self.moeglich(platz) if platz is not None and not self.fertig else [],
                "stich": [[name(p), k] for p, k in self.stich],
                "letzter": self.letzter and {"karten": [[name(p), k] for p, k in self.letzter["karten"]],
                                             "sieger": name(self.letzter["sieger"])},
                "karten": nach_name(len(h) for h in self.haende), "stiche": nach_name(self.stiche),
                "augen": self._summe(self.augen, platz) if platz is not None else None,
                "punkte": nach_name(self.punkte), "geber": name(self.geber), "spieler": None, "ansage": art.name,
                "kontra": KONTRA[self.kontra], "ergebnis": self.ergebnis, "talon": 0, "offen": None,
                "zugedreht": None, "partner": None, "setzt_aus": None,
                "bereit": [name(p) for p in sorted(self.bereit)]}


class Schnapsen(Schnapsrunde):
    KUERZEL, NAME = "schnapsen", "Schnapsen"
    MIN = MAX = 2
    ZIEL = 7

    def teile_aus(self):
        self.haende = [[self.stapel.pop() for _ in range(5)] for _ in self.leute]
        self.offen: str | None = self.stapel.pop()      # liegt unter dem Talon
        self.trumpf = farbe(self.offen)
        self.zu: int | None = None                      # wer zugedreht hat
        self.zu_stand = (0, 0)                          # Augen und Stiche der anderen Seite in diesem Moment
        self.phase = "spiel"

    def streng(self):
        return self.zu is not None or self.offen is None

    def nach_stich(self, sieger):
        if self.streng():
            return
        self.haende[sieger].append(self.stapel.pop())
        if self.stapel:
            self.haende[1 - sieger].append(self.stapel.pop())
        else:
            self.haende[1 - sieger].append(self.offen)
            self.offen = None

    def _strafe(self) -> int:
        """Zugedreht und nicht geschafft."""
        return 2 if self.zu_stand[1] else 3

    def blattwert(self, sieger):
        if self.zu is None:
            return super().blattwert(sieger)
        if sieger != self.zu:
            return self._strafe()
        augen_, stiche = self.zu_stand
        return 3 if not stiche else 1 if augen_ >= 33 else 2

    def ohne_genug(self, jetzt):
        if self.zu is None:
            super().ohne_genug(jetzt)
        else:
            self._schluss({1 - self.zu}, self._strafe(), "Zugedreht und nicht geschafft", jetzt)

    def moeglich(self, platz):
        liste = super().moeglich(platz)
        if platz == self.dran and self.phase == "spiel" and not self.stich and not self.paar and not self.streng():
            if f"{self.trumpf}-U" in self.haende[platz]:
                liste.append({"art": "tauschen", "text": "Trumpf-Unter tauschen"})
            liste.append({"art": "zudrehen", "text": "Zudrehen"})
        return liste

    def sonderzug(self, art, d, jetzt):
        if art not in [m["art"] for m in self.moeglich(self.dran)]:
            raise GehtNicht("Das geht gerade nicht.")
        self.seit = jetzt
        if art == "tauschen":
            hand, unter = self.haende[self.dran], f"{self.trumpf}-U"
            hand[hand.index(unter)], self.offen = self.offen, unter
            self.merke(f"{{{self.am_zug}}} tauscht den Trumpf-Unter.")
        else:
            anderer = 1 - self.dran
            self.zu, self.zu_stand = self.dran, (self.augen[anderer], self.stiche[anderer])
            self.merke(f"{{{self.am_zug}}} dreht zu.")

    def computerzug(self, uid, jetzt):
        arten = [m["art"] for m in self.moeglich(self.dran)]
        hand = self.haende[self.dran]
        if "tauschen" in arten:
            self.zug(uid, {"art": "tauschen"}, jetzt)
            return
        if "zudrehen" in arten and not self.paare(self.dran):
            sicher = self._sicher(hand)
            truempfe = [k for k in sicher if farbe(k) == self.trumpf]
            if len(truempfe) >= 2 and self.augen[self.dran] + sum(augen(k) + 5 for k in sicher) >= GENUG:
                self.zug(uid, {"art": "zudrehen"}, jetzt)
                return
        super().computerzug(uid, jetzt)

    def sicht(self, uid, jetzt):
        return {**super().sicht(uid, jetzt), "talon": len(self.stapel) + (self.offen is not None),
                "offen": self.offen if self.zu is None else None,
                "zugedreht": None if self.zu is None else self.leute[self.zu]}


class MitAnsagen(Schnapsrunde):
    """Vorhand wählt nach drei Karten den Trumpf, danach wird gereizt."""
    KARTEN = 5
    TALON = 0

    def teile_aus(self):
        self.haende = [[self.stapel.pop() for _ in range(self.KARTEN)] for _ in self.leute]
        self.gebote: dict[int, str] = {}
        self.passt = 0                  # wie viele nacheinander gepasst haben
        self.ohne_talon = False
        self.phase = "trumpf"

    def sichtbare_hand(self, platz):
        return self._sortiert(self.haende[platz][:3] if self.phase == "trumpf" else self.haende[platz])

    # ---- Reizen ------------------------------------------------------------------------

    def _seite(self, platz: int) -> str:
        """vorhand, partner oder gegner"""
        return "vorhand" if platz == self.vorhand else "gegner"

    def _reihung(self, platz: int) -> int:
        return (platz - self.vorhand) % len(self.leute)

    def darf_ansagen(self, platz: int) -> list[str]:
        seite, hand = self._seite(platz), self.haende[platz]
        farben = [sum(farbe(k) == f for k in hand) for f in FARBEN]
        jetzt = (ANSAGEN[self.ansage].wert, -self._reihung(self.spieler))
        erlaubt = {"vorhand": ("vorhand", "eigene", "alle"), "partner": ("eigene", "fremde", "alle"),
                   "gegner": ("gegner", "fremde", "alle")}[seite]
        liste = []
        for kurz, a in ANSAGEN.items():
            if kurz == "normal" or a.wer not in erlaubt or (a.wert, -self._reihung(platz)) <= jetzt:
                continue
            if kurz == "farbengang" and 5 not in farben:
                continue
            if kurz == "herrenschnapser" and sum(farbe(k) == self.trumpf for k in hand) < 5:
                continue
            liste.append(kurz)
        return liste

    def darf_kontra(self, platz: int) -> bool:
        """Kontra bis zum Ende des ersten Stichs, Rekontra bis zum zweiten, Subkontra bis zum dritten."""
        gegner = platz not in self.partei(self.spieler)
        return self.phase == "spiel" and self.kontra < 3 and sum(self.stiche) <= self.kontra \
            and gegner == (self.kontra % 2 == 0) and platz in self.spielen_mit()

    def moeglich(self, platz):
        liste = super().moeglich(platz)
        if self.darf_kontra(platz):
            liste.append({"art": "kontra", "text": f"{KONTRA[self.kontra + 1]}!"})
        if platz != self.dran:
            return liste
        if self.phase == "trumpf":
            return [{"art": "trumpf", "farbe": f, "text": n} for f, n in FARBEN.items()] \
                + [{"art": "trumpf", "farbe": "", "text": "Aufschlagen"}]
        if self.phase == "ansage":
            erste = platz == self.vorhand and not self.gebote
            return [{"art": "ansage", "was": "", "text": "Normal spielen" if erste else "Passe"}] + [
                {"art": "ansage", "was": k, "text": f"{ANSAGEN[k].name} ({ANSAGEN[k].wert})",
                 "erklaert": ANSAGEN[k].erklaert.format(n=self.SCHNELL)} for k in self.darf_ansagen(platz)]
        if self.phase == "talon" and len(self.haende[platz]) == self.KARTEN:
            return [{"art": "talon", "text": "Talon nehmen"}, {"art": "ohne", "text": "Ohne Talon spielen (+1)"}]
        return liste

    def zug(self, uid, d, jetzt):
        if d.get("art") == "kontra":        # auch wenn man nicht dran ist
            if uid not in self.leute or not self.darf_kontra(self.leute.index(uid)):
                raise GehtNicht("Dafür ist es zu spät.")
            self.kontra += 1
            self.merke(f"{{{uid}}}: „{KONTRA[self.kontra]}!“")
            return
        super().zug(uid, d, jetzt)

    def sonderzug(self, art, d, jetzt):
        if art == "trumpf" and self.phase == "trumpf":
            self._waehle_trumpf(d.get("farbe"))
        elif art == "ansage" and self.phase == "ansage":
            self._reize(d.get("was"))
        elif art in ("talon", "ohne", "druecken") and self.phase == "talon":
            self._talon(art, d.get("karten"))
        else:
            raise GehtNicht("Das geht gerade nicht.")
        self.seit = jetzt

    def _waehle_trumpf(self, f) -> None:
        if f == "":
            karte = self.haende[self.dran][3]
            self.trumpf = farbe(karte)
            self.merke(f"{{{self.am_zug}}} schlägt auf: {FARBEN[self.trumpf]} ist Trumpf.")
        elif f in FARBEN:
            self.trumpf = f
            self.merke(f"{{{self.am_zug}}} wählt {FARBEN[f]} als Trumpf.")
        else:
            raise GehtNicht("Welche Farbe soll Trumpf sein?")
        self.phase = "ansage"

    def _reize(self, was) -> None:
        platz = self.dran
        if was in self.darf_ansagen(platz):
            self.ansage, self.spieler, self.passt = was, platz, 0
            self.gebote[platz] = ANSAGEN[was].name
            self.merke(f"{{{self.am_zug}}} sagt {ANSAGEN[was].name} an.")
        elif not was:
            erste = platz == self.vorhand and not self.gebote
            self.gebote[platz] = "spielt normal" if erste else "passt"
            self.passt += not erste
        else:
            raise GehtNicht("Das kannst du gerade nicht ansagen.")
        self.dran = (platz + 1) % len(self.leute)
        if self.passt >= len(self.leute) - 1:
            self._gereizt()

    def _gereizt(self) -> None:
        self.dran = self.spieler
        if self.TALON:
            self.phase = "talon"
        else:
            self._los()

    def _talon(self, art, karten) -> None:
        raise GehtNicht("Das geht gerade nicht.")

    def _los(self) -> None:
        if not ANSAGEN[self.ansage].trumpf:
            self.trumpf = None
            self.dran = self.spieler
        else:
            self.dran = self.vorhand
        self.phase = "spiel"

    def zuschlag(self):
        return int(self.ohne_talon)

    # ---- Computer ----------------------------------------------------------------------

    def _gebot(self, platz: int) -> str:
        hand, darf = self.haende[platz], self.darf_ansagen(platz)
        bilder = [bild(k) for k in hand]
        sicher = self._sicher(hand)
        truempfe = [k for k in sicher if farbe(k) == self.trumpf]
        fehlt = len(hand) - len(sicher)
        spielraum = 1 if self.TALON else 0          # mit dem Talon lassen sich schwache Karten loswerden
        nieder = "A" not in bilder and "X" not in bilder and bilder.count("K") <= 1
        for kurz, gut in (
                ("herrenschnapser", True), ("farbengang", True),
                ("bauernschnapser", len(truempfe) >= 3 and fehlt <= spielraum),
                ("kontrabauernschnapser", len(truempfe) >= 3 and not fehlt),
                ("kontraschnapser", len(truempfe) >= 3 and len(sicher) >= self.SCHNELL + 1),
                ("gang", fehlt <= spielraum),
                ("schnapser", len(truempfe) >= 2 and len(sicher) >= self.SCHNELL),
                ("bettler", nieder and sum(WERT[b] for b in bilder) <= len(hand) * 3 - 1)):
            if gut and kurz in darf:
                return kurz
        return ""

    def computerzug(self, uid, jetzt):
        platz, hand = self.dran, self.haende[self.dran]
        if self.phase == "trumpf":
            staerke = {f: sum(augen(k) + 6 for k in hand[:3] if farbe(k) == f) for f in FARBEN}
            beste = max(staerke, key=staerke.get)
            self.zug(uid, {"art": "trumpf", "farbe": beste if staerke[beste] > 12 else ""}, jetzt)
        elif self.phase == "ansage":
            self.zug(uid, {"art": "ansage", "was": self._gebot(platz)}, jetzt)
        elif self.phase == "talon" and len(hand) == self.KARTEN:
            self.zug(uid, {"art": "talon"}, jetzt)
        elif self.phase == "talon":
            self.zug(uid, {"art": "druecken", "karten": self._druecke(hand)}, jetzt)
        else:
            if self.darf_kontra(platz) and self.kontra == 0 and self.ansage == "normal" \
                    and sum(farbe(k) == self.trumpf for k in hand) >= 3 and len(self._sicher(hand)) >= 2:
                self.zug(uid, {"art": "kontra"}, jetzt)
            super().computerzug(uid, jetzt)

    def _druecke(self, hand: list[str]) -> list[str]:
        if ANSAGEN[self.ansage].ziel == "nichts":
            return sorted(hand, key=lambda k: -RANG.index(bild(k)))[:2]
        rang = self.rang
        paare = {f for f in FARBEN if f"{f}-K" in hand and f"{f}-O" in hand} if ANSAGEN[self.ansage].ziel == "normal" else set()
        trumpf = self.trumpf if ANSAGEN[self.ansage].trumpf else None
        voll = next((f for f in FARBEN if sum(farbe(k) == f for k in hand) == 5), None) if self.ansage == "farbengang" else None
        return sorted(hand, key=lambda k: (farbe(k) in (trumpf, voll), farbe(k) in paare and bild(k) in "KO",
                                           rang.index(bild(k))))[:2]

    def sicht(self, uid, jetzt):
        gereizt = self.phase in ("talon", "spiel", "abrechnung")
        return {**super().sicht(uid, jetzt), "spieler": self.leute[self.spieler] if gereizt else None,
                "karten": {u: 3 if self.phase == "trumpf" else len(h) for u, h in zip(self.leute, self.haende)},
                "gebote": {self.leute[p]: t for p, t in self.gebote.items()} if self.phase == "ansage" else {},
                "druecken": self.phase == "talon" and uid == self.am_zug and len(self.haende[self.dran]) > self.KARTEN}


class Dreierschnapsen(MitAnsagen):
    KUERZEL, NAME = "dreierschnapsen", "Dreierschnapsen"
    MIN = MAX = 3
    KARTEN, TALON, SCHNELL = 6, 2, 4

    def _talon(self, art, karten):
        hand = self.haende[self.dran]
        voll = len(hand) == self.KARTEN
        if art == "ohne" and voll:
            self.ohne_talon = True
            self.merke(f"{{{self.am_zug}}} spielt ohne Talon.")
        elif art == "talon" and voll:
            hand += self.stapel
            self.stapel = []
            return
        elif art == "druecken" and not voll and isinstance(karten, list) and len(karten) == 2 \
                and karten[0] != karten[1] and all(k in hand for k in karten):
            for k in karten:
                hand.remove(k)
            self.merke(f"{{{self.am_zug}}} hat den Talon getauscht.")
        else:
            raise GehtNicht("Leg genau zwei Karten weg." if not voll else "Das geht gerade nicht.")
        self._los()

    def sicht(self, uid, jetzt):
        return {**super().sicht(uid, jetzt), "talon": len(self.stapel)}


class Bauernschnapsen(MitAnsagen):
    KUERZEL, NAME = "bauernschnapsen", "Bauernschnapsen"
    MIN = MAX = 4

    def partei(self, platz):
        return {platz, (platz + 2) % 4}

    def spielen_mit(self):
        # Beim Bettler legt der Partner seine Karten weg
        pause = (self.spieler + 2) % 4 if self.ansage == "bettler" and self.phase in ("spiel", "abrechnung") else None
        return [p for p in range(4) if p != pause]

    def _seite(self, platz):
        return "partner" if platz == (self.vorhand + 2) % 4 else super()._seite(platz)

    def sicht(self, uid, jetzt):
        aus = set(range(4)) - set(self.spielen_mit())
        return {**super().sicht(uid, jetzt), "setzt_aus": self.leute[aus.pop()] if aus else None,
                "partner": self.leute[(self.leute.index(uid) + 2) % 4] if uid in self.leute else None}
