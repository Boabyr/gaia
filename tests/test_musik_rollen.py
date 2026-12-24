"""Musik im Sprachkanal und Rollen-Scan."""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord

import musik
import rollen
import ytdlp
from fehler import GehtNicht
from tests.basis import Basis, mitglied, server
from zustand import daten

A, B, C = "aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"


class Regeln(unittest.TestCase):
    def test_links(self):
        for link in (A, f"https://youtu.be/{A}?t=3", f"<https://www.youtube.com/watch?v={A}&list=x>",
                     f"music.youtube.com/watch?v={A}", f"https://youtube.com/shorts/{A}"):
            self.assertEqual(musik.video_id(link), A)
        for link in ("", None, "https://boese.test/watch?v=" + A, "https://youtube.com/watch", "http://[", "youtube.com/@x"):
            with self.assertRaises(GehtNicht):
                musik.video_id(link)

    def test_reihum_nach_person(self):
        s = musik.Spieler()
        for uid, vid in (("1", A), ("1", B), ("2", C)):
            s.dazu(uid, vid)
        self.assertEqual([e["vid"] for e in s.reihenfolge()], [A, C, B])
        self.assertEqual([s.naechstes({})["vid"] for _ in range(3)], [A, C, B])
        self.assertIsNone(s.naechstes({}))

    def test_abstimmung(self):
        self.assertEqual([musik.noetige_stimmen(n) for n in (0, 1, 2, 3, 5)], [1, 1, 2, 2, 3])
        s = musik.Spieler()
        s.starte({"vid": A, "von": "1"}, 100)
        self.assertFalse(s.stimme("2", {"1", "2", "3"}, False))
        self.assertTrue(s.stimme("3", {"1", "2", "3"}, False))
        self.assertFalse(s.genug_stimmen({"1", "2"}))       # 3 ist gegangen
        self.assertTrue(s.stimme("1", {"1", "2"}, False))   # eigener Wunsch

    def test_pause_und_position(self):
        uhr = [0.0]
        s = musik.Spieler(lambda: uhr[0])
        s.starte({"vid": A, "von": "1"}, 100)
        uhr[0] = 10
        s.pausiere()
        uhr[0] = 50
        self.assertEqual(s.position(), 10)
        s.setze_fort()
        uhr[0] = 55
        self.assertEqual(s.position(), 15)

    def test_sammlung_behaelt_sterne(self):
        sammlung = {}
        with patch("musik.SAMMLUNG_MAX", 2):
            for i, vid in enumerate((A, B, C)):
                musik.merke(sammlung, vid, "1", None, str(i))
                sammlung[vid]["stern"] = vid == A
        self.assertEqual(set(sammlung), {A, C})


