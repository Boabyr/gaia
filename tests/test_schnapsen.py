"""Schnapsen zu zweit, zu dritt und zu viert."""
import random
import unittest
from collections import Counter

from fehler import GehtNicht
from spiele.schnapsen import ANSAGEN, FARBEN, Bauernschnapsen, Dreierschnapsen, Schnapsen, alle_karten
from spiele.tische import Tische

E, L, H, S = FARBEN


def k(text: str) -> list[str]:
    """„eA hX“ -> eichel-A, herz-X"""
    kurz = {"e": E, "l": L, "h": H, "s": S}
    return [f"{kurz[t[0]]}-{t[1]}" for t in text.split()]


def lege(s, *karten):
    for karte in karten:
        s.zug(s.am_zug, {"art": "legen", "karte": k(karte)[0]}, 1)


class Partien(unittest.TestCase):
    def test_ganze_partien(self):
        gesehen = Counter()
        for art, runden in ((Schnapsen, 60), (Dreierschnapsen, 120), (Bauernschnapsen, 120)):
            for saat in range(runden):
                s = art(["pc1", "pc2", "pc3", "x"][:art.MIN], 0, zufall=random.Random(saat))
                zeit, alt = 0, None
                while not s.fertig:
                    zeit += 50
                    s.takt(zeit, set())
                    self.assertLess(zeit, 200000)
                    if s.phase == "spiel":
                        karten = [c for h in s.haende for c in h] + s.gefallen + s.stapel + [x for x in [getattr(s, "offen", None)] if x]
                        self.assertEqual(len(karten), len(set(karten)))
                        self.assertEqual(len(karten), 18 if art is Dreierschnapsen and not s.ohne_talon else 20)
                        self.assertTrue(s.erlaubt(s.dran))
                    if s.phase == "abrechnung" and s.ergebnis is not alt:
                        alt = s.ergebnis
                        gesehen[(art.KUERZEL, s.ansage)] += 1
                    for uid in (*s.leute, "fremd"):
                        s.sicht(uid, zeit)
                self.assertGreaterEqual(max(s.punkte), art.ZIEL)
        for art in ("dreierschnapsen", "bauernschnapsen"):      # der Computer reizt auch
            self.assertGreaterEqual(len([1 for a, _ in gesehen if a == art]), 4, gesehen)

    def test_zufaellige_zuege(self):
        """Alles, was die Web-App anbietet, geht auch."""
        for saat in range(150):
            r = random.Random(saat)
            art = (Schnapsen, Dreierschnapsen, Bauernschnapsen)[saat % 3]
            s = art(list("abcd"[:art.MIN]), 0, zufall=r)
            for zeit in range(3000):
                if s.fertig:
                    break
                if s.phase == "abrechnung":
                    for u in s.leute:
                        s.zug(u, {"art": "weiter"}, zeit * 10)
                    s.takt(zeit * 10 + 9, set())
                    continue
                uid = r.choice(s.leute)
                v = s.sicht(uid, zeit)
                zuege = [*v["moeglich"], *({"art": "legen", "karte": c} for c in v["spielbar"])]
                if v.get("druecken"):
                    zuege = [{"art": "druecken", "karten": r.sample(v["hand"], 2)}]
                if zuege:
                    s.zug(uid, r.choice(zuege), zeit * 10)
            self.assertTrue(s.fertig)

    def test_nichts_verraten(self):
        for art in (Schnapsen, Dreierschnapsen, Bauernschnapsen):
            s = art(list("abcd"[:art.MIN]), 0)
            sicht = str(s.sicht("fremd", 0))
            self.assertFalse([c for h in s.haende for c in h if f"'{c}'" in sicht])
            if art is not Schnapsen:
                self.assertEqual([len(s.sicht(u, 0)["hand"]) for u in s.leute], [3] * art.MIN)

    def test_computer_uebernimmt(self):
        t = Tische(uhr=lambda: 0)
        t.neu("a", "bauernschnapsen")
        for u in "bcd":
            t.tritt_bei(u, 1)
        t.starte("a", {})
        t.verlasse("a")
        self.assertEqual(sorted(t.von("b").spiel.leute), ["b", "c", "d", "pc1"])
        t.neu("x", "dreierschnapsen")
        t.setze_computer("x", 1)
        with self.assertRaises(GehtNicht):
            t.starte("x", {})


