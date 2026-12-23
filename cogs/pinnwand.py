"""Pinnwand: Sprüche sammeln und die besten Beiträge (Starboard)."""
import logging

import discord
from discord.ext import commands

import dienste
import pinnwand
from cogs.xp import anzeigename
from konfig import STARBOARD_CHANNEL_ID, STARBOARD_STERNE
from zeit import nach_wien
from zustand import daten, speichern

STERN = "⭐"


class Pinnwand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ---- Sprüche -----------------------------------------------------------------------

    @commands.hybrid_group(name="spruch", fallback="zufall", invoke_without_command=True)
    @commands.guild_only()
    async def spruch(self, ctx, member: discord.Member | None = None):
        """Holt einen zufälligen Spruch von der Pinnwand."""
        s = pinnwand.spruch_zufall(daten["sprueche"], str(member.id) if member else None)
        await ctx.send(f"📌 „{s['text']}“\n{anzeigename(ctx.guild, s['uid'])}, {s['datum']} (Nr. {s['nr']})",
                       allowed_mentions=discord.AllowedMentions.none())

    @spruch.command(name="neu")
    async def spruch_neu(self, ctx, member: discord.Member, *, text: str):
        """Hängt einen Spruch an die Pinnwand."""
        await ctx.send(dienste.spruch_neu(str(ctx.author.id), str(member.id), text))

    @spruch.command(name="loeschen")
    async def spruch_loeschen(self, ctx, nummer: int):
        """Nimmt einen Spruch ab (eigene; die Moderation alle)."""
        mod = ctx.author.guild_permissions.manage_messages
        pinnwand.spruch_weg(daten["sprueche"], nummer, str(ctx.author.id), mod)
        speichern()
        await ctx.send(f"🗑️ Spruch {nummer} ist abgenommen.")

    # ---- Beste Beiträge ----------------------------------------------------------------

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        # raw, weil on_reaction_add nur Nachrichten im Zwischenspeicher sieht
        if STARBOARD_CHANNEL_ID is None or payload.guild_id is None or str(payload.emoji) != STERN \
                or payload.channel_id == STARBOARD_CHANNEL_ID:
            return
        kanal, ziel = self.bot.get_channel(payload.channel_id), self.bot.get_channel(STARBOARD_CHANNEL_ID)
        if kanal is None or ziel is None:
            return
        # Was nicht alle lesen dürfen, soll auch auf der Pinnwand nicht auftauchen
        eltern = getattr(kanal, "parent", None) or kanal
        if getattr(kanal, "type", None) == discord.ChannelType.private_thread \
                or not eltern.permissions_for(eltern.guild.default_role).view_channel:
            return
        try:
            nachricht = await kanal.fetch_message(payload.message_id)
            if nachricht.author.bot:
                return
            sterne = await self._sterne(nachricht)
            await self._uebernimm(nachricht, sterne, ziel)
        except discord.HTTPException:
            logging.exception("Starboard")

    async def _sterne(self, nachricht) -> int:
        """Ohne Bots und ohne den eigenen Stern."""
        return sum([1 for reaktion in nachricht.reactions if str(reaktion.emoji) == STERN
                    async for n in reaktion.users() if not n.bot and n.id != nachricht.author.id])

    async def _uebernimm(self, nachricht, sterne: int, ziel) -> None:
        mid = str(nachricht.id)
        eintrag = daten["beitraege"].get(mid)
        if eintrag:
            eintrag["sterne"] = sterne
            speichern()
            await ziel.get_partial_message(eintrag["kopie"]).edit(embed=self._embed(nachricht, sterne))
            return
        if sterne < STARBOARD_STERNE:
            return
        # Vor dem Senden merken: Zwei Sterne kurz hintereinander sollen nur eine Kopie ergeben
        eintrag = {"uid": str(nachricht.author.id), "text": nachricht.content[:500], "sterne": sterne,
                   "kanal": nachricht.channel.name, "url": nachricht.jump_url, "kopie": 0,
                   "datum": nach_wien(nachricht.created_at).date().isoformat()}
        pinnwand.merke_beitrag(daten["beitraege"], mid, eintrag)
        try:
            eintrag["kopie"] = (await ziel.send(embed=self._embed(nachricht, sterne))).id
        except discord.HTTPException:
            daten["beitraege"].pop(mid, None)
            raise
        speichern()

    @staticmethod
    def _embed(nachricht, sterne: int) -> discord.Embed:
        embed = discord.Embed(description=nachricht.content or "*(kein Text)*", color=discord.Color.gold())
        embed.set_author(name=nachricht.author.display_name, icon_url=nachricht.author.display_avatar.url)
        bild = next((a for a in nachricht.attachments if (a.content_type or "").startswith("image/")), None)
        if bild:
            embed.set_image(url=bild.url)
        embed.add_field(name="Original", value=f"[Zur Nachricht]({nachricht.jump_url})")
        embed.set_footer(text=f"{STERN} {sterne} in #{nachricht.channel.name}")
        return embed


async def setup(bot: commands.Bot):
    await bot.add_cog(Pinnwand(bot))