class ImSprachkanal(Basis):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.leute = [mitglied(1, "Ada"), mitglied(2, "Ben"), mitglied(3, "Cleo")]
        self.server = server(*self.leute)
        self.server.voice_client = None
        p = patch.object(type(self.bot), "server", self.server)
        p.start()
        self.addCleanup(p.stop)
        self.kanal, self.anderer = (MagicMock(id=i, members=[], guild=self.server) for i in (50, 51))
        self.kanal.name, self.anderer.name = "Lernkanal", "Pause"
        for k in (self.kanal, self.anderer):
            k.connect = AsyncMock(side_effect=lambda k=k, **_: self.verbinde(k))
        for m in self.leute:
            self.setze(m, self.kanal)
        self.cog = self.bot.get_cog("Jukebox")
        self.ton = AsyncMock(side_effect=lambda vid: {"url": "http://x", "titel": f"Titel {vid[0]}", "dauer": 100})
        for ziel, wert in (("ytdlp.hole_ton", self.ton), ("ytdlp.aktualisiere", AsyncMock(return_value=False)),
                           ("cogs.jukebox.hole_titel", AsyncMock(return_value=None)),
                           ("cogs.jukebox.tonquelle", MagicMock())):
            p = patch(ziel, wert)
            p.start()
            self.addCleanup(p.stop)
        self.uhr = [100.0]
        self.cog.spieler.uhr = lambda: self.uhr[0]

    def setze(self, m, kanal):
        if m.voice and not isinstance(m.voice, MagicMock):
            m.voice.channel.members.remove(m)
        m.voice = SimpleNamespace(channel=kanal) if kanal else None
        if kanal:
            kanal.members.append(m)

    def verbinde(self, kanal):
        vc = self.server.voice_client = MagicMock(channel=kanal)
        vc.is_connected.return_value = True
        vc.disconnect = AsyncMock(side_effect=lambda **_: setattr(self.server, "voice_client", None))

    async def tu(self, wer, was, wert=None):
        text = await self.cog.tu(self.leute[wer - 1], was, wert)
        await self.ruhig()
        return text

    async def ruhig(self):
        while self.cog._aufgaben:
            await asyncio.gather(*self.cog._aufgaben)
            await asyncio.sleep(0)

    async def zu_ende(self, nach=100):
        self.uhr[0] += nach
        self.cog._zu_ende(self.cog.spieler.aktuell["kennung"], None)
        await self.ruhig()

    def laeuft(self):
        s = self.cog.stand("1")["laeuft"]
        return s and s["vid"]

    async def test_abend(self):
        await self.tu(1, "dazu", f"https://youtu.be/{A}")
        self.assertEqual(self.laeuft(), A)
        await self.tu(1, "dazu", B)
        await self.tu(2, "dazu", C)
        with self.assertRaises(GehtNicht):
            await self.tu(2, "weg", B)
        self.assertIn("1 von 2", await self.tu(2, "naechstes"))
        await self.tu(3, "naechstes")
        self.assertEqual(self.laeuft(), C)      # reihum: Ben ist vor Adas zweitem Wunsch dran
        await self.tu(1, "pause")
        self.assertTrue(self.cog.stand("1")["pausiert"])
        await self.tu(1, "weiter")
        await self.zu_ende()
        self.assertEqual(self.laeuft(), B)
        await self.zu_ende()
        self.assertIsNone(self.laeuft())
        self.assertEqual(daten["musik"][A]["titel"], "Titel a")
        await self.tu(1, "stern", A)
        await self.tu(1, "auswahl", True)
        self.assertEqual((self.laeuft(), self.cog.stand("1")["laeuft"]["von"]), (A, "gaia"))
        await self.tu(1, "stopp")
        self.assertIsNone(self.server.voice_client)

    async def test_nur_im_selben_kanal(self):
        self.setze(self.leute[2], None)
        with self.assertRaises(GehtNicht):
            await self.tu(3, "dazu", A)
        await self.tu(1, "dazu", A)
        self.setze(self.leute[2], self.anderer)
        with self.assertRaisesRegex(GehtNicht, "Lernkanal"):
            await self.tu(3, "dazu", B)
        self.assertFalse(self.cog.stand("3")["dabei"])

    async def test_kein_ton_gibt_auf(self):
        self.ton.side_effect = ytdlp.TonFehler("YouTube antwortet nicht.")
        await self.tu(1, "dazu", A)
        self.assertIsNone(self.laeuft())
        self.assertIn("YouTube antwortet nicht", self.cog.stand("1")["hinweis"])
        self.ton.side_effect = lambda vid: {"url": "http://x", "titel": "T", "dauer": 100}
        daten["musik"][A]["stern"] = True
        await self.tu(1, "auswahl", True)
        for _ in range(5):          # FFmpeg bekommt nie Ton: nicht endlos weiterversuchen
            self.assertEqual(self.laeuft(), A)
            await self.zu_ende(nach=1)
        self.assertIsNone(self.laeuft())

    async def test_leerer_kanal(self):
        await self.tu(1, "dazu", A)
        for m in self.leute:
            self.setze(m, None)
        with patch("cogs.jukebox.time.monotonic", return_value=1000):
            await self.cog.aufpasser.coro(self.cog)
        self.assertIsNotNone(self.server.voice_client)
        with patch("cogs.jukebox.time.monotonic", return_value=1121):
            await self.cog.aufpasser.coro(self.cog)
        self.assertIsNone(self.server.voice_client)
        self.assertIsNone(self.laeuft())

    async def test_kein_zutritt(self):
        self.kanal.connect.side_effect = discord.ClientException()
        with self.assertRaisesRegex(GehtNicht, "Verbinden"):
            await self.tu(1, "dazu", A)
        self.assertEqual(self.cog.spieler.schlange, [])

    async def test_befehl(self):
        c = self.ctx()
        c.author, c.defer = self.leute[0], AsyncMock()
        await self.ruf("musik dazu", c, link=A)
        await self.ruhig()
        await self.ruf("musik", c)
        self.assertIn("Titel a", c.send.await_args.kwargs["embed"].description)