class ZuZweit(unittest.TestCase):
    def spiel(self, a, b, offen="eU", stapel=None, **mehr):
        s = Schnapsen(["a", "b"], 0)
        s.haende, s.offen, s.trumpf = [k(a), k(b)], k(offen)[0], E
        weg = {*s.haende[0], *s.haende[1], s.offen}
        s.stapel = k(stapel) if stapel is not None else [c for c in alle_karten() if c not in weg]
        s.dran = s.spieler = s.vorhand = 0
        for name, wert in mehr.items():
            setattr(s, name, wert)
        return s

    def test_vor_dem_zudrehen_ist_alles_erlaubt(self):
        s = self.spiel("lA lX hK hO sU", "lK lO eA hA sA")
        lege(s, "lX")
        self.assertEqual(len(s.erlaubt(1)), 5)
        lege(s, "eA")
        self.assertEqual((s.am_zug, s.augen, s.stiche, [len(h) for h in s.haende]), ("b", [0, 21], [0, 1], [5, 5]))

    def test_farb_und_stichzwang(self):
        s = self.spiel("lX lU hK sU eK", "lA lK eA hA sA")
        s.zug("a", {"art": "zudrehen"}, 1)
        self.assertIsNone(s.sicht("b", 1)["offen"])
        lege(s, "lX")
        self.assertEqual(s.erlaubt(1), k("lA"))
        with self.assertRaises(GehtNicht):
            lege(s, "lK")
        s.stich = [(0, k("lA")[0])]
        self.assertEqual(s.erlaubt(1), k("lA lK"))      # drüber geht nicht, dann irgendeine der Farbe
        s.haende[1] = k("eU hA")
        self.assertEqual(s.erlaubt(1), k("eU"))
        s.haende[1] = k("hA sA")
        self.assertEqual(s.erlaubt(1), k("hA sA"))

    def test_paar_zaehlt_erst_mit_stich(self):
        s = self.spiel("eK eO lU hU sU", "lA lX hA hX sA", augen=[30, 0])
        self.assertIn("40 in Eichel ansagen", [m["text"] for m in s.moeglich(0)])
        s.zug("a", {"art": "paar", "farbe": E}, 1)
        self.assertEqual((s.phase, s.augen[0], set(s.erlaubt(0))), ("spiel", 70, set(k("eK eO"))))
        with self.assertRaises(GehtNicht):
            lege(s, "lU")
        lege(s, "eO", "lA")
        self.assertEqual((s.phase, s.punkte), ("abrechnung", [3, 0]))

    def test_unter_tauschen(self):
        s = self.spiel("eU lU hU sU lO", "lA lX hA hX sA", offen="eA")
        s.zug("a", {"art": "tauschen"}, 1)
        self.assertEqual((s.offen, "eichel-A" in s.haende[0]), ("eichel-U", True))
        with self.assertRaises(GehtNicht):
            s.zug("a", {"art": "tauschen"}, 1)

    def test_letzte_karten_vom_talon(self):
        s = self.spiel("lU hU sU sO hO", "lA lX hA hX sA", offen="eU", stapel="eA")
        lege(s, "lU", "lA")
        self.assertEqual(("eichel-A" in s.haende[1], "eichel-U" in s.haende[0], s.offen, s.streng()), (True, True, None, True))

    def test_zudrehen_wertung(self):
        # Zudrehen gelingt: Es zählt der Stand beim Zudrehen
        for stand, stiche, punkte in ((40, 2, 1), (20, 1, 2), (0, 0, 3)):
            s = self.spiel("eA eX", "lU hU", augen=[50, stand], stiche=[2, stiche])
            s.zug("a", {"art": "zudrehen"}, 1)
            lege(s, "eA", "lU", "eX", "hU")
            self.assertEqual(s.punkte, [punkte, 0])
        # Zudrehen misslingt
        for stiche, punkte in ((0, 3), (1, 2)):
            s = self.spiel("lU hU", "eA eX", stiche=[1, stiche])
            s.zug("a", {"art": "zudrehen"}, 1)
            lege(s, "lU", "eA", "eX", "hU")
            self.assertEqual((s.punkte, s.ergebnis["grund"]), ([0, punkte], "Zugedreht und nicht geschafft"))

    def test_letzter_stich(self):
        s = self.spiel("lU", "lA", offen="eU", augen=[60, 40], stiche=[4, 5])
        s.offen, s.stapel = None, []
        lege(s, "lU", "lA")
        self.assertEqual(s.punkte, [0, 1])

    def test_bummerl(self):
        s = self.spiel("eA", "lU", augen=[60, 40], stiche=[4, 5])
        s.punkte = [6, 5]
        lege(s, "eA", "lU")
        self.assertEqual((s.sieger, s.punkte), (["a"], [7, 5]))
        with self.assertRaises(GehtNicht):
            s.zug("a", {"art": "weiter"}, 2)


