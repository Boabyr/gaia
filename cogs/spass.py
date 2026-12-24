"""Kleine Befehle für zwischendurch."""
from discord.ext import commands

import sprueche


class Spass(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command()
    async def orakel(self, ctx):
        """Das Orakel blickt in deine Zukunft."""
        await ctx.send(sprueche.orakel())

    @commands.hybrid_command(name="würfeln", aliases=["wuerfeln", "würfel", "wuerfel"])
    async def wuerfeln(self, ctx):
        """Würfelt eine Zahl von 1 bis 6."""
        await ctx.send(sprueche.wuerfel())

    @commands.hybrid_command()
    async def kompliment(self, ctx):
        """Ein Kompliment für dich."""
        await ctx.send(sprueche.kompliment())

    @commands.hybrid_command()
    async def keks(self, ctx):
        """Ein Keks für dich."""
        await ctx.send(sprueche.keks())

    @commands.hybrid_command()
    async def film(self, ctx):
        """Ein Filmtipp rund um Schule, Wissenschaft und Musik."""
        await ctx.send(sprueche.film())


async def setup(bot: commands.Bot):
    await bot.add_cog(Spass(bot))
