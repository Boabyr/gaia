"""Bot ohne Verbindung zu Discord: Start, Hilfe und die wichtigsten Abläufe."""
import re
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

import hilfe
import main
import moodlecoins
import zustand


class BotTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        zustand.daten.clear()
        zustand.starten(self.tmp.name)
        self.bot = main.GaiaBot()
        self.bot.loop = MagicMock()
        # Hintergrund-Aufgaben warten auf eine Anmeldung, die es hier nicht gibt
        with patch("discord.ext.tasks.Loop.start"):
            await self.bot.setup_hook()
        self.bot._connection.user = SimpleNamespace(id=999)

    async def asyncTearDown(self):
        await self.bot.close()
        self.tmp.cleanup()

    def ctx(self, uid=1, rollen=(), server_rollen=()):
        autor = MagicMock(id=uid, mention=f"<@{uid}>", bot=False, display_name="Test")
        autor.roles, autor.add_roles = list(rollen), AsyncMock()
        return MagicMock(author=autor, send=AsyncMock(), channel=MagicMock(id=5, send=AsyncMock()),
                         guild=MagicMock(roles=list(server_rollen)))

    def nachricht(self, text, uid=1):
        c = self.ctx(uid)
        c.guild.id = 1
        return MagicMock(content=text, author=c.author, guild=c.guild, channel=c.channel, delete=AsyncMock())

    @staticmethod
    def rolle(name):
        rolle = MagicMock()
        rolle.name = name
        return rolle

    async def ruf(self, name, ctx, *args, **kwargs):
        befehl = self.bot.get_command(name)
        await befehl.callback(befehl.cog, ctx, *args, **kwargs)
        return ctx.send.await_args.args[0] if ctx.send.await_args.args else None

    async def test_hilfe_und_befehle_stimmen_ueberein(self):
        text = "\n".join(sum(hilfe.BEREICHE.values(), []) + hilfe.ADMIN)
        beworben = set(re.findall(r"`!([\wäöüß]+)", text))
        vorhanden = {c.name for c in self.bot.commands}
        self.assertEqual(beworben, vorhanden - {"hilfe"})

    async def test_slash_befehle(self):
        slash = {c.name: c for c in self.bot.tree.get_commands()}
        self.assertEqual({c.name for c in self.bot.commands} - set(slash), {"umfrage"})
        self.assertLessEqual(len(slash), 100)
        for c in slash.values():
            self.assertNotEqual(c.description, "…", f"/{c.name} hat keine Beschreibung")
            c.to_dict(self.bot.tree)

    async def test_admin_befehle_sind_geschuetzt(self):
        for c in self.bot.commands:
            geschuetzt = any("has_permissions" in p.__qualname__ for p in c.checks)
            self.assertEqual(geschuetzt, c.name in main.ADMIN_RECHTE, c.name)

    async def test_nachricht_belohnt_und_befehl_laeuft_einmal(self):
        kern = self.bot.get_cog("Kern")
        with patch.object(self.bot, "process_commands", AsyncMock()) as befehle:
            await kern.on_message(self.nachricht("Hallo zusammen"))
            await kern.on_message(self.nachricht("noch etwas"))      # innerhalb einer Minute
            await kern.on_message(self.nachricht("!coins", uid=2))   # Befehl bringt nichts
        self.assertEqual(befehle.await_count, 3)
        self.assertEqual(moodlecoins.get_moodlecoins(1), 1)
        self.assertEqual(moodlecoins.get_moodlecoins(2), 0)
        self.assertEqual(zustand.daten["user_activity"]["1"]["messages"], 2)

    async def test_befehle_gehen_trotz_fehler_bei_belohnung(self):
        kern = self.bot.get_cog("Kern")
        with patch.object(self.bot, "process_commands", AsyncMock()) as befehle, \
                patch("cogs.kern.zaehle", side_effect=RuntimeError), self.assertLogs(level="ERROR"):
            await kern.on_message(self.nachricht("Hallo"))
        befehle.assert_awaited_once()

    async def test_verbotswort(self):
        zustand.daten["verbotsworte"].append("mist")
        kern = self.bot.get_cog("Kern")
        with patch.object(self.bot, "process_commands", AsyncMock()) as befehle:
            schlecht, gut = self.nachricht("So ein Mist!"), self.nachricht("Der Misthaufen")
            await kern.on_message(schlecht)
            await kern.on_message(gut)
        schlecht.delete.assert_awaited_once()
        gut.delete.assert_not_awaited()
        befehle.assert_awaited_once()

    async def test_kaufen(self):
        vip = self.rolle("VIP")
        c = self.ctx(server_rollen=[vip])
        self.assertIn("50", await self.ruf("buy", c, "rolle_vip"))
        moodlecoins.add_moodlecoins(1, 60)
        await self.ruf("buy", c, "rolle_vip")
        c.author.add_roles.assert_awaited_once()
        self.assertEqual(moodlecoins.get_moodlecoins(1), 10)

    async def test_kauf_kostet_nichts_wenn_rolle_nicht_geht(self):
        moodlecoins.add_moodlecoins(1, 60)
        await self.ruf("buy", self.ctx(), "rolle_vip")  # Rolle fehlt am Server
        c = self.ctx(server_rollen=[self.rolle("VIP")])
        c.author.add_roles.side_effect = discord.Forbidden(MagicMock(status=403), "nein")
        await self.ruf("buy", c, "rolle_vip")
        self.assertEqual(moodlecoins.get_moodlecoins(1), 60)

    async def test_antwort_trennt_quiz_und_advent(self):
        import quiz
        from datetime import date
        with patch("cogs.quiz.heute", return_value=date(2026, 12, 4)):
            c = self.ctx()
            await self.ruf("quiz", c, kategorie="Physik")
            self.assertIn("Stand: 5", await self.ruf("antwort", c, text="24"))  # Türchen
            text = await self.ruf("antwort", c, text=str(quiz._offen[5]["richtig"]))
        self.assertIn("Richtig", text)
        self.assertEqual(moodlecoins.get_moodlecoins(1), 10)
        self.assertEqual(zustand.daten["user_xp"]["1"], 25)

    async def test_levelaufstieg_mit_orden(self):
        c = self.ctx()
        bronze, silber = self.rolle("Bronzene Kreide"), self.rolle("Silberne Kreide")
        c.author.guild.roles, c.author.roles, c.author.remove_roles = [bronze, silber], [bronze], AsyncMock()
        await self.bot.get_cog("XP").vergib(c.author, c.channel, 20000, "admin")
        self.assertIn("Silberne Kreide", c.channel.send.await_args.args[0])
        c.author.remove_roles.assert_awaited_once_with(bronze, reason="Höherer Level-Orden")

    async def test_alle_einfachen_befehle_antworten(self):
        for name in ("coins", "shop", "xp", "profil", "leaderboard", "daily", "status", "fuettern",
                     "streicheln", "spielen", "arzt", "tuerchen", "quizkategorien", "quizrang", "orakel",
                     "würfeln", "kompliment", "keks", "film", "feiertage", "naechste_ereignisse",
                     "abwesenheiten", "hilfe", "verbot_liste"):
            c = self.ctx()
            await self.ruf(name, c)
            c.send.assert_awaited()

    async def test_fehlermeldungen(self):
        c = self.ctx()
        await self.bot.get_cog("Kern").on_command_error(c, commands.MissingPermissions(["administrator"]))
        self.assertIn("Rechte", c.send.await_args.args[0])
        c = self.ctx()
        await self.bot.get_cog("Kern").on_command_error(c, commands.CommandNotFound())
        c.send.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
