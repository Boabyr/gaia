"""Stufe 2: Lerntreffen, Lernzeit, Wochenziel, Pinnwand."""
from datetime import date, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import dienste
import lernzeit
import pinnwand
import statistik
import treffen
import wochenziel
import zustand
from fehler import GehtNicht
from moodlecoins import get_moodlecoins
from tests.basis import Basis
from zeit import TZ, jetzt

JETZT = datetime(2026, 12, 23, 18, 0, tzinfo=TZ)


class Rechnen(Basis):
    def setUp(self):
        self.daten = zustand.daten

    async def test_treffen_ablauf(self):
        sp = {"naechste": 1, "liste": []}
        for schlecht in (None, JETZT, JETZT + timedelta(days=400)):
            with self.assertRaises(GehtNicht):
                treffen.setze_an(sp, "1", "Mathe", schlecht, "", JETZT)
        t = treffen.setze_an(sp, "1", " Mathe  üben ", JETZT + timedelta(hours=2), "", JETZT)
        self.assertEqual(t["titel"], "Mathe üben")
        treffen.antworte(sp, 1, "2", "vielleicht", JETZT)
        self.assertEqual(treffen.zu_erinnern(sp, JETZT), [])
        spaeter = JETZT + timedelta(minutes=61)
        self.assertEqual(len(treffen.zu_erinnern(sp, spaeter)), 1)
        self.assertEqual(treffen.zu_erinnern(sp, spaeter), [])
        with self.assertRaises(GehtNicht):
            treffen.antworte(sp, 1, "2", "ja", JETZT + timedelta(hours=5))
        with self.assertRaises(GehtNicht):
            treffen.streiche(sp, 1, "2", False)
        treffen.streiche(sp, 1, "2", True)
        self.assertEqual(sp["liste"], [])

    async def test_zusage_zaehlt_nur_einmal(self):
        dienste.treffen_ansetzen("1", "Chemie", jetzt() + timedelta(days=1), "")
        for a in ("ja", "nein", "ja"):
            dienste.treffen_zusagen("2", 1, a)
        leute = self.daten["schuljahr"][statistik.schuljahr(jetzt().date())]["leute"]
        self.assertEqual((leute["1"]["treffen"], leute["2"]["treffen"]), (1, 1))

    async def test_fokus(self):
        dienste.fokus_starten("1", 25, "Physik")
        with self.assertRaises(GehtNicht):
            dienste.fokus_starten("1", 25)
        with patch("dienste.jetzt", return_value=jetzt() + timedelta(minutes=300)):
            text = dienste.fokus_beenden("1")
        self.assertIn("25 Minuten", text)
        self.assertEqual(get_moodlecoins("1"), dienste.COINS_FOKUS)
        self.assertEqual(self.daten["user_xp"]["1"], 15)
        dienste.fokus_starten("1", 60)
        with patch("dienste.jetzt", return_value=jetzt() + timedelta(minutes=12, seconds=30)):
            self.assertIn("12 Minuten", dienste.fokus_beenden("1"))
        self.assertEqual(get_moodlecoins("1"), dienste.COINS_FOKUS)

    async def test_lernzeit_deckel_und_rang(self):
        dienste.buche_lernzeit("1", 300)
        self.assertEqual(self.daten["user_xp"]["1"], 60)
        dienste.buche_lernzeit("2", 5)
        self.assertEqual([u for u, _ in lernzeit.rangliste(self.daten["lernzeit"])], ["1", "2"])
        self.assertEqual(lernzeit.rangliste(self.daten["lernzeit"], "2999-01-01"), [])
        c = self.ctx()
        await self.ruf("lernen rang", c)
        self.assertIn("5 h", c.send.await_args.kwargs["embed"].description)

    async def test_wochenziel(self):
        d = {"wochenziel": {}}
        mo = date(2026, 12, 21)
        w = wochenziel.aktuell(d, mo, zufall=lambda x: "sprueche")
        wochenziel.zaehle(d, "1", "quiz", 50, mo)
        wochenziel.zaehle(d, "1", "sprueche", 3, mo)
        self.assertEqual(wochenziel.zu_belohnen(d)[1], [])
        wochenziel.zaehle(d, "2", "sprueche", 2, mo + timedelta(days=6))
        self.assertTrue(w["geschafft"])
        self.assertEqual(sorted(wochenziel.zu_belohnen(d)[1]), ["1", "2"])
        self.assertEqual(wochenziel.zu_belohnen(d)[1], [])
        neu = wochenziel.aktuell(d, mo + timedelta(days=7), zufall=lambda x: x[0])
        self.assertNotEqual(neu["art"], "sprueche")

    async def test_wochenziel_am_sonntag_geschafft_wird_am_montag_noch_belohnt(self):
        d = {"wochenziel": {}}
        so = date(2026, 12, 27)
        wochenziel.aktuell(d, so, zufall=lambda x: "sprueche")
        wochenziel.zaehle(d, "1", "sprueche", 5, so)
        wochenziel.aktuell(d, so + timedelta(days=1))
        self.assertEqual(wochenziel.zu_belohnen(d)[1], ["1"])

    async def test_schuljahr(self):
        self.assertEqual(statistik.schuljahr(date(2026, 8, 31)), "2025/26")
        self.assertEqual(statistik.schuljahr(date(2026, 9, 1)), "2026/27")
        statistik.erfasse("1", "quiz", 3)
        b = next(b for b in statistik.rueckblick("1")["bereiche"] if b["art"] == "quiz")
        self.assertEqual((b["ich"], b["alle"], b["beste"]), (3, 3, [("1", 3)]))

    async def test_sprueche(self):
        dienste.spruch_neu("1", "2", "Hausübung ist Ansichtssache")
        self.daten["verbotsworte"].append("mist")
        with self.assertRaises(GehtNicht):
            dienste.spruch_neu("1", "2", "So ein Mist")
        with self.assertRaises(GehtNicht):
            pinnwand.spruch_weg(self.daten["sprueche"], 1, "3", False)
        pinnwand.spruch_weg(self.daten["sprueche"], 1, "2", False)
        b = {}
        for i in range(105):
            pinnwand.merke_beitrag(b, str(900 + i), {})
        self.assertEqual((len(b), min(b, key=int)), (100, "905"))


