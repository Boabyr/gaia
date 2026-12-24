"""Geburtstage & Feiertage sowie der tägliche Glückwunsch-/Erinnerungs-Task."""
import logging

import discord
from discord.ext import commands, tasks
from datetime import time as uhrzeit

from zeit import TZ
from zustand import daten, speichern, add_xp, darf_xp_bekommen
from geburtstage import (
    glueckwunsch_task, cmd_geburtstag_eintragen, cmd_geburtstag_loeschen,
    cmd_geburtstag_admin_eintragen, cmd_geburtstag_admin_loeschen,
    cmd_meingeburtstag, cmd_feiertage_liste, cmd_naechste_ereignisse
)
from konfig import GREETINGS_CHANNEL_ID


class Geburtstage(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.geburtstag_feiertag_task.start()

    async def cog_unload(self):
        self.geburtstag_feiertag_task.cancel()

    @commands.hybrid_group(fallback="eintragen", invoke_without_command=True)
    async def geburtstag(self, ctx, *, datum: str):
        """Trägt deinen Geburtstag ein (z. B. 24.12.)."""
        await cmd_geburtstag_eintragen(ctx, datum, daten, speichern)

    @geburtstag.command(name="loeschen")
    async def geburtstag_loeschen(self, ctx):
        """Löscht deinen Geburtstag."""
        await cmd_geburtstag_loeschen(ctx, daten, speichern)

    @commands.hybrid_command()
    @commands.has_permissions(administrator=True)
    async def geburtstag_admin(self, ctx, member: discord.Member, *, datum: str):
        """Trägt den Geburtstag eines Mitglieds ein."""
        await cmd_geburtstag_admin_eintragen(ctx, member, datum, daten, speichern)

    @commands.hybrid_command()
    @commands.has_permissions(administrator=True)
    async def geburtstag_admin_loeschen(self, ctx, member: discord.Member):
        """Löscht den Geburtstag eines Mitglieds."""
        await cmd_geburtstag_admin_loeschen(ctx, member, daten, speichern)

    @geburtstag.command(name="meiner")
    async def meingeburtstag(self, ctx):
        """Zeigt, welchen Geburtstag du eingetragen hast."""
        await cmd_meingeburtstag(ctx, daten)

    @commands.hybrid_command()
    async def feiertage(self, ctx):
        """Zeigt die österreichischen Feiertage."""
        await cmd_feiertage_liste(ctx)

    @commands.hybrid_command()
    async def naechste_ereignisse(self, ctx, tage: int = 7):
        """Zeigt Geburtstage und Feiertage der nächsten Tage."""
        await cmd_naechste_ereignisse(ctx, daten, tage)

    @tasks.loop(time=uhrzeit(hour=12, minute=0, tzinfo=TZ))
    async def geburtstag_feiertag_task(self):
        await glueckwunsch_task(self.bot, daten, add_xp, darf_xp_bekommen, GREETINGS_CHANNEL_ID)

    @geburtstag_feiertag_task.before_loop
    async def vor_geburtstag_feiertag_task(self):
        await self.bot.wait_until_ready()

    @geburtstag_feiertag_task.error
    async def geburtstag_feiertag_task_fehler(self, fehler: Exception):
        """Loop neu anwerfen: tasks.Loop endet bei einem Fehler sonst endgültig."""
        logging.error("geburtstag_feiertag_task abgestürzt, wird neu gestartet", exc_info=fehler)
        self.geburtstag_feiertag_task.restart()


async def setup(bot: commands.Bot):
    await bot.add_cog(Geburtstage(bot))
