"""Gaia ohne Verbindung zu Discord, für alle Tests mit Bot."""
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

import main
import zustand
from fehler import GehtNicht


class Basis(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        zustand.daten.clear()
        zustand.aufstiege.clear()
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
        autor.guild.roles = list(server_rollen)
        return MagicMock(author=autor, send=AsyncMock(), channel=MagicMock(id=5, send=AsyncMock()),
                         guild=MagicMock(roles=list(server_rollen)))

    def nachricht(self, text, uid=1):
        c = self.ctx(uid)
        c.guild.id = 1
        return MagicMock(content=text, author=c.author, guild=c.guild, channel=c.channel, delete=AsyncMock())

    @staticmethod
    def rolle(name, **rechte):
        rolle = MagicMock(id=abs(hash(name)) % 10**15 + 1, managed=False, members=[], position=1,
                          permissions=discord.Permissions(**rechte))
        rolle.name = name
        rolle.is_default.return_value = name == "@everyone"
        return rolle

    async def ruf(self, name, ctx, *args, **kwargs):
        befehl = self.bot.get_command(name)
        try:
            await befehl.callback(befehl.cog, ctx, *args, **kwargs)
        except GehtNicht as grund:
            await self.bot.get_cog("Kern").on_command_error(ctx, commands.CommandInvokeError(grund))
        return ctx.send.await_args.args[0] if ctx.send.await_args.args else None


def mitglied(uid, name, admin=False, rollen=()):
    m = MagicMock(id=uid, bot=False, display_name=name, mention=f"<@{uid}>")
    m.roles, m.add_roles, m.remove_roles = list(rollen), AsyncMock(), AsyncMock()
    m.guild_permissions = SimpleNamespace(administrator=admin, manage_messages=admin)
    m.is_timed_out.return_value = False
    return m


def server(*leute, rollen=()):
    s = MagicMock(members=list(leute), roles=list(rollen))
    s.get_member = lambda uid: next((m for m in leute if m.id == uid), None)
    for m in leute:
        m.guild = s
    return s
