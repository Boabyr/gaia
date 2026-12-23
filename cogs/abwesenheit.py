"""Abwesenheiten: eintragen, vorzeitig zurückmelden, Liste anzeigen."""
from discord.ext import commands

from abwesenheit import cmd_abwesend, cmd_zurueck, cmd_abwesenheit_liste
from zustand import daten, speichern


class Abwesenheit(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command()
    async def abwesend(self, ctx, tage: int, *, grund: str):
        """Trägt dich für ein paar Tage als abwesend ein."""
        await cmd_abwesend(ctx, tage, grund, daten, speichern)

    @commands.hybrid_command(name="zurück")
    async def zurueck(self, ctx):
        """Meldet dich vorzeitig zurück."""
        await cmd_zurueck(ctx, daten, speichern)

    @commands.hybrid_command()
    async def abwesenheiten(self, ctx):
        """Zeigt, wer gerade abwesend ist."""
        await cmd_abwesenheit_liste(ctx, daten)


async def setup(bot: commands.Bot):
    await bot.add_cog(Abwesenheit(bot))
