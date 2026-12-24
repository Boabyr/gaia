"""Spielregeln ohne Discord."""
import json
import os
import random
import tempfile
import unittest
from datetime import date, datetime, timedelta

import adventkalender as advent
import geburtstage
import katze
import moodlecoins
import quiz
import verbotsworte
import zustand
from fehler import GehtNicht
from zeit import TZ


class MitSpeicher(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.leeren()
        zustand.starten(self.tmp.name)

    def tearDown(self):
        zustand.schliessen()
        self.tmp.cleanup()

    def leeren(self):
        zustand.daten.clear()

    def neustart(self):
        zustand.schliessen()
        self.leeren()
        zustand.starten(self.tmp.name)


class Coins(MitSpeicher):
    def test_kauf_zieht_ab_und_uebersteht_neustart(self):
        moodlecoins.add_moodlecoins(1, 100)
        self.assertTrue(moodlecoins.spend_moodlecoins(1, 30))
        self.neustart()
        self.assertEqual(moodlecoins.get_moodlecoins(1), 70)

    def test_zu_wenig_coins(self):
        moodlecoins.add_moodlecoins(1, 5)
        self.assertFalse(moodlecoins.spend_moodlecoins(1, 6))
        self.assertEqual(moodlecoins.get_moodlecoins(1), 5)


class Altdaten(MitSpeicher):
    def schreibe(self, name, inhalt):
        with open(os.path.join(self.tmp.name, name), "w", encoding="utf-8") as f:
            f.write(inhalt)

    def frisch(self):
        zustand.schliessen()
        for f in os.listdir(self.tmp.name):
            os.unlink(os.path.join(self.tmp.name, f))
        self.leeren()

    def test_katze_im_aeltesten_format(self):
        self.frisch()
        self.schreibe("data_tamagotchi.json", json.dumps({"7": {
            "name": "Mimi", "hunger": 40, "happiness": 70, "energy": 60,
            "last_update": "2025-11-20T09:55:00"}}))
        zustand.starten(self.tmp.name)
        k = katze.hole(zustand.daten["katzen"], "7", zufall=lambda: 0.99)
        self.assertEqual((k["name"], k["gesund"], katze.alter(k)[0]), ("Mimi", True, "Kitten"))

    def test_uebernahme_genau_einmal(self):
        self.frisch()
        self.schreibe("data_moodlecoins.json", json.dumps({"7": {"coins": 42, "history": []}}))
        self.schreibe("data_tamagotchi.json", json.dumps({"7": {
            "start": "2026-11-01T10:00:00", "fuettern": {}, "kuscheln": "2026-11-01T10:00:00",
            "spielen": None, "gesund": True, "event": None}}))
        zustand.starten(self.tmp.name)
        self.assertEqual(moodlecoins.get_moodlecoins(7), 42)
        k = katze.hole(zustand.daten["katzen"], "7", zufall=lambda: 0.99)
        katze.pflege(k, "kuscheln", datetime(2026, 12, 1, 12, tzinfo=TZ))
        moodlecoins.spend_moodlecoins(7, 40)
        self.neustart()
        self.assertEqual(moodlecoins.get_moodlecoins(7), 2)

    def test_leere_datei_wie_im_alten_repo(self):
        self.frisch()
        self.schreibe("data_moodlecoins.json", "")
        zustand.starten(self.tmp.name)
        self.assertEqual(zustand.daten["coins"], {})


class XP(MitSpeicher):
    def test_tagesdeckel(self):
        self.assertEqual(sum(zustand.add_xp("1", 10, "chat") for _ in range(20)), 100)

    def test_tagesbonus_einmal(self):
        self.assertEqual(zustand.tagesbonus("1"), 15)
        self.assertEqual(zustand.tagesbonus("1"), 0)


class Katze(unittest.TestCase):
    MITTAG = datetime(2026, 5, 4, 12, tzinfo=TZ)

    def neu(self, jetzt=MITTAG, los=0.99):
        return katze.hole({}, "1", jetzt, lambda: los)

    def test_dreimal_fuettern(self):
        k = self.neu()
        for _ in range(3):
            self.assertEqual(katze.pflege(k, "fuettern", self.MITTAG), 5)
        with self.assertRaises(GehtNicht):
            katze.pflege(k, "fuettern", self.MITTAG)

    def test_pause_beim_spielen(self):
        k = self.neu()
        katze.pflege(k, "spielen", self.MITTAG)
        with self.assertRaises(GehtNicht):
            katze.pflege(k, "spielen", self.MITTAG + timedelta(minutes=59))
        katze.pflege(k, "spielen", self.MITTAG + timedelta(minutes=60))

    def test_bonus_nur_am_selben_tag(self):
        katzen = {}
        k = katze.hole(katzen, "1", self.MITTAG, lambda: 0.05)
        self.assertEqual(katze.pflege(k, "spielen", self.MITTAG), 8)
        morgen = self.MITTAG + timedelta(days=1)
        k = katze.hole(katzen, "1", morgen, lambda: 0.99)
        self.assertEqual(katze.pflege(k, "spielen", morgen), 4)

    def test_krank_bis_zum_arzt(self):
        katzen = {}
        k = katze.hole(katzen, "1", self.MITTAG, lambda: 0.30)
        self.assertFalse(k["gesund"])
        morgen = self.MITTAG + timedelta(days=1)
        k = katze.hole(katzen, "1", morgen, lambda: 0.99)
        with self.assertRaises(GehtNicht):
            katze.pflege(k, "fuettern", morgen)
        katze.heile(k)
        katze.pflege(k, "fuettern", morgen)

    def test_haeufigkeit_der_ereignisse(self):
        rnd = random.Random(1)
        krank = sum(not self.neu(los=rnd.random())["gesund"] for _ in range(20000)) / 20000
        self.assertAlmostEqual(krank, 0.05, delta=0.01)

    def test_schlaf(self):
        k = self.neu()
        for stunde, erwartet in ((5, True), (6, False), (21, False), (22, True)):
            self.assertEqual(katze.schlaeft(k, self.MITTAG.replace(hour=stunde)), erwartet)


class Advent(unittest.TestCase):
    def daten(self):
        return {"advent_geoeffnet": {}, "advent_geloest": {}}

    def test_belohnung_nur_einmal(self):
        d, tag = self.daten(), date(2026, 12, 1)
        self.assertEqual([advent.oeffne(d, "1", tag) for _ in range(3)], [2, 0, 0])

    def test_quiz_nur_fuer_antwort(self):
        d, tag = self.daten(), date(2026, 12, 4)
        self.assertEqual(advent.oeffne(d, "1", tag), 0)
        self.assertEqual(advent.beantworte(d, "1", tag, "23"), ("falsch", 0))
        self.assertEqual(advent.beantworte(d, "1", tag, " 24 "), ("richtig", 5))
        self.assertEqual(advent.beantworte(d, "1", tag, "24"), ("schon", 0))

    def test_alle_tage_da_und_sonst_zu(self):
        for tag in range(1, 25):
            self.assertIn("reward", advent.tuerchen(date(2026, 12, tag)))
        self.assertIsNone(advent.tuerchen(date(2026, 12, 25)))
        self.assertIsNone(advent.tuerchen(date(2026, 11, 24)))


class Quiz(unittest.TestCase):
    def test_fragen_sind_vollstaendig(self):
        for fach, liste in quiz.fragen().items():
            for f in liste:
                self.assertEqual(len(set(f["antworten"])), 4, (fach, f["frage"]))

    def test_ein_versuch_je_person(self):
        quiz.stelle_frage(1, "chemie")
        richtig = quiz._offen[1]["richtig"]
        falsch = richtig % 4 + 1
        self.assertEqual(quiz.antworte(1, "a", falsch), "falsch")
        self.assertEqual(quiz.antworte(1, "a", richtig), "schon")
        self.assertEqual(quiz.antworte(1, "b", richtig), "richtig")
        self.assertFalse(quiz.ist_auswahl(1, "1"))

    def test_richtige_antwort_passt_zur_nummer(self):
        for _ in range(50):
            text = quiz.stelle_frage(2)
            alle = {f["frage"]: f["antworten"][0] for l in quiz.fragen().values() for f in l}
            frage = next(f for f in alle if f in text)
            self.assertIn(f"\n{quiz._offen[2]['richtig']}. {alle[frage]}\n", text)


class Geburtstag(unittest.TestCase):
    def test_eingabe(self):
        self.assertEqual(geburtstage.parse_geburtstag("29.02."), (29, 2))
        for falsch in ("31.02", "0.1", "abc", "1.2.2000"):
            with self.assertRaises(ValueError):
                geburtstage.parse_geburtstag(falsch)

    def test_schalttag_wird_am_28_gefeiert(self):
        d = {"geburtstage": {"1": "02-29"}}
        self.assertEqual(geburtstage.kommende_geburtstage(d, 3, date(2027, 2, 25)), ["1"])
        self.assertEqual(geburtstage.kommende_geburtstage(d, 3, date(2028, 2, 26)), ["1"])


class Verbot(unittest.TestCase):
    def test_vorschlag_wird_uebernommen(self):
        d = {"verbotsworte": [], "vorschlaege": []}
        self.assertTrue(verbotsworte.schlage_vor(d, "Mist"))
        self.assertTrue(verbotsworte.fuege_hinzu(d, "mist"))
        self.assertEqual(d, {"verbotsworte": ["mist"], "vorschlaege": []})
        self.assertTrue(verbotsworte.entferne(d, "MIST"))


if __name__ == "__main__":
    unittest.main()
