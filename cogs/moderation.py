"""Moderation: Verwarnungen, Verbotswörter, Stummschalten, Protokoll."""
import discord
from discord.ext import commands

import verbotsworte
from moderation import dauer_lesbar, modlog, parse_dauer
from modprotokoll import beschreibe
from verwarnungen import cmd_verwarnungen, cmd_verwarnungen_loeschen, cmd_warn
from zustand import daten, speichern


class Moderation(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_check(self, ctx) -> bool:
        if ctx.guild is None:
            raise commands.NoPrivateMessage()
        return True

    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry: discord.AuditLogEntry):
        """Jede Moderation am Server landet mit Namen im Mod-Kanal."""
        meldung = beschreibe(entry, getattr(self.bot.user, "id", None))
        if meldung:
            await modlog(self.bot, *meldung)

    # ---- Verwarnungen ------------------------------------------------------------------

    @commands.hybrid_command()
    @commands.has_permissions(kick_members=True)
    async def warn(self, ctx, member: discord.Member, *, grund: str):
        """Verwarnt ein Mitglied. Bei drei Verwarnungen folgt eine Stunde Pause."""
        if member.bot:
            await ctx.send("🤖 Bots können nicht verwarnt werden.")
            return
        await cmd_warn(ctx, member, grund, daten, speichern)
        await modlog(self.bot, "⚠️ Verwarnung",
                     f"**Wen:** {member.mention}\n**Wer:** {ctx.author.mention}\n**Grund:** {grund}",
                     discord.Color.orange())

    @commands.hybrid_command()
    @commands.has_permissions(kick_members=True)
    async def verwarnungen(self, ctx, member: discord.Member):
        """Zeigt die aktiven Verwarnungen eines Mitglieds."""
        await cmd_verwarnungen(ctx, member, daten)

    @commands.hybrid_command()
    @commands.has_permissions(administrator=True)
    async def verwarnungen_loeschen(self, ctx, member: discord.Member):
        """Löscht alle Verwarnungen eines Mitglieds."""
        await cmd_verwarnungen_loeschen(ctx, member, daten, speichern)

    # ---- Verbotswörter -----------------------------------------------------------------

    @commands.hybrid_command()
    async def verbot_vorschlagen(self, ctx, *, wort: str):
        """Schlägt ein Verbotswort vor."""
        ok = verbotsworte.schlage_vor(daten, wort)
        speichern()
        await ctx.send("✅ Danke, dein Vorschlag ist gespeichert." if ok
                       else "⚠️ Dieses Wort steht schon auf der Liste.")

    @commands.hybrid_command()
    @commands.has_permissions(administrator=True)
    async def verbot_hinzufuegen(self, ctx, *, wort: str):
        """Nimmt ein Verbotswort auf, auch ein vorgeschlagenes."""
        ok = verbotsworte.fuege_hinzu(daten, wort)
        speichern()
        await ctx.send("✅ Das Wort ist ab jetzt verboten." if ok else "⚠️ Dieses Wort steht schon auf der Liste.")

    @commands.hybrid_command()
    @commands.has_permissions(administrator=True)
    async def verbot_loeschen(self, ctx, *, wort: str):
        """Entfernt ein Verbotswort oder einen Vorschlag."""
        ok = verbotsworte.entferne(daten, wort)
        speichern()
        await ctx.send("🗑️ Entfernt." if ok else "⚠️ Dieses Wort steht auf keiner Liste.")

    @commands.hybrid_command()
    @commands.has_permissions(administrator=True)
    async def verbot_liste(self, ctx):
        """Zeigt aktive und vorgeschlagene Verbotswörter."""
        text = (f"📕 **Aktiv:** {', '.join(daten['verbotsworte']) or 'keine'}\n"
                f"📘 **Vorgeschlagen:** {', '.join(daten['vorschlaege']) or 'keine'}")
        await ctx.send(text[:2000], ephemeral=True)

    # ---- Stummschalten -----------------------------------------------------------------

    @commands.hybrid_command()
    @commands.has_permissions(moderate_members=True)
    async def mute(self, ctx, member: discord.Member, dauer: str, *, grund: str = "kein Grund angegeben"):
        """Schaltet ein Mitglied für eine Weile stumm (30m, 2h, 1d)."""
        zeitraum = parse_dauer(dauer)
        if zeitraum is None:
            await ctx.send("⚠️ Diese Dauer verstehe ich nicht. Beispiele: `30m`, `2h`, `1d` (höchstens 28 Tage).")
            return
        try:
            await member.timeout(zeitraum, reason=f"{ctx.author}: {grund}"[:512])
        except discord.HTTPException:
            await ctx.send("⚠️ Das darf ich bei diesem Mitglied nicht.")
            return
        await ctx.send(f"🔇 {member.mention} ist für **{dauer_lesbar(zeitraum)}** stumm. Grund: _{grund}_")
        await modlog(self.bot, "🔇 Stummgeschaltet",
                     f"**Wen:** {member.mention}\n**Dauer:** {dauer_lesbar(zeitraum)}\n"
                     f"**Wer:** {ctx.author.mention}\n**Grund:** {grund}", discord.Color.red())

    @commands.hybrid_command()
    @commands.has_permissions(moderate_members=True)
    async def unmute(self, ctx, member: discord.Member):
        """Hebt eine Stummschaltung vorzeitig auf."""
        try:
            await member.timeout(None, reason=f"Aufgehoben von {ctx.author}")
        except discord.HTTPException:
            await ctx.send("⚠️ Das darf ich bei diesem Mitglied nicht.")
            return
        await ctx.send(f"🔊 {member.mention} darf wieder schreiben.")
        await modlog(self.bot, "🔊 Stummschaltung aufgehoben",
                     f"**Wen:** {member.mention}\n**Wer:** {ctx.author.mention}", discord.Color.green())


async def setup(bot: commands.Bot):
    await bot.add_cog(Moderation(bot))
