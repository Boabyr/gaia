"""Erinnerungen sowie der Minutentakt für Erinnerungen und Rückkehr-Prüfung."""
import logging

from discord.ext import commands, tasks

from zustand import daten, speichern, heartbeat_schreiben
from erinnerung import (cmd_erinnere, cmd_meine_erinnerungen, pruefe_erinnerungen,
                        loesche_erinnerung, offene_erinnerungen)
from abwesenheit import pruefe_rueckkehr
from konfig import GREETINGS_CHANNEL_ID


class Erinnerungen(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.minuten_task.start()

    async def cog_unload(self):
        self.minuten_task.cancel()

    @commands.hybrid_group(name="erinnerung", fallback="neu", invoke_without_command=True)
    async def erinnere(self, ctx, *, eingabe: str):
        """Erinnert dich später an etwas (z. B. „2h Skript hochladen“)."""
        await cmd_erinnere(ctx, eingabe, daten, speichern)

    @erinnere.command(name="liste")
    async def meine_erinnerungen(self, ctx):
        """Zeigt deine offenen Erinnerungen."""
        await cmd_meine_erinnerungen(ctx, daten)

    @erinnere.command(name="loeschen")
    async def erinnerung_loeschen(self, ctx, nummer: int):
        """Löscht eine einzelne Erinnerung (Nummer aus !erinnerung liste)."""
        uid = str(ctx.author.id)
        geloescht = loesche_erinnerung(uid, nummer, daten, speichern)
        if not geloescht:
            offen = len(offene_erinnerungen(uid, daten))
            if offen:
                await ctx.send(f"⚠️ Nummer {nummer} gibt es nicht – du hast {offen} offene "
                               f"Erinnerung(en). `!erinnerung liste` zeigt die Nummern.")
            else:
                await ctx.send("📭 Du hast keine offenen Erinnerungen.")
            return
        await ctx.send(f"🗑️ Gelöscht: _{geloescht['text']}_")

    @tasks.loop(minutes=1)
    async def minuten_task(self):
        # Vor dem try: Ein kaputter Datensatz darf das Lebenszeichen nicht verhindern
        heartbeat_schreiben()
        try:
            await pruefe_erinnerungen(self.bot, daten, speichern)
            await pruefe_rueckkehr(self.bot, daten, speichern, GREETINGS_CHANNEL_ID)
        except Exception:
            logging.exception("minuten_task")

    @minuten_task.before_loop
    async def vor_minuten_task(self):
        await self.bot.wait_until_ready()

    @minuten_task.error
    async def minuten_task_fehler(self, fehler: Exception):
        """Loop neu anwerfen: tasks.Loop endet bei einem Fehler sonst endgültig."""
        logging.error("minuten_task abgestürzt, wird neu gestartet", exc_info=fehler)
        self.minuten_task.restart()


async def setup(bot: commands.Bot):
    await bot.add_cog(Erinnerungen(bot))
