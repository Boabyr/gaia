"""MoodleCoins und Shop."""
import discord
from discord.ext import commands

import rollen
from fehler import GehtNicht
from moodlecoins import add_moodlecoins, get_moodlecoins, spend_moodlecoins
from shop import get_item, list_items


async def kaufe(member, artikel: str) -> str:
    """Kauft für dieses Mitglied; bezahlt wird nur, wenn die Rolle auch ankommt."""
    item = get_item(artikel)
    if item is None:
        raise GehtNicht("❌ Diesen Artikel gibt es nicht. `!shop` zeigt das Angebot.")
    rolle = rollen.finde(member.guild, item["name"])
    if rolle is None:
        raise GehtNicht(f"⚠️ Die Rolle **{item['name']}** gibt es am Server noch nicht. Du hast nichts bezahlt.")
    if rolle in member.roles:
        raise GehtNicht(f"✅ Die Rolle **{rolle.name}** hast du schon.")
    if not spend_moodlecoins(member.id, item["price"]):
        raise GehtNicht(f"❌ Das kostet {item['price']} MoodleCoins, du hast {get_moodlecoins(member.id)}.")
    try:
        await rollen.vergib(member, rolle, "Im Shop gekauft")
    except (discord.HTTPException, GehtNicht) as e:
        add_moodlecoins(member.id, item["price"])
        print(f"⚠️ Shop: Rolle {rolle.name} nicht vergeben: {e}")
        raise GehtNicht("⚠️ Ich darf diese Rolle nicht vergeben. Du hast nichts bezahlt.") from None
    return f"✅ Du hast die Rolle **{rolle.name}** für {item['price']} MoodleCoins gekauft!"


class Coins(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command()
    async def coins(self, ctx):
        """Zeigt deinen MoodleCoin-Stand."""
        await ctx.send(f"💰 Du hast **{get_moodlecoins(ctx.author.id)} MoodleCoins**.")

    @commands.hybrid_command()
    async def shop(self, ctx):
        """Zeigt, was du für MoodleCoins kaufen kannst."""
        zeilen = [f"`{key}` **{i['name']}** ({i['price']} Coins)\n{i['description']}"
                  for key, i in list_items().items()]
        embed = discord.Embed(title="🛒 MoodleCoin-Shop", description="\n\n".join(zeilen),
                              color=discord.Color.green())
        embed.set_footer(text="Kaufen mit !buy <Artikel>")
        await ctx.send(embed=embed)

    @commands.hybrid_command()
    @commands.guild_only()
    async def buy(self, ctx, artikel: str):
        """Kauft einen Artikel aus dem Shop."""
        await ctx.send(await kaufe(ctx.author, artikel))


async def setup(bot: commands.Bot):
    await bot.add_cog(Coins(bot))
