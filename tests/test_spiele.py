"""Spiele: Regeln, ganze Partien gegen den Computer und die Tische."""
import random
import unittest

from fehler import GehtNicht
from spiele import galgen, kaesekaestchen, kopfrechnen, letzte_stunde, stadt_land_fluss
from spiele.tische import SPIELE, Tische


class LetzteStunde(unittest.TestCase):
    def spiel(self, n=3, saat=1):
        s = letzte_stunde.LetzteStunde([str(i) for i in range(n)], 0, zufall=random.Random(saat))
        s.dran, s.ablage, s.fach = 0, ["chemie-5"], "chemie"
        return s

    def test_kartensatz(self):
        self.assertEqual(len(letzte_stunde.alle_karten()), 108)

    def test_passen(self):
        s = self.spiel()
        passt = [k for k in ("chemie-1", "physik-5", "physik-1", "vertretung", "test") if s.passt(k)]
        self.assertEqual(passt, ["chemie-1", "physik-5", "vertretung", "test"])
        s.ablage, s.fach = ["vertretung"], "biologie"
        self.assertTrue(s.passt("biologie-1"))
        self.assertFalse(s.passt("chemie-5"))

    def test_sonderkarten(self):
        for karte, dran, mehr in (("chemie-frei", "2", 0), ("chemie-tausch", "2", 0), ("chemie-plus2", "2", 2),
                                  ("test", "2", 4), ("vertretung", "1", 0), ("chemie-9", "1", 0)):
            s = self.spiel()
            s.haende["0"] = [karte, "biologie-1", "biologie-2"]
            s.zug("0", {"art": "legen", "karte": karte, "fach": "physik"}, 1)
            self.assertEqual(s.am_zug, dran, karte)
            self.assertEqual(len(s.haende["1"]), 7 + mehr, karte)
        s = self.spiel(2)
        s.haende["0"] = ["chemie-tausch", "biologie-1", "biologie-2"]
        s.zug("0", {"art": "legen", "karte": "chemie-tausch"}, 1)
        self.assertEqual(s.am_zug, "0")

    def test_verbotene_zuege(self):
        s = self.spiel()
        s.haende["0"] = ["physik-1", "vertretung"]
        for uid, d in (("1", {"art": "ziehen"}), ("0", {"art": "legen", "karte": "physik-1"}),
                       ("0", {"art": "legen", "karte": "chemie-1"}), ("0", {"art": "legen", "karte": "vertretung"}),
                       ("0", {"art": "behalten"}), ("0", {"art": "quatsch"}), ("1", {"art": "erwischt"})):
            with self.assertRaises(GehtNicht):
                s.zug(uid, d, 1)

    def test_ansage(self):
        for ansage in (True, False):
            s = self.spiel()
            s.haende["0"] = ["chemie-1", "biologie-1"]
            s.zug("0", {"art": "legen", "karte": "chemie-1", "ansage": ansage}, 1)
            if ansage:
                with self.assertRaises(GehtNicht):
                    s.zug("2", {"art": "erwischt"}, 1)
            else:
                s.zug("2", {"art": "erwischt"}, 1)
                self.assertEqual(len(s.haende["0"]), 3)

    def test_ziehen_und_stapel_mischen(self):
        s = self.spiel()
        s.stapel, s.ablage = [], ["physik-1", "chemie-5"]
        s.haende["0"] = ["biologie-2"]
        s.zug("0", {"art": "ziehen"}, 1)
        self.assertEqual((s.haende["0"], s.ablage, s.am_zug), (["biologie-2", "physik-1"], ["chemie-5"], "1"))
        s.zug("1", {"art": "ziehen"}, 1)        # nichts mehr da: aussetzen statt Absturz
        self.assertEqual(s.am_zug, "2")

    def test_ganze_partien(self):
        for saat in range(150):
            s = letzte_stunde.LetzteStunde(["pc1", "pc2", "pc3", "x"][:2 + saat % 3], 0, zufall=random.Random(saat))
            zeit = 0
            while not s.fertig:
                zeit += 50
                s.takt(zeit, set())
                self.assertEqual(sum(map(len, s.haende.values())) + len(s.stapel) + len(s.ablage), 108)
                self.assertLess(zeit, 100000)

    def test_fremde_karten_bleiben_geheim(self):
        s = self.spiel()
        s.haende["1"] = ["biologie-tausch"]
        self.assertNotIn("biologie-tausch", str(s.sicht("0", 0)))
        self.assertEqual(s.sicht("fremd", 0)["hand"], [])


