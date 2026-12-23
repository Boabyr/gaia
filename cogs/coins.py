"""MoodleCoins und Shop."""
import discord
from discord.ext import commands

from moodlecoins import add_moodlecoins, get_moodlecoins, spend_moodlecoins
from shop import get_item, list_items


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
        item = get_item(artikel)
        if item is None:
            await ctx.send("❌ Diesen Artikel gibt es nicht. `!shop` zeigt das Angebot.")
            return
        rolle = discord.utils.get(ctx.guild.roles, name=item["name"])
        if rolle is None:
            await ctx.send(f"⚠️ Die Rolle **{item['name']}** gibt es am Server noch nicht. Du hast nichts bezahlt.")
            return
        if rolle in ctx.author.roles:
            await ctx.send(f"✅ Die Rolle **{rolle.name}** hast du schon.")
            return
        if not spend_moodlecoins(ctx.author.id, item["price"]):
            await ctx.send(f"❌ Das kostet {item['price']} MoodleCoins, du hast {get_moodlecoins(ctx.author.id)}.")
            return
        try:
            await ctx.author.add_roles(rolle, reason="Im Shop gekauft")
        except discord.HTTPException as e:
            add_moodlecoins(ctx.author.id, item["price"])
            print(f"⚠️ Shop: Rolle {rolle.name} nicht vergeben: {e}")
            await ctx.send("⚠️ Ich darf diese Rolle nicht vergeben. Du hast nichts bezahlt.")
            return
        await ctx.send(f"✅ Du hast die Rolle **{rolle.name}** für {item['price']} MoodleCoins gekauft!")


async def setup(bot: commands.Bot):
    await bot.add_cog(Coins(bot))
