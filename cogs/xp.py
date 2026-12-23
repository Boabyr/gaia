"""XP, Level, Ranglisten, Profil und Tagesbonus."""
from typing import Literal

import discord
from discord.ext import commands

from konfig import level_rewards
from moodlecoins import COINS_TAGESBONUS, add_moodlecoins, get_moodlecoins
from utils import (get_level, get_profil_stats, get_title, titel_text, xp_summe,
                   zeitraum_grenzen)
from zeit import jetzt, nach_wien
from zustand import TAGESBONUS_XP, add_xp, daten, remove_xp, tagesbonus

MEDAILLEN = {1: "🥇", 2: "🥈", 3: "🥉"}


def anzeigename(guild, uid: str) -> str:
    member = guild.get_member(int(uid)) if guild else None
    return member.display_name if member else f"User {uid}"


class XP(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def vergib(self, member, channel, menge: int, quelle: str) -> int:
        """Bucht XP und meldet einen Aufstieg. Gibt die tatsächlich gebuchten XP zurück."""
        uid = str(member.id)
        vorher = daten["user_xp"].get(uid, 0)
        gebucht = add_xp(uid, menge, quelle)
        await self._pruefe_aufstieg(member, channel, vorher, vorher + gebucht)
        return gebucht

    async def _pruefe_aufstieg(self, member, channel, vorher: int, nachher: int) -> None:
        alt, neu = get_level(vorher), get_level(nachher)
        if neu <= alt:
            return
        text = f"🎉 {member.mention} erreicht **Level {neu}**: {get_title(neu)}!"
        orden = [name for level, name in level_rewards.items() if alt < level <= neu]
        if orden and await self._orden_verleihen(member, orden[-1]):
            text += f"\n🏅 Dafür gibt es einen Orden: **{orden[-1]}**"
        await channel.send(text)

    async def _orden_verleihen(self, member, name: str) -> bool:
        rolle = discord.utils.get(member.guild.roles, name=name)
        if rolle is None:
            return False
        alte = [r for r in member.roles if r.name in level_rewards.values() and r != rolle]
        try:
            await member.add_roles(rolle, reason="Level-Orden")
            if alte:
                await member.remove_roles(*alte, reason="Höherer Level-Orden")
        except discord.HTTPException as e:
            print(f"⚠️ Orden {name} nicht vergeben: {e}")
            return False
        return True

    @commands.hybrid_command()
    async def xp(self, ctx):
        """Zeigt deine XP und dein Level."""
        stats = get_profil_stats(str(ctx.author.id), daten)
        rest = f", noch {stats['verbleibend']} bis zum nächsten Level" if stats["verbleibend"] else ""
        await ctx.send(f"⭐ {ctx.author.mention}, du hast **{stats['xp']} XP**{rest}.\n"
                       f"Level {stats['level']}: **{stats['title']}**")

    @commands.hybrid_command()
    @commands.guild_only()
    async def profil(self, ctx, member: discord.Member | None = None):
        """Zeigt dein Profil oder das eines anderen Mitglieds."""
        member = member or ctx.author
        uid = str(member.id)
        stats = get_profil_stats(uid, daten)
        embed = discord.Embed(title=f"👤 Profil von {member.display_name}", color=discord.Color.green())
        embed.add_field(name="🏅 Level", value=f"{stats['level']}: **{stats['title']}**", inline=False)
        embed.add_field(name="⭐ XP", value=str(stats["xp"]))
        embed.add_field(name="📈 Nächstes Level",
                        value=f"noch {stats['verbleibend']} XP" if stats["verbleibend"] else "alle erreicht")
        embed.add_field(name="💰 MoodleCoins", value=str(get_moodlecoins(uid)))
        embed.add_field(name="💬 Nachrichten", value=str(stats["messages"]))
        embed.add_field(name="⌨️ Befehle", value=str(stats["commands"]))
        embed.add_field(name="🔥 Tage am Stück",
                        value=f"{stats['streak_aktuell']} (Rekord: {stats['streak_max']})")
        if stats["last_seen"]:
            embed.set_footer(text=f"Zuletzt aktiv: {nach_wien(stats['last_seen']):%d.%m.%Y %H:%M}")
        await ctx.send(embed=embed)

    @commands.hybrid_command()
    @commands.guild_only()
    async def leaderboard(self, ctx, zeitraum: Literal["alltime", "woche", "monat"] = "alltime"):
        """XP-Rangliste: insgesamt, diese Woche oder diesen Monat."""
        if zeitraum == "alltime":
            punkte, titel = daten["user_xp"], "insgesamt"
        else:
            von, bis = zeitraum_grenzen(zeitraum, jetzt())
            punkte = xp_summe(daten["xp_verlauf"], von, bis)
            titel = "diese Woche" if zeitraum == "woche" else "diesen Monat"
        rang = sorted(((u, p) for u, p in punkte.items() if p), key=lambda x: x[1], reverse=True)[:15]
        if not rang:
            await ctx.send("📭 Für diesen Zeitraum hat noch niemand XP gesammelt.")
            return
        zeilen = [f"{MEDAILLEN.get(i, f'**#{i}**')} {anzeigename(ctx.guild, uid)}: {xp} XP"
                  + (f", *{titel_text(xp)}*" if zeitraum == "alltime" else "")
                  for i, (uid, xp) in enumerate(rang, 1)]
        await ctx.send(embed=discord.Embed(title=f"🏆 Rangliste {titel}", description="\n".join(zeilen),
                                           color=discord.Color.gold()))

    @commands.hybrid_command(name="daily")
    async def daily(self, ctx):
        """Holt einmal am Tag XP und MoodleCoins ab."""
        uid = str(ctx.author.id)
        vorher = daten["user_xp"].get(uid, 0)
        menge = tagesbonus(uid)
        if not menge:
            await ctx.send("⏳ Deinen Tagesbonus hast du heute schon. Morgen gibt es den nächsten.")
            return
        add_moodlecoins(uid, COINS_TAGESBONUS)
        extra = f" ({menge - TAGESBONUS_XP} davon für deine Serie)" if menge > TAGESBONUS_XP else ""
        await ctx.send(f"🎁 {ctx.author.mention}: **+{menge} XP**{extra} und **+{COINS_TAGESBONUS} MoodleCoins**!")
        if ctx.guild:
            await self._pruefe_aufstieg(ctx.author, ctx.channel, vorher, vorher + menge)

    @commands.hybrid_command(name="addxp")
    @commands.has_permissions(administrator=True)
    async def addxp(self, ctx, member: discord.Member, menge: commands.Range[int, 1]):
        """Vergibt XP an ein Mitglied."""
        await self.vergib(member, ctx.channel, menge, "admin")
        await ctx.send(f"✅ {member.mention} bekommt {menge} XP.")

    @commands.hybrid_command(name="removexp")
    @commands.has_permissions(administrator=True)
    async def removexp(self, ctx, member: discord.Member, menge: commands.Range[int, 1]):
        """Zieht einem Mitglied XP ab."""
        remove_xp(str(member.id), menge)
        await ctx.send(f"✅ {member.mention} hat jetzt {daten['user_xp'][str(member.id)]} XP.")


async def setup(bot: commands.Bot):
    await bot.add_cog(XP(bot))