class Kaesekaestchen(unittest.TestCase):
    def test_ganze_partien(self):
        for saat in range(40):
            s = kaesekaestchen.Kaesekaestchen(["pc1", "pc2", "pc3"][:2 + saat % 2], 0, zufall=random.Random(saat))
            for i in range(60):
                s.takt(i * 2 + 2, set())
            self.assertTrue(s.fertig)
            self.assertEqual(sum(s.punkte().values()), 25)

    def test_wer_schliesst_zieht_weiter(self):
        s = kaesekaestchen.Kaesekaestchen(["a", "b"], 0)
        s.dran = 0
        for strich in ("h-0-0", "h-1-0", "v-0-0"):
            s.zug(s.am_zug, {"strich": strich}, 1)
        wer = s.am_zug
        s.zug(wer, {"strich": "v-0-1"}, 1)
        self.assertEqual((s.am_zug, s.felder), (wer, {"0-0": wer}))
        with self.assertRaises(GehtNicht):
            s.zug(wer, {"strich": "v-0-1"}, 1)


class Galgen(unittest.TestCase):
    def test_woerter_sind_ratbar(self):
        for fach, liste in galgen.woerter().items():
            for wort, hinweis in liste:
                self.assertLessEqual(set(galgen.gross(wort)), set(galgen.BUCHSTABEN), wort)
                self.assertNotIn(wort.casefold(), hinweis.casefold())

    def test_eigenes_wort(self):
        s = galgen.Galgen(["a", "b"], 0, {"wort": "Straße", "steller": "a"})
        self.assertNotIn("S", s.sicht("b", 0)["wort"])
        with self.assertRaises(GehtNicht):
            s.zug("a", {"tipp": "s"}, 0)
        for b in "straß":
            s.zug("b", {"tipp": b}, 0)
        self.assertFalse(s.fertig)
        s.zug("b", {"tipp": "straße"}, 0)
        self.assertEqual((s.sieger, s.fehlversuche), (["b"], []))
        for wort in ("ab", "x1y", "<b>"):
            with self.assertRaises(GehtNicht):
                galgen.Galgen(["a", "b"], 0, {"wort": wort, "steller": "a"})

    def test_verloren(self):
        s = galgen.Galgen(["a", "b"], 0, {"wort": "Kreide", "steller": "a"})
        for b in "ABCFGHJLM":
            s.zug("b", {"tipp": b}, 0)
        self.assertEqual(s.sieger, ["a"])
        self.assertEqual("".join(s.sicht("b", 0)["wort"]), "KREIDE")


class StadtLandFluss(unittest.TestCase):
    def test_runde(self):
        s = stadt_land_fluss.StadtLandFluss(["a", "b", "c"], 0)
        s.buchstaben = ["O", "A", "B"]
        s.zug("a", {"art": "schreiben", "antworten": ["Oslo", "Oman", "Oder", "", "", ""]}, 1)
        with self.assertRaises(GehtNicht):
            s.zug("a", {"art": "stopp"}, 1)
        self.assertNotIn("Oslo", str(s.sicht("b", 1)))
        s.zug("b", {"art": "stopp", "antworten": ["oslo", "Österreich", "Ohio", "Otter", "Ordner", "Bus"]}, 10)
        s.takt(12, set())
        self.assertEqual(s.phase, "schreiben")
        s.takt(14.1, set())
        self.assertEqual(s.phase, "werten")
        self.assertEqual(s.wertung(), {"a": [5, 10, 10, 0, 0, 0], "b": [5, 10, 10, 20, 20, 0], "c": [0] * 6})
        s.zug("a", {"art": "einspruch", "wer": "b", "spalte": 3}, 15)
        self.assertEqual(s.wertung()["b"][3], 20)
        s.zug("c", {"art": "einspruch", "wer": "b", "spalte": 3}, 15)
        self.assertEqual(s.wertung()["b"][3], 0)
        s.zug("a", {"art": "bereit"}, 16)
        s.takt(16, {"c"})
        self.assertEqual(s.runde, 1)
        s.zug("b", {"art": "bereit"}, 16)
        s.takt(16, {"c"})       # wer weg ist, hält niemanden auf
        self.assertEqual((s.runde, s.punkte["b"]), (2, 45))
        s.zug("a", {"art": "schreiben", "antworten": None}, 17)

    def test_ende_ohne_antworten(self):
        s = stadt_land_fluss.StadtLandFluss(["a", "b"], 0)
        for i in range(1, 8):
            s.takt(i * 200, set())
        self.assertEqual(s.sieger, [])


