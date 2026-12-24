"""Zentrale Ereignisse: Nachrichten, Beitritte, Rollen per Reaktion, Fehler."""
import logging
from datetime import datetime, timezone

import discord
from discord.ext import commands

import rollen
import statistik
from fehler import GehtNicht
from konfig import STARTROLLE, WELCOME_CHANNEL_ID, reaction_role_map
from moderation import modlog
from moodlecoins import COINS_NACHRICHT, add_moodlecoins
from utils import (aktualisiere_streak, darf_basis_xp, finde_verbotswort, setze_cooldown,
                   streak_zuschlag)
from zustand import daten, gesehen, speichern, zaehle


class Kern(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ---- Verbotswörter -----------------------------------------------------------------

    async def _verbotswort_behandeln(self, message) -> bool:
        """Löscht eine Nachricht mit Verbotswort. True, wenn eines drin war."""
        # Sonst löscht "!verbot_loeschen xy" sich selbst, bevor es wirkt
        if message.guild is None or (
                message.content.startswith(("!verbot_hinzufuegen ", "!verbot_loeschen "))
                and message.author.guild_permissions.administrator):
            return False
        wort = finde_verbotswort(message.content, daten["verbotsworte"])
        if not wort:
            return False
        titel = "🚫 Nachricht mit Verbotswort gelöscht"
        try:
            await message.delete()
        except discord.HTTPException as e:
            titel = "🚫 Verbotswort, Löschen fehlgeschlagen"
            logging.warning("Verbotswort-Nachricht nicht gelöscht: %s", e)
        await message.channel.send(f"🚫 {message.author.mention}, in deiner Nachricht war ein Wort, "
                                   "das wir hier nicht verwenden. Bitte formuliere sie anders.")
        await modlog(self.bot, titel,
                     f"**Von:** {message.author.mention}\n**Kanal:** {message.channel.mention}\n"
                     f"**Wort:** `{wort}`\n**Original:** {message.content[:900]}", discord.Color.orange())
        return True

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if not after.author.bot and before.content != after.content:
            await self._verbotswort_behandeln(after)

    # ---- Nachrichten -------------------------------------------------------------------

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or await self._verbotswort_behandeln(message):
            return
        # Belohnungen dürfen die Befehle nie blockieren
        if message.guild is not None:
            try:
                await self._belohne(message)
            except Exception:
                logging.exception("Belohnung für eine Nachricht fehlgeschlagen")
        await self.bot.process_commands(message)

    async def _belohne(self, message):
        uid, jetzt = str(message.author.id), datetime.now(timezone.utc)
        gesehen(uid)
        zaehle(uid, "messages")
        statistik.erfasse(uid, "nachrichten")

        vorher = daten["streaks"].get(uid, {}).get("aktuell")
        streak = aktualisiere_streak(uid, daten, speichern)
        if streak != vorher and streak in (3, 7, 14, 30):
            await message.channel.send(
                f"🔥 {message.author.mention} ist **{streak} Tage** am Stück dabei! "
                f"Beim Tagesbonus (`/daily`) gibt es ab jetzt **+{streak_zuschlag(streak)} XP** extra.")

        # Befehle geben nichts, und höchstens eine Nachricht pro Minute zählt
        if message.content.startswith("!") or not darf_basis_xp(daten["xp_cooldown"], uid, jetzt):
            speichern()
            return
        setze_cooldown(daten["xp_cooldown"], uid, jetzt)
        add_moodlecoins(uid, COINS_NACHRICHT)
        xp = min(10, max(1, len(message.content) // 20))
        await self.bot.get_cog("XP").vergib(message.author, message.channel, xp, "chat")

    @commands.Cog.listener()
    async def on_command_completion(self, ctx):
        zaehle(str(ctx.author.id), "commands")
        speichern()
        if ctx.guild:
            await self.bot.get_cog("XP").melde_aufstiege(ctx.guild, ctx.channel, ctx.author)

    # ---- Beitritt und Rollen -----------------------------------------------------------

    @commands.Cog.listener()
    async def on_member_join(self, member):
        if member.bot:
            return
        if STARTROLLE:
            rolle = rollen.finde(member.guild, STARTROLLE)
            if rolle is None:
                print(f"⚠️ Die Startrolle {STARTROLLE} gibt es am Server nicht.")
            else:
                try:
                    await rollen.vergib(member, rolle, "Startrolle für neue Mitglieder")
                except (discord.HTTPException, GehtNicht) as e:
                    print(f"⚠️ Startrolle nicht vergeben: {e}")
        kanal = self.bot.get_channel(WELCOME_CHANNEL_ID) if WELCOME_CHANNEL_ID else None
        if kanal is None:
            return
        try:
            await kanal.send(f"👋 Willkommen im Lehrerzimmer, {member.mention}!\n"
                             "Hier lernen wir gemeinsam und tauschen uns aus. `/hilfe` zeigt dir, was ich kann.")
        except discord.HTTPException as e:
            print(f"⚠️ Begrüßung fehlgeschlagen: {e}")

    async def _rolle_per_reaktion(self, payload, geben: bool):
        if payload.message_id != self.bot.rollen_message_id or payload.user_id == self.bot.user.id:
            return
        guild = self.bot.get_guild(payload.guild_id)
        member = guild.get_member(payload.user_id) if guild else None
        name = reaction_role_map.get(str(payload.emoji))
        rolle = rollen.finde(guild, name) if member and name else None
        if rolle is None:
            return
        try:
            await (rollen.vergib(member, rolle) if geben else member.remove_roles(rolle))
        except (discord.HTTPException, GehtNicht) as e:
            print(f"⚠️ Rolle {name} nicht geändert: {e}")

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        await self._rolle_per_reaktion(payload, geben=True)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload):
        await self._rolle_per_reaktion(payload, geben=False)

    # ---- Fehler ------------------------------------------------------------------------

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        ursache = getattr(error, "original", error)      # bei Slash-Befehlen doppelt verpackt
        ursache = getattr(ursache, "original", ursache)
        if isinstance(ursache, GehtNicht):
            text = str(ursache)
        elif isinstance(error, commands.NoPrivateMessage):
            text = "⚠️ Das geht nur am Server, nicht per Direktnachricht."
        elif isinstance(error, commands.CheckFailure):
            text = "⛔ Dafür fehlen dir die Rechte."
        elif isinstance(error, commands.MissingRequiredArgument):
            text = f"⚠️ Da fehlt noch etwas: `{error.param.name}`. `!hilfe` zeigt dir, wie es geht."
        elif isinstance(error, commands.UserInputError):
            text = "⚠️ Das konnte ich nicht lesen. `!hilfe` zeigt dir, wie es geht."
        else:
            logging.error("Fehler im Befehl %s", ctx.command, exc_info=error)
            text = "💥 Da ist etwas schiefgegangen. Der Fehler steht im Log."
        await ctx.send(text, ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Kern(bot))
