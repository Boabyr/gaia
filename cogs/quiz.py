"""Fachquiz und Adventkalender. Beide teilen sich den Befehl !antwort."""
import logging
from datetime import time as uhrzeit

import discord
from discord.ext import commands, tasks

import adventkalender as advent
import dienste
import quiz
from cogs.xp import MEDAILLEN, anzeigename
from konfig import ADVENT_CHANNEL_ID
from utils import quiz_rangliste
from zeit import TZ, heute
from zustand import daten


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
            richtig, meldung = dienste.quiz_antworten(str(ctx.author.id), ctx.channel.id, int(text))
            await ctx.send(meldung if richtig else meldung + " Die Frage bleibt für die anderen offen.")
        else:
            await ctx.send(dienste.advent_antworten(str(ctx.author.id), text))

    # ---- Adventkalender ----------------------------------------------------------------

    @commands.hybrid_command(aliases=["türchen"])
    async def tuerchen(self, ctx):
        """Öffnet das heutige Türchen im Adventkalender."""
        await ctx.send(dienste.tuerchen_oeffnen(str(ctx.author.id)))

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