class MitAnsage(unittest.TestCase):
    def spiel(self, art, *haende, trumpf=E, **mehr):
        """Vorhand ist „a“, der Trumpf ist schon gewählt."""
        s = art(list("abcd"[:art.MIN]), 0)
        s.haende = [k(h) for h in haende]
        s.vorhand = s.dran = s.spieler = 0
        s.geber = art.MIN - 1
        if art is Dreierschnapsen:
            s.stapel = [c for c in alle_karten() if not any(c in h for h in s.haende)]
        s.zug("a", {"art": "trumpf", "farbe": trumpf}, 0)
        for name, wert in mehr.items():
            setattr(s, name, wert)
        return s

    def reize(self, s, *gebote):
        for was in gebote:
            s.zug(s.am_zug, {"art": "ansage", "was": was}, 0)

    VIER = ("eA eX eK lA hU", "lX lK lO lU hO", "eO eU hA hX hK", "sA sX sK sO sU")

    def test_reizen(self):
        s = self.spiel(Bauernschnapsen, *self.VIER)
        self.assertEqual(s.darf_ansagen(0), ["bettler", "schnapser", "gang", "zehnergang", "bauernschnapser"])
        self.reize(s, "schnapser")
        self.assertEqual(s.darf_ansagen(1), ["gang", "zehnergang", "kontraschnapser", "kontrabauernschnapser"])
        self.reize(s, "")
        self.assertNotIn("schnapser", s.darf_ansagen(2))        # gleich viel wert, aber Vorhand sitzt besser
        self.reize(s, "")
        self.assertIn("farbengang", s.darf_ansagen(3))
        with self.assertRaises(GehtNicht):
            self.reize(s, "schnapser")
        self.reize(s, "farbengang", "", "", "")
        self.assertEqual((s.phase, s.am_zug, s.trumpf, s.spieler), ("spiel", "d", None, 3))
        lege(s, "sA", "hU", "lU", "hK", "sX", "lA", "lO", "eU", "sK", "eA", "lK", "hA", "sO", "eX", "lX", "hX", "sU", "eK", "hO", "eO")
        self.assertEqual((s.punkte, s.ergebnis["sieger"]), ([0, 18, 0, 18], ["b", "d"]))

    def test_schnapser_und_kontra(self):
        for kontra, punkte in ((0, 6), (1, 12), (2, 24)):
            s = self.spiel(Bauernschnapsen, *self.VIER)
            self.reize(s, "schnapser", "", "", "")
            with self.assertRaises(GehtNicht):
                s.zug("c", {"art": "kontra"}, 1)        # die eigene Seite nicht
            for wer in "bc"[:kontra]:
                s.zug(wer, {"art": "kontra"}, 1)
            lege(s, "eA", "hO", "eU", "sU", "eX", "lU", "eO", "sO")
            with self.assertRaises(GehtNicht):
                s.zug("c", {"art": "kontra"}, 1)        # zu spät oder die falsche Seite
            lege(s, "lA", "lX", "hX", "sX")
            self.assertEqual(s.punkte, [punkte, 0, punkte, 0])

    def test_schnapser_verloren_durch_partner(self):
        s = self.spiel(Bauernschnapsen, "eX eK lA hU hO", "lX lK lO lU sU", "eA eO eU hA hX", "sA sX sK sO hK")
        self.reize(s, "schnapser", "", "", "")
        lege(s, "eK", "lU", "eA", "sO")
        self.assertEqual((s.phase, s.punkte), ("abrechnung", [0, 6, 0, 6]))

    def test_bettler_partner_setzt_aus(self):
        s = self.spiel(Bauernschnapsen, "eA eX eK lA hU", "lU lO hO sU sO", "eO eU hA hX hK", "sA sX sK lX lK")
        self.reize(s, "", "bettler", "", "", "")
        self.assertEqual((s.am_zug, s.sicht("a", 0)["setzt_aus"]), ("b", "d"))
        lege(s, "sO", "hK", "eK")
        self.assertEqual((s.phase, s.punkte), ("abrechnung", [4, 0, 4, 0]))

    def test_vier_normal(self):
        s = self.spiel(Bauernschnapsen, *self.VIER)
        self.reize(s, "", "", "", "")
        self.assertEqual((s.phase, s.am_zug, s.ansage), ("spiel", "a", "normal"))
        lege(s, "eK", "lU", "eO", "sU")
        self.assertEqual(s.am_zug, "a")
        lege(s, "eA", "lO", "eU", "sO", "eX", "lK", "hX", "sK")
        lege(s, "lA", "lX", "hA", "sX")
        self.assertEqual(s.punkte, [3, 0, 3, 0])

    def test_uebertrumpfen(self):
        s = self.spiel(Bauernschnapsen, *self.VIER)
        s.phase, s.stich = "spiel", [(1, "laub-X"), (0, "eichel-O")]
        s.haende[2] = k("eU eX hA")
        self.assertEqual(s.erlaubt(2), k("eX"))
        s.haende[2] = k("eU hA")
        self.assertEqual(s.erlaubt(2), k("eU"))
        s.haende[2] = k("lA lU eA")
        self.assertEqual(s.erlaubt(2), k("lA lU"))

    DREI = ("eA eX eK lA hA hU", "lX lK lO lU hO hK", "eO eU hX sA sX sK")

    def test_talon(self):
        s = self.spiel(Dreierschnapsen, *self.DREI)
        self.reize(s, "", "", "")
        self.assertEqual((s.phase, s.sicht("a", 0)["talon"]), ("talon", 2))
        s.zug("a", {"art": "talon"}, 1)
        self.assertEqual(len(s.haende[0]), 8)
        self.assertTrue(s.sicht("a", 1)["druecken"])
        for falsch in (None, k("hU"), k("hU hU"), k("hU lX"), ["x", "y"]):
            with self.assertRaises(GehtNicht):
                s.zug("a", {"art": "druecken", "karten": falsch}, 1)
        s.zug("a", {"art": "druecken", "karten": k("hU sO")}, 1)
        self.assertEqual((s.phase, len(s.haende[0]), s.am_zug), ("spiel", 6, "a"))

    def test_ohne_talon_und_gegner(self):
        s = self.spiel(Dreierschnapsen, *self.DREI)
        self.reize(s, "bauernschnapser", "", "")
        s.zug("a", {"art": "ohne"}, 1)
        s.zug("c", {"art": "kontra"}, 1)
        lege(s, "eA", "hO", "eU", "eX", "lU", "eO", "eK", "lO", "sK", "lA", "lK", "hX", "hU", "hK")
        self.assertEqual(s.phase, "spiel")
        lege(s, "sA")
        self.assertEqual((s.punkte, s.sieger), ([0, 26, 26], ["b", "c"]))

    def test_aufschlagen(self):
        s = Bauernschnapsen(list("abcd"), 0)
        vierte = s.haende[s.dran][3]
        s.zug(s.am_zug, {"art": "trumpf", "farbe": ""}, 0)
        self.assertEqual(s.trumpf, vierte.split("-")[0])

    def test_alle_ansagen_haben_text(self):
        for a in ANSAGEN.values():
            self.assertTrue(a.name and a.erklaert.format(n=3))


if __name__ == "__main__":
    unittest.main()