class Kopfrechnen(unittest.TestCase):
    def test_aufgaben_stimmen(self):
        for i in range(400):
            text, ergebnis = kopfrechnen.aufgabe(i % 60, random.Random(i))
            self.assertEqual(eval(text.replace("−", "-").replace("×", "*").replace("÷", "/")), ergebnis)
            self.assertGreaterEqual(ergebnis, 0)

    def test_ablauf(self):
        s = kopfrechnen.Kopfrechnen(["a", "b"], 0)
        with self.assertRaises(GehtNicht):
            s.zug("a", {"nummer": 0, "wert": 1}, 1)
        s.zug("a", {"nummer": 0, "wert": str(s.aufgaben[0][1])}, 5)
        s.zug("a", {"nummer": 0, "wert": str(s.aufgaben[0][1])}, 5)      # Doppelklick
        s.zug("a", {"nummer": 1, "wert": "x"}, 6)
        self.assertEqual((s.punkte["a"], s.stelle["a"]), (1, 2))
        s.takt(63, set())
        self.assertEqual(s.sieger, ["a"])


class TischeTest(unittest.TestCase):
    def setUp(self):
        self.zeit, self.enden = 0, []
        self.t = Tische(self.enden.append, uhr=lambda: self.zeit)

    def test_alle_spiele_starten(self):
        for art, regeln in SPIELE.items():
            self.t.neu("a", art)
            for wer in "bcd"[:max(1, regeln.MIN - 1)]:
                self.t.tritt_bei(wer, self.t.von("a").nr)
            self.t.starte("a", {})
            self.assertTrue(self.t.sicht("a")["laeuft"], art)

    def test_computer_und_wertung(self):
        self.t.neu("a", "kaesekaestchen")
        with self.assertRaises(GehtNicht):
            self.t.starte("a", {})
        self.t.setze_computer("a", 9)
        self.assertEqual(self.t.von("a").computer, 3)
        self.t.starte("a", {})
        for _ in range(100):
            self.zeit += 46
            self.t.sicht("a")
        self.assertEqual(len(self.enden), 1)

    def test_gehen_und_verschwinden(self):
        self.t.neu("a", "letzte_stunde")
        self.t.tritt_bei("b", 1)
        self.t.starte("a", {})
        self.t.verlasse("a")
        self.assertEqual(set(self.t.von("b").spiel.leute), {"pc1", "b"})
        self.assertEqual(self.t.sicht("b")["gastgeber"], "b")
        self.t.neu("c", "stadt_land_fluss")
        self.zeit = 100
        self.assertEqual(self.t.liste(), [])

    def test_zuschauen_verraet_nichts(self):
        self.t.neu("a", "galgen")
        self.t.tritt_bei("b", 1)
        self.t.starte("a", {"wort": "Kreide"})
        self.t.tritt_bei("c", 1)
        self.assertEqual(self.t.sicht("c")["spiel"]["wort"], [None] * 6)
        with self.assertRaises(GehtNicht):
            self.t.zug("c", {"tipp": "K"})


if __name__ == "__main__":
    unittest.main()
