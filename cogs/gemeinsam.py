"""Gemeinsam lernen: Lerntreffen, Lernzeit und Wochenziel."""
import logging
from typing import Literal

import discord
from discord.ext import commands, tasks

import dienste
import lernzeit
import treffen
import wochenziel
from cogs.xp import MEDAILLEN, anzeigename
from erinnerung import parse_zeit_und_text
from konfig import LERNKANAL_IDS, TREFFEN_CHANNEL_ID
from utils import zeitraum_grenzen
from zeit import heute, jetzt
from zustand import daten, speichern

ANTWORT_TEXT = {"ja": "✅ Dabei", "vielleicht": "🤔 Vielleicht", "nein": "❌ Nicht dabei"}
FARBE = {"ja": discord.ButtonStyle.success, "vielleicht": discord.ButtonStyle.secondary,
         "nein": discord.ButtonStyle.secondary}


class ZusageKnopf(discord.ui.DynamicItem[discord.ui.Button],
                  template=r"treffen:(?P<antwort>ja|vielleicht|nein):(?P<nr>\d+)"):
    """Funktioniert auch nach einem Neustart, weil alles Nötige in der ID steht."""

    def __init__(self, antwort: str, nr: int):
        super().__init__(discord.ui.Button(label=ANTWORT_TEXT[antwort], style=FARBE[antwort],
                                           custom_id=f"treffen:{antwort}:{nr}"))
        self.antwort, self.nr = antwort, nr

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(match["antwort"], int(match["nr"]))

    async def callback(self, interaction: discord.Interaction):
        try:
            text = dienste.treffen_zusagen(str(interaction.user.id), self.nr, self.antwort)
        except dienste.GehtNicht as grund:
            await interaction.response.send_message(str(grund), ephemeral=True)
            return
        await interaction.response.send_message(text, ephemeral=True)
        await interaction.client.get_cog("Gemeinsam").zeige_treffen(self.nr)


def treffen_embed(t: dict) -> discord.Embed:
    beginn = int(treffen.beginn(t).timestamp())
    embed = discord.Embed(title=f"📚 Lerntreffen: {t['titel']}", color=discord.Color.green(),
                          description=f"<t:{beginn}:F> (<t:{beginn}:R>)"
                                      + (f"\n📍 {t['ort']}" if t["ort"] else ""))
    for antwort, text in ANTWORT_TEXT.items():
        leute = treffen.wer(t, antwort)
        if leute:
            namen = " ".join(f"<@{uid}>" for uid in leute[:30])
            embed.add_field(name=f"{text} ({len(leute)})", value=namen, inline=False)
    embed.set_footer(text=f"Treffen Nr. {t['nr']}, auch im /lehrerzimmer")
    return embed


def treffen_knoepfe(nr: int) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    for antwort in treffen.ANTWORTEN:
        view.add_item(ZusageKnopf(antwort, nr))
    return view