class Rollen(Basis):
    def baue(self, *liste):
        s = server(mitglied(1, "Ada", admin=True), rollen=[self.rolle("@everyone"), *liste])
        for r in s.roles:
            r.guild = s
        s.name, s.id, s.member_count, s.channels = "Schule", 1, 1, []
        s.me.guild_permissions = discord.Permissions(manage_roles=True)
        return s

    async def test_scan_und_zuordnen(self):
        mathe, chemie = self.rolle("📐 Mathe"), self.rolle("Chemie")
        chef = self.rolle("Physik", ban_members=True)
        hoch = self.rolle("VIP")
        hoch.is_assignable.return_value = False
        s = self.baue(mathe, chemie, chef, hoch)
        braucht = {b["name"]: b for b in rollen.scanne(s)["braucht"]}
        self.assertEqual(braucht["Chemie"]["rolle"], str(chemie.id))
        self.assertEqual(braucht["Mathematik"]["vorschlag"]["name"], "📐 Mathe")
        self.assertIn("Moderation", braucht["Physik"]["problem"])
        self.assertIn("steht über", braucht["VIP"]["problem"])
        self.assertIsNone(braucht["Musik"]["vorschlag"])

        for falsch in (str(chef.id), str(hoch.id), str(s.roles[0].id), "7"):
            with self.assertRaises(GehtNicht):
                rollen.ordne_zu(s, "Mathematik", falsch)
        with self.assertRaises(GehtNicht):
            rollen.ordne_zu(s, "Quatsch", str(mathe.id))
        rollen.ordne_zu(s, "Mathematik", str(mathe.id))
        self.assertIs(rollen.finde(s, "Mathematik"), mathe)
        rollen.ordne_zu(s, "Mathematik", "")
        self.assertIsNone(rollen.finde(s, "Mathematik"))

    async def test_einrichten(self):
        s = self.baue(self.rolle("📐 Mathe"), self.rolle("VIP"))
        s.create_role, s.create_text_channel = AsyncMock(), AsyncMock(return_value=MagicMock(mention="#bot-log"))
        gesperrt = MagicMock(guild=s)
        gesperrt.name = "bot-log"
        gesperrt.permissions_for.return_value = discord.Permissions.none()
        offen = MagicMock(guild=s)
        offen.name = "bot-log"
        offen.permissions_for.return_value = discord.Permissions(view_channel=True, send_messages=True)
        s.text_channels = [gesperrt, offen]     # der offene darf das Protokoll nie bekommen
        c = self.ctx()
        c.guild, c.defer = s, AsyncMock()
        with patch.object(type(self.bot), "server", s), patch.object(self.bot, "get_channel", return_value=gesperrt):
            self.assertIn("Kanäle verwalten", await self.ruf("einrichten", c))
            s.create_text_channel.assert_not_awaited()
            namen = {a.kwargs["name"] for a in s.create_role.await_args_list}
            self.assertTrue({"Chemie", "Physik", "Musik", "Goldene Tafel"} <= namen)
            self.assertFalse({"Mathematik", "VIP"} & namen)      # ähnlich oder schon da
            for a in s.create_role.await_args_list:
                self.assertEqual(a.kwargs["permissions"].value, 0)

            s.me.guild_permissions = discord.Permissions(manage_roles=True, manage_channels=True)
            self.assertIn("#bot-log", await self.ruf("einrichten", c))
            sicht = s.create_text_channel.await_args.kwargs["overwrites"]
            self.assertEqual((sicht[s.default_role].view_channel, sicht[s.me].view_channel), (False, True))

            s.create_text_channel.reset_mock()
            gesperrt.permissions_for.return_value = discord.Permissions(send_messages=True)
            await self.ruf("einrichten", c)
            s.create_text_channel.assert_not_awaited()

    async def test_bericht_und_befehl(self):
        s = self.baue(self.rolle("Chemie", speak=True), self.rolle("Lehr|kraft", administrator=True))
        text = rollen.bericht(s)
        self.assertIn("Lehr\\|kraft", text)
        self.assertIn("Administrator (alles)", text)
        self.assertIn("Audit-Log einsehen", text)       # fehlt Gaia
        self.assertNotIn("Ada", text)
        c = self.ctx()
        c.guild = s
        p = patch("zustand.DATEN_ORDNER", self.tmp.name)
        p.start()
        self.addCleanup(p.stop)
        await self.ruf("rollenscan", c)
        self.assertEqual(c.send.await_args.kwargs["file"].filename, "rollen-scan.md")
        with open(self.tmp.name + "/rollen-scan.md", encoding="utf-8") as f:
            self.assertEqual(f.read(), text)
        self.assertIn("✅ **Chemie**", c.send.await_args.kwargs["embeds"][0].description)


if __name__ == "__main__":
    unittest.main()
