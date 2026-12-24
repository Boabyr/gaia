"""Hilfe, Umfragen, Fach-Rollen und Datenexport."""
import io

import discord
from discord.ext import commands

import rollen
import zustand
from hilfe import HilfeMenue, start_embed
from konfig import reaction_role_map, rollen_beschreibung
from moderation import lege_modlog_an, modlog_kanal
from rollen import setze_rollen_message_id
from umfrage import cmd_jaein, cmd_umfrage
from zustand import daten, speichern


def _kuerze(zeilen: list[str], platz: int = 2900) -> str:
    """So viele Zeilen, wie in eine Nachricht passen (alle Embeds zusammen höchstens 6000 Zeichen)."""
    passt, laenge = [], 0
    for i, zeile in enumerate(zeilen):
        laenge += len(zeile) + 1
        if laenge > platz:
            return "\n".join(passt) + f"\n… und {len(zeilen) - i} weitere"
        passt.append(zeile)
    return "\n".join(passt) or "Es gibt noch keine."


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
                   if not rollen.finde(ctx.guild, name)]
        if fehlend:
            await ctx.send("⚠️ Diese Rollen fehlen am Server: " + ", ".join(fehlend)
                           + ". Leg sie an oder ordne vorhandene zu, `!rollenscan` zeigt dir alles.", ephemeral=True)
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
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def rollenscan(self, ctx):
        """Liest alle Rollen am Server aus und zeigt, welche Gaia noch fehlen."""
        scan = rollen.scanne(ctx.guild)
        braucht = []
        for b in scan["braucht"]:
            zeile = f"{'❌' if not b['rolle'] else '⚠️' if b['problem'] else '✅'} **{b['name']}** ({b['zweck']})"
            if b["rolle"]:
                zeile += (f": heißt hier **{b['heisst']}**" if b["heisst"] != b["name"] else "") \
                    + (f": {b['problem']}" if b["problem"] else "")
            else:
                zeile += f": fehlt, vielleicht **{b['vorschlag']['name']}**?" if b["vorschlag"] else ": fehlt"
            braucht.append(zeile)
        alle = [f"**{r['name']}**, {r['leute']} Mitglied{'er' if r['leute'] != 1 else ''}"
                + (f" ({r['problem']})" if r["problem"] else "") for r in scan["server"]]
        embeds = [discord.Embed(title=titel, description=_kuerze(zeilen), color=discord.Color.green())
                  for titel, zeilen in (("🎭 Rollen, die Gaia braucht", braucht),
                                        (f"📋 Alle {len(alle)} Rollen am Server", alle))]
        if fehlt := rollen.fehlende_rechte(ctx.guild.me.guild_permissions):
            embeds[0].add_field(name="⚠️ Diese Rechte fehlen Gaia", value=", ".join(fehlt))
        embeds[0].set_footer(text="Zuordnen kannst du sie im Lehrerzimmer unter „Direktion“.")
        datei = discord.File(io.BytesIO(rollen.lege_bericht_ab(ctx.guild).encode()), filename="rollen-scan.md")
        await ctx.send("Die Datei enthält alles mit Rechten und Reihenfolge, zum Weitergeben und Prüfen.",
                       embeds=embeds, file=datei, ephemeral=True)

    @commands.hybrid_command()
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def einrichten(self, ctx):
        """Legt fehlende Rollen und den Protokoll-Kanal an."""
        await ctx.defer(ephemeral=True)
        zeilen = []
        try:
            neu, aehnlich = await rollen.lege_fehlende_an(ctx.guild)
            zeilen.append("✅ Neue Rollen, alle ohne Rechte: " + ", ".join(neu) if neu else "✅ Keine neue Rolle nötig.")
            if aehnlich:
                zeilen.append("⚠️ Nicht angelegt: " + ", ".join(aehnlich)
                              + ". Zuordnen kannst du sie im Lehrerzimmer unter „Direktion“.")
        except discord.HTTPException as e:
            zeilen.append(f"⚠️ Rollen nicht oder nur zum Teil angelegt: {e}")
        if kanal := modlog_kanal(self.bot):
            zeilen.append(f"✅ Das Protokoll läuft in {kanal.mention}.")
        elif not ctx.guild.me.guild_permissions.manage_channels:
            zeilen.append("⚠️ Kein Protokoll-Kanal: Gib Gaia kurz das Recht „Kanäle verwalten“ und ruf den Befehl "
                          "noch einmal auf. Danach kannst du es wieder wegnehmen.")
        else:
            try:
                kanal = await lege_modlog_an(ctx.guild)
                zeilen.append(f"✅ Protokoll-Kanal {kanal.mention} angelegt. Ihn sehen nur du, Administratoren und Gaia. "
                              "Das Recht „Kanäle verwalten“ kannst du Gaia wieder wegnehmen.")
            except discord.HTTPException as e:
                zeilen.append(f"⚠️ Protokoll-Kanal nicht angelegt: {e}")
        await ctx.send("\n".join(zeilen)[:2000], ephemeral=True)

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