class ImBot(Basis):
    async def test_treffen_per_befehl_und_knopf(self):
        cog = self.bot.get_cog("Gemeinsam")
        c = self.ctx()
        c.channel.send.return_value = SimpleNamespace(id=77, channel=SimpleNamespace(id=5))
        await cog.treffen_neu.callback(cog, c, eingabe="morgen 18:00 Säuren üben | Lernkanal")
        t = zustand.daten["treffen"]["liste"][0]
        self.assertEqual((t["titel"], t["ort"], t["nachricht"]), ("Säuren üben", "Lernkanal", 77))
        self.assertEqual(treffen.beginn(t).hour, 18)
        from cogs.gemeinsam import ZusageKnopf
        inter = MagicMock(user=SimpleNamespace(id=2), client=self.bot)
        inter.response.send_message = AsyncMock()
        await ZusageKnopf("ja", 1).callback(inter)
        self.assertEqual(treffen.wer(t, "ja"), ["1", "2"])

    async def test_starboard(self):
        cog = self.bot.get_cog("Pinnwand")

        class Reaktion:
            emoji = "⭐"

            def __init__(self, ids):
                self.ids = ids

            async def users(self):
                for i in self.ids:
                    yield SimpleNamespace(id=i, bot=i == 999)

        quelle, ziel = MagicMock(id=5), MagicMock(id=6)
        quelle.parent = None
        quelle.name = "chemie"
        ziel.send = AsyncMock(return_value=SimpleNamespace(id=88))
        ziel.get_partial_message.return_value.edit = AsyncMock()
        n = MagicMock(id=100, content="Merksatz", attachments=[], jump_url="https://x", created_at=jetzt())
        n.author.id, n.author.bot, n.author.display_name = 1, False, "A"
        n.author.display_avatar.url = "https://x/a.png"
        n.channel.name = "chemie"
        quelle.fetch_message = AsyncMock(return_value=n)
        kanaele = {5: quelle, 6: ziel}
        payload = SimpleNamespace(guild_id=1, emoji="⭐", channel_id=5, message_id=100)
        with patch("cogs.pinnwand.STARBOARD_CHANNEL_ID", 6), \
                patch.object(self.bot, "get_channel", kanaele.get):
            n.reactions = [Reaktion([1, 2, 3, 999])]          # eigener und Bot zählen nicht
            await cog.on_raw_reaction_add(payload)
            ziel.send.assert_not_awaited()
            n.reactions = [Reaktion([1, 2, 3, 4])]
            await cog.on_raw_reaction_add(payload)
            await cog.on_raw_reaction_add(payload)
            ziel.send.assert_awaited_once()
            self.assertEqual(zustand.daten["beitraege"]["100"]["sterne"], 3)
            quelle.permissions_for.return_value.view_channel = False
            n.id, payload.message_id = 101, 101
            await cog.on_raw_reaction_add(payload)
        self.assertNotIn("101", zustand.daten["beitraege"])

    async def test_sprachkanal(self):
        cog = self.bot.get_cog("Gemeinsam")

        def person(uid, taub=False):
            return MagicMock(id=uid, bot=False, voice=SimpleNamespace(self_deaf=taub, deaf=False))
        voll = MagicMock(id=1, members=[person(1), person(2), person(3, taub=True)])
        allein = MagicMock(id=2, members=[person(4)])
        server = MagicMock(voice_channels=[voll, allein], afk_channel=None)
        with patch.object(type(self.bot), "server", server):
            await cog.sprachkanaele.coro(cog)
        self.assertEqual(set(zustand.daten["lernzeit"]), {"1", "2"})

