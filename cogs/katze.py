"""Die virtuelle Katze. Die Regeln stehen in katze.py."""
import discord
from discord.ext import commands

import dienste
import katze as regeln


class Katze(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command()
    async def fuettern(self, ctx):
        """Füttert deine Katze (dreimal am Tag)."""
        await ctx.send(dienste.katze_pflegen(str(ctx.author.id), "fuettern"))

    @commands.hybrid_command()
    async def streicheln(self, ctx):
        """Streichelt deine Katze (alle zwei Stunden)."""
        await ctx.send(dienste.katze_pflegen(str(ctx.author.id), "kuscheln"))

    @commands.hybrid_command()
    async def spielen(self, ctx):
        """Spielt mit deiner Katze (einmal in der Stunde)."""
        await ctx.send(dienste.katze_pflegen(str(ctx.author.id), "spielen"))

    @commands.hybrid_command()
    async def arzt(self, ctx):
        """Bringt deine kranke Katze zum Tierarzt."""
        await ctx.send(dienste.katze_zum_arzt(str(ctx.author.id)))

    @commands.hybrid_command()
    async def status(self, ctx):
        """Zeigt, wie es deiner Katze geht."""
        katze = dienste.meine_katze(str(ctx.author.id))
        phase, tage = regeln.alter(katze)
        satt = sum(katze["fuettern"].values())
        embed = discord.Embed(title=f"🐱 {katze.get('name') or 'Katze'} von {ctx.author.display_name}", color=discord.Color.orange(),
                              description=regeln.EVENT_TEXT.get(katze["event"]))
        embed.add_field(name="Alter", value=f"{phase}, {tage} Tage")
        embed.add_field(name="Gesundheit", value="gesund" if katze["gesund"] else "krank, bitte `!arzt`")
        embed.add_field(name="Gefüttert", value=f"{satt} von {regeln.MAX_FUTTER} heute")
        embed.add_field(name="Gerade", value="schläft 😴" if regeln.schlaeft(katze) else "wach")
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Katze(bot))
