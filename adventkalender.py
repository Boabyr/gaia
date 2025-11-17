import discord
from discord.ext import commands, tasks
from datetime import datetime
import json
import os

from moodlecoins import add_moodlecoins

ADVENT_CHANNEL_ID = 1437519122043895949  # ← ersetzen durch deinen Channel
DATA_FILE = "adventkalender.json"

def lade_tuerchen(tag: int):
    """Lädt den Inhalt für ein bestimmtes Türchen aus der JSON-Datei."""
    if not os.path.exists(DATA_FILE):
        return None
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        daten = json.load(f)
    return daten.get(str(tag))

class AdventKalender(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.advent_post.start()

    def cog_unload(self):
        self.advent_post.cancel()

    @tasks.loop(hours=24)
    async def advent_post(self):
        now = datetime.now()
        if now.month == 12 and 1 <= now.day <= 24:
            tuerchen = lade_tuerchen(now.day)
            if tuerchen:
                channel = self.bot.get_channel(ADVENT_CHANNEL_ID)
                if channel:
                    await channel.send(f"🎁 **Türchen {now.day}**\n{tuerchen['text']}")

    @advent_post.before_loop
    async def before_advent_post(self):
        await self.bot.wait_until_ready()

    @commands.command(name="tuerchen")
    async def tuerchen_command(self, ctx):
        """Öffnet das heutige Türchen manuell und vergibt Coins."""
        now = datetime.now()
        if not (now.month == 12 and 1 <= now.day <= 24):
            await ctx.send("🎄 Der Adventkalender ist nur vom 1. bis 24. Dezember aktiv.")
            return

        tuerchen = lade_tuerchen(now.day)
        if not tuerchen:
            await ctx.send("🚫 Heute gibt es kein Türchen.")
            return

        await ctx.send(f"🎁 **Türchen {now.day}**\n{tuerchen['text']}")

        # Coins vergeben
        coins = add_moodlecoins(ctx.author.id, tuerchen.get("reward", 0), reason=f"advent_{tuerchen['type']}")
        if tuerchen.get("reward", 0) > 0:
            await ctx.send(f"💰 Du hast {tuerchen['reward']} MoodleCoins erhalten! (Stand: {coins})")

    @commands.command(name="antwort")
    async def antwort_command(self, ctx, *, user_answer: str):
        """Prüft Antworten für Quiz-Türchen."""
        now = datetime.now()
        tuerchen = lade_tuerchen(now.day)
        if not tuerchen or tuerchen["type"] != "quiz":
            await ctx.send("❌ Heute gibt es kein Quiz-Türchen.")
            return

        richtige_antwort = tuerchen["answer"].lower()
        if user_answer.lower() == richtige_antwort:
            coins = add_moodlecoins(ctx.author.id, tuerchen["reward"], reason="quiz")
            await ctx.send(f"✅ Richtig! Du erhältst {tuerchen['reward']} MoodleCoins. (Stand: {coins})")
        else:
            await ctx.send("❌ Leider falsch – versuch es nochmal!")

# Setup-Funktion für den Bot
def setup(bot):
    bot.add_cog(AdventKalender(bot))
