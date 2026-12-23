"""Fachquiz und Adventkalender. Beide teilen sich den Befehl !antwort."""
import logging
from datetime import time as uhrzeit

import discord
from discord.ext import commands, tasks

import adventkalender as advent
import quiz
from cogs.xp import MEDAILLEN, anzeigename
from konfig import ADVENT_CHANNEL_ID
from moodlecoins import COINS_QUIZ, add_moodlecoins
from utils import buche_quiz, quiz_rangliste
from zeit import TZ, heute
from zustand import darf_xp_bekommen, daten, speichern

QUIZ_XP = 25


class Quiz(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self):
        self.advent_task.start()

    async def cog_unload(self):
        self.advent_task.cancel()

    # ---- Fachquiz ----------------------------------------------------------------------

    @commands.hybrid_command(name="quiz")
    async def quiz_befehl(self, ctx, *, kategorie: str | None = None):
        """Stellt eine Quizfrage, auf Wunsch aus einem bestimmten Fach."""
        await ctx.send(quiz.stelle_frage(ctx.channel.id, kategorie))

    @commands.hybrid_command()
    async def quizkategorien(self, ctx):
        """Zeigt alle Fächer im Quiz."""
        await ctx.send("📚 Quiz-Fächer: " + ", ".join(quiz.kategorien()) + "\nZum Beispiel `!quiz Chemie`.")

    @commands.hybrid_command()
    @commands.guild_only()
    async def quizrang(self, ctx):
        """Zeigt die Quiz-Rangliste."""
        rang = quiz_rangliste(daten["quiz_stats"])
        if not rang:
            await ctx.send("📭 Es hat noch niemand eine Quizfrage beantwortet. Los geht es mit `!quiz`.")
            return
        zeilen = [f"{MEDAILLEN.get(i, f'**#{i}**')} {anzeigename(ctx.guild, uid)}: "
                  f"{richtig} von {versuche} richtig ({quote:.0f} %)"
                  for i, (uid, richtig, versuche, quote) in enumerate(rang, 1)]
        await ctx.send(embed=discord.Embed(title="🧠 Quiz-Rangliste", description="\n".join(zeilen),
                                           color=discord.Color.gold()))

    @commands.hybrid_command()
    async def antwort(self, ctx, *, text: str):
        """Beantwortet die offene Quizfrage oder das Quiz-Türchen."""
        if quiz.ist_auswahl(ctx.channel.id, text.strip()):
            await self._quiz_antwort(ctx, int(text))
        else:
            await self._advent_antwort(ctx, text)

    async def _quiz_antwort(self, ctx, nummer: int):
        uid = str(ctx.author.id)
        ergebnis = quiz.antworte(ctx.channel.id, uid, nummer)
        if ergebnis == "schon":
            await ctx.send("⏳ Du hattest bei dieser Frage schon einen Versuch.")
            return
        buche_quiz(daten["quiz_stats"], uid, ergebnis == "richtig")
        speichern()
        if ergebnis == "falsch":
            await ctx.send("❌ Leider falsch. Die Frage bleibt für die anderen offen.")
            return
        text = "✅ Richtig!"
        if darf_xp_bekommen(uid, "quiz"):
            add_moodlecoins(uid, COINS_QUIZ)
            text += f" **+{QUIZ_XP} XP** und **+{COINS_QUIZ} MoodleCoins** für die erste richtige Antwort heute."
            await ctx.send(text)
            if ctx.guild:
                await self.bot.get_cog("XP").vergib(ctx.author, ctx.channel, QUIZ_XP, "quiz")
            return
        await ctx.send(text)

    # ---- Adventkalender ----------------------------------------------------------------

    async def _advent_antwort(self, ctx, text: str):
        ergebnis, coins = advent.beantworte(daten, str(ctx.author.id), heute(), text)
        if ergebnis == "kein_quiz":
            await ctx.send("⚠️ Hier ist gerade keine passende Frage offen. `!quiz` stellt eine neue.")
        elif ergebnis == "falsch":
            await ctx.send("❌ Leider falsch. Versuch es noch einmal!")
        elif ergebnis == "schon":
            await ctx.send("✅ Stimmt, aber dieses Türchen hast du heute schon gelöst.")
        else:
            stand = add_moodlecoins(ctx.author.id, coins)
            await ctx.send(f"✅ Richtig! **+{coins} MoodleCoins** (Stand: {stand})")

    @commands.hybrid_command(aliases=["türchen"])
    async def tuerchen(self, ctx):
        """Öffnet das heutige Türchen im Adventkalender."""
        inhalt = advent.tuerchen(heute())
        if inhalt is None:
            await ctx.send("🎄 Der Adventkalender ist vom 1. bis 24. Dezember offen.")
            return
        text = f"🎁 **Türchen {heute().day}**\n{inhalt['text']}"
        coins = advent.oeffne(daten, str(ctx.author.id), heute())
        if coins:
            text += f"\n💰 **+{coins} MoodleCoins** (Stand: {add_moodlecoins(ctx.author.id, coins)})"
        speichern()
        await ctx.send(text)

    @tasks.loop(time=uhrzeit(hour=8, tzinfo=TZ))
    async def advent_task(self):
        inhalt = advent.tuerchen(heute())
        kanal = self.bot.get_channel(ADVENT_CHANNEL_ID)
        if inhalt is None or kanal is None:
            return
        try:
            await kanal.send(f"🎁 **Türchen {heute().day}** ist offen!\n{inhalt['text']}\n"
                             "_Mit `!tuerchen` holst du dir die Belohnung._")
        except discord.HTTPException:
            logging.exception("Türchen konnte nicht gepostet werden")

    @advent_task.before_loop
    async def vor_advent_task(self):
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot):
    await bot.add_cog(Quiz(bot))
