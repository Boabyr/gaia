"""Die virtuelle Katze. Die Regeln stehen in katze.py."""
import discord
from discord.ext import commands

import katze as regeln
from moodlecoins import add_moodlecoins, get_moodlecoins, spend_moodlecoins
from zustand import daten, speichern


class Katze(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _pflege(self, ctx, aktion: str, text: str):
        katze = regeln.hole(daten["katzen"], str(ctx.author.id))
        try:
            coins = regeln.pflege(katze, aktion)
        except regeln.KatzeWillNicht as grund:
            speichern()
            await ctx.send(str(grund))
            return
        stand = add_moodlecoins(ctx.author.id, coins)
        await ctx.send(f"🐾 {text} (+{coins} MoodleCoins, Stand: {stand})")

    @commands.hybrid_command()
    async def fuettern(self, ctx):
        """Füttert deine Katze (dreimal am Tag)."""
        await self._pflege(ctx, "fuettern", "Deine Katze hat gefressen und schnurrt zufrieden.")

    @commands.hybrid_command()
    async def streicheln(self, ctx):
        """Streichelt deine Katze (alle zwei Stunden)."""
        await self._pflege(ctx, "kuscheln", "Deine Katze schnurrt glücklich.")

    @commands.hybrid_command()
    async def spielen(self, ctx):
        """Spielt mit deiner Katze (einmal in der Stunde)."""
        await self._pflege(ctx, "spielen", "Deine Katze spielt fröhlich mit dir.")

    @commands.hybrid_command()
    async def arzt(self, ctx):
        """Bringt deine kranke Katze zum Tierarzt."""
        katze = regeln.hole(daten["katzen"], str(ctx.author.id))
        if katze["gesund"]:
            speichern()
            await ctx.send("🐱 Deine Katze ist gesund und braucht keinen Arzt.")
            return
        if not spend_moodlecoins(ctx.author.id, regeln.ARZT_KOSTEN):
            speichern()
            await ctx.send(f"❌ Der Tierarzt kostet {regeln.ARZT_KOSTEN} MoodleCoins, "
                           f"du hast {get_moodlecoins(ctx.author.id)}.")
            return
        regeln.heile(katze)
        speichern()
        await ctx.send(f"🩺 Deine Katze ist wieder gesund! (−{regeln.ARZT_KOSTEN} MoodleCoins)")

    @commands.hybrid_command()
    async def status(self, ctx):
        """Zeigt, wie es deiner Katze geht."""
        katze = regeln.hole(daten["katzen"], str(ctx.author.id))
        speichern()
        phase, tage = regeln.alter(katze)
        satt = sum(katze["fuettern"].values())
        embed = discord.Embed(title=f"🐱 Katze von {ctx.author.display_name}", color=discord.Color.orange(),
                              description=regeln.EVENT_TEXT.get(katze["event"]))
        embed.add_field(name="Alter", value=f"{phase}, {tage} Tage")
        embed.add_field(name="Gesundheit", value="gesund" if katze["gesund"] else "krank, bitte `!arzt`")
        embed.add_field(name="Gefüttert", value=f"{satt} von {regeln.MAX_FUTTER} heute")
        embed.add_field(name="Gerade", value="schläft 😴" if regeln.schlaeft(katze) else "wach")
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Katze(bot))