class Gemeinsam(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self):
        self.bot.add_dynamic_items(ZusageKnopf)
        self.minute.start()
        self.sprachkanaele.start()

    async def cog_unload(self):
        self.minute.cancel()
        self.sprachkanaele.cancel()
        self.bot.remove_dynamic_items(ZusageKnopf)

    def kanal(self):
        return self.bot.get_channel(TREFFEN_CHANNEL_ID) if TREFFEN_CHANNEL_ID else None

    # ---- Lerntreffen -------------------------------------------------------------------

    async def kuendige_an(self, t: dict, ausweich=None) -> bool:
        """Postet das Treffen mit Knöpfen. False, wenn es keinen Kanal dafür gibt."""
        kanal = self.kanal() or ausweich
        if kanal is None:
            return False
        try:
            nachricht = await kanal.send(embed=treffen_embed(t), view=treffen_knoepfe(t["nr"]))
        except discord.HTTPException:
            logging.exception("Lerntreffen konnte nicht angekündigt werden")
            return False
        t["kanal"], t["nachricht"] = nachricht.channel.id, nachricht.id
        speichern()
        return True

    async def zeige_treffen(self, nr: int) -> None:
        """Zieht die Ankündigung nach, wenn sich Zusagen geändert haben."""
        try:
            t = treffen.finde(daten["treffen"], nr)
        except dienste.GehtNicht:
            return
        await self._bearbeite(t, embed=treffen_embed(t))

    async def nimm_ab(self, t: dict) -> None:
        await self._bearbeite(t, view=None, embed=discord.Embed(
            title=f"🚫 Abgesagt: {t['titel']}", color=discord.Color.red()))

    async def _bearbeite(self, t: dict, **inhalt) -> None:
        kanal = self.bot.get_channel(t["kanal"]) if t["kanal"] else None
        if kanal is None:
            return
        try:
            await kanal.get_partial_message(t["nachricht"]).edit(**inhalt)
        except discord.HTTPException as e:
            logging.warning("Ankündigung von Treffen %s nicht geändert: %s", t["nr"], e)

    @commands.hybrid_group(name="treffen", fallback="liste", invoke_without_command=True)
    async def treffen_befehl(self, ctx):
        """Zeigt die nächsten Lerntreffen."""
        liste = treffen.kommende(daten["treffen"], jetzt())
        if not liste:
            await ctx.send("📭 Gerade ist kein Lerntreffen geplant. Zum Beispiel:\n"
                           "`!treffen neu 15.01. 18:00 Stöchiometrie üben | Lernkanal`")
            return
        zeilen = [f"**{t['nr']}.** {treffen.beginn(t):%d.%m. %H:%M} **{t['titel']}**"
                  + (f" ({t['ort']})" if t["ort"] else "") + f", {len(treffen.wer(t, 'ja'))} dabei"
                  for t in liste[:20]]
        await ctx.send(embed=discord.Embed(title="📚 Lerntreffen", description="\n".join(zeilen),
                                           color=discord.Color.green()))

    @treffen_befehl.command(name="neu")
    @commands.guild_only()
    async def treffen_neu(self, ctx, *, eingabe: str):
        """Setzt ein Lerntreffen an, z. B. „15.01. 18:00 Thema | Ort“."""
        wann, text = parse_zeit_und_text(eingabe)
        titel, _, ort = text.partition("|")
        t = dienste.treffen_ansetzen(str(ctx.author.id), titel, wann, ort)
        if await self.kuendige_an(t, ctx.channel):
            await ctx.send(f"✅ Lerntreffen Nr. {t['nr']} ist angesetzt.")
        else:
            await ctx.send("✅ Angesetzt, aber ich konnte es nicht ankündigen.")

    @treffen_befehl.command(name="absagen")
    async def treffen_absagen(self, ctx, nummer: int):
        """Sagt ein Lerntreffen ab, das du angesetzt hast."""
        mod = bool(ctx.guild and ctx.author.guild_permissions.manage_messages)
        t = treffen.streiche(daten["treffen"], nummer, str(ctx.author.id), mod)
        speichern()
        await self.nimm_ab(t)
        await ctx.send(f"🗑️ Das Treffen **{t['titel']}** ist abgesagt.")

    # ---- Lernzeit ----------------------------------------------------------------------

    @commands.hybrid_group(name="lernen", fallback="start", invoke_without_command=True)
    async def lernen(self, ctx, minuten: int = 25, *, fach: str = ""):
        """Startet eine Fokuszeit (5 bis 120 Minuten)."""
        await ctx.send(dienste.fokus_starten(str(ctx.author.id), minuten, fach))

    @lernen.command(name="stopp")
    async def lernen_stopp(self, ctx):
        """Beendet deine Fokuszeit. Volle Minuten zählen."""
        await ctx.send(dienste.fokus_beenden(str(ctx.author.id)))

    @lernen.command(name="rang")
    @commands.guild_only()
    async def lernen_rang(self, ctx, zeitraum: Literal["woche", "monat", "alltime"] = "woche"):
        """Wer hat am meisten gelernt?"""
        von, _ = zeitraum_grenzen(zeitraum, jetzt())
        rang = lernzeit.rangliste(daten["lernzeit"], von)[:15]
        if not rang:
            await ctx.send("📭 Hier hat noch niemand Lernzeit gesammelt. Los geht es mit `!lernen`.")
            return
        zeilen = [f"{MEDAILLEN.get(i, f'**#{i}**')} {anzeigename(ctx.guild, uid)}: {lernzeit.lesbar(m)}"
                  for i, (uid, m) in enumerate(rang, 1)]
        await ctx.send(embed=discord.Embed(title="📖 Lernzeit", description="\n".join(zeilen),
                                           color=discord.Color.blue()))

    @commands.hybrid_command(name="wochenziel")
    async def wochenziel_befehl(self, ctx):
        """Zeigt das gemeinsame Ziel dieser Woche."""
        w = wochenziel.stand(daten, heute())
        speichern()
        voll = min(10, w["ist"] * 10 // w["ziel"])
        text = (f"🎯 **{w['text']}**\n{'🟩' * voll}{'⬜' * (10 - voll)} {w['ist']} von {w['ziel']}\n"
                f"Dein Beitrag: {w['leute'].get(str(ctx.author.id), 0)}\n")
        text += ("Geschafft! 🎉" if w["geschafft"] else
                 f"Wer mithilft, bekommt am Ziel **+{w['xp']} XP** und **+{w['coins']} MoodleCoins**.")
        await ctx.send(text)

    # ---- Im Hintergrund ----------------------------------------------------------------

    @tasks.loop(minutes=1)
    async def minute(self):
        for schritt in (self._fokus_fertig, self._erinnere, self._belohne_woche, self._aufstiege):
            try:
                await schritt()
            except Exception:
                logging.exception("Gemeinsam: %s", schritt.__name__)

    async def _fokus_fertig(self):
        for uid in lernzeit.abgelaufen(daten["fokus"], jetzt()):
            text = dienste.fokus_beenden(uid)
            try:
                nutzer = self.bot.get_user(int(uid)) or await self.bot.fetch_user(int(uid))
                await nutzer.send("⏰ Deine Fokuszeit ist um.\n" + text)
            except discord.HTTPException:
                pass  # Direktnachrichten abgeschaltet, gebucht ist trotzdem

    async def _erinnere(self):
        faellig = treffen.zu_erinnern(daten["treffen"], jetzt())
        geraeumt = treffen.aufraeumen(daten["treffen"], jetzt())
        if faellig or geraeumt:
            speichern()
        for t in faellig:
            kanal = self.bot.get_channel(t["kanal"]) if t["kanal"] else self.kanal()
            leute = " ".join(f"<@{uid}>" for uid in treffen.wer(t, "ja") + treffen.wer(t, "vielleicht"))
            if kanal:
                await kanal.send(f"⏰ **{t['titel']}** beginnt <t:{int(treffen.beginn(t).timestamp())}:R>"
                                 + (f" ({t['ort']})" if t["ort"] else "") + f".\n{leute}"[:1900])

    async def _belohne_woche(self):
        text, leute = dienste.wochenziel_belohnen()
        kanal = self.kanal()
        if leute and kanal:
            await kanal.send(f"🎉 Wochenziel geschafft: **{text}**!\n"
                             f"{' '.join(f'<@{uid}>' for uid in leute)[:1500]}\n"
                             f"Ihr bekommt je **+{wochenziel.XP} XP** und **+{wochenziel.COINS} MoodleCoins**.")

    async def _aufstiege(self):
        if self.bot.server:
            await self.bot.get_cog("XP").melde_aufstiege(self.bot.server, self.kanal())

    @tasks.loop(minutes=lernzeit.INTERVALL)
    async def sprachkanaele(self):
        """Zeit im Lernkanal zählt mit. Wer eine Fokuszeit laufen hat, bekommt sie dort."""
        try:
            server = self.bot.server
            if server is None:
                return
            for kanal in server.voice_channels:
                if LERNKANAL_IDS and kanal.id not in LERNKANAL_IDS or kanal == server.afk_channel:
                    continue
                menschen = [m for m in kanal.members if not m.bot]
                for m in menschen:
                    uid = str(m.id)
                    taub = bool(m.voice and (m.voice.self_deaf or m.voice.deaf))
                    if uid not in daten["fokus"] and lernzeit.zaehlt_im_kanal(len(menschen), taub):
                        dienste.buche_lernzeit(uid, lernzeit.INTERVALL)
        except Exception:
            logging.exception("Lernzeit in Sprachkanälen")

    @minute.before_loop
    @sprachkanaele.before_loop
    async def _warte(self):
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot):
    await bot.add_cog(Gemeinsam(bot))
