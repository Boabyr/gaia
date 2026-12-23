"""Hilfe, Umfragen, Fach-Rollen und Datenexport."""
import discord
from discord.ext import commands

import zustand
from hilfe import HilfeMenue, start_embed
from konfig import reaction_role_map, rollen_beschreibung
from rollen import setze_rollen_message_id
from umfrage import cmd_jaein, cmd_umfrage
from zustand import daten, speichern


class Verwaltung(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self):
        self.bot.add_view(HilfeMenue())

    @commands.hybrid_command()
    async def hilfe(self, ctx):
        """Zeigt, was der Bot kann."""
        await ctx.send(embed=start_embed(), view=HilfeMenue(), ephemeral=True)

    # Nur mit !, weil Slash-Befehle keine beliebig vielen Optionen erlauben
    @commands.command()
    async def umfrage(self, ctx, frage: str, *optionen: str):
        """Startet eine Abstimmung mit eigenen Optionen."""
        await cmd_umfrage(ctx, frage, list(optionen))

    @commands.hybrid_command()
    async def jaein(self, ctx, *, frage: str):
        """Startet eine Ja-Nein-Abstimmung."""
        await cmd_jaein(ctx, frage)

    @commands.hybrid_command()
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def rollenmenue(self, ctx):
        """Postet die Nachricht, über die sich alle ihre Fächer aussuchen."""
        fehlend = [name for name in reaction_role_map.values()
                   if not discord.utils.get(ctx.guild.roles, name=name)]
        if fehlend:
            await ctx.send("⚠️ Diese Rollen fehlen am Server: " + ", ".join(fehlend)
                           + ". Bitte leg sie zuerst an.", ephemeral=True)
            return
        embed = discord.Embed(
            title="📚 Welche Fächer sind deine?", color=discord.Color.green(),
            description="Reagiere unten mit einem Symbol, dann bekommst du die Rolle. "
                        "Nimmst du die Reaktion weg, ist auch die Rolle weg.\n\n"
                        + "\n".join(f"{emoji} **{name}**: {rollen_beschreibung[emoji]}"
                                    for emoji, name in reaction_role_map.items()))
        nachricht = await ctx.channel.send(embed=embed)
        for emoji in reaction_role_map:
            await nachricht.add_reaction(emoji)
        self.bot.rollen_message_id = setze_rollen_message_id(daten, nachricht.id, speichern)
        await ctx.send("✅ Die Fach-Rollen sind aktiv.", ephemeral=True)

    @commands.hybrid_command()
    @commands.has_permissions(administrator=True)
    async def rollenmessage(self, ctx, message_id: str | None = None):
        """Zeigt oder setzt die Nachricht für die Fach-Rollen."""
        # Als Text, weil Discord-IDs für Slash-Zahlen zu groß sind
        if message_id is None:
            aktuell = self.bot.rollen_message_id
            await ctx.send(f"📌 Aktuelle Nachricht: `{aktuell}`" if aktuell else "📭 Es ist keine gesetzt.")
            return
        if not message_id.isdecimal():
            await ctx.send("⚠️ Das ist keine gültige Nachrichten-ID.")
            return
        self.bot.rollen_message_id = setze_rollen_message_id(daten, message_id, speichern)
        await ctx.send(f"✅ Fach-Rollen laufen jetzt über Nachricht `{message_id}`.")

    @commands.hybrid_command()
    @commands.has_permissions(administrator=True)
    async def export(self, ctx):
        """Schreibt eine lesbare Kopie aller Daten in data.json."""
        speichern()
        zustand.exportieren()
        await ctx.send("💾 Kopie geschrieben.", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Verwaltung(bot))
