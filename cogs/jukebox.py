"""Musik im Sprachkanal: verbindet musik.py mit Discord, yt-dlp und FFmpeg.

Bedient wird sie im Lehrerzimmer oder mit !musik, von allen, die im selben Kanal sitzen.
Zwei Sperren: `_tuer` beim Verbinden, `_pult` beim Laden und Starten. So laufen nie zwei
Stücke an, und niemand wartet beim Bedienen darauf, dass yt-dlp fertig wird.
"""
import asyncio
import logging
import shlex
import shutil
import time

import aiohttp
import discord
from discord.ext import commands, tasks

import ytdlp
from fehler import GehtNicht
from musik import GAIA, HOECHSTLAENGE, LAUTSTAERKEN, Spieler, merke, noetige_stimmen, video_id
from zeit import jetzt
from zustand import daten, speichern

log = logging.getLogger(__name__)
LEER_GEHEN, STILL_GEHEN = 120, 300      # Sekunden ohne Menschen, ohne Ton
FEHLVERSUCHE_MAX = 5                    # so viele Stücke am Stück, dann Ruhe bis zur nächsten Bedienung
KURZ = 3                                # schneller von selbst zu Ende: FFmpeg bekam keinen Ton
UPDATE_ABSTAND, UPDATE_STUNDE = 3600, 5
SAMMLUNG_ZEIGEN = 100
UNBENANNT = "Stück von YouTube"


async def hole_titel(vid: str) -> str | None:
    """Nur für die Anzeige; ohne Antwort kommt der Titel beim Abspielen."""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=4)) as s, \
                s.get("https://www.youtube.com/oembed", proxy=ytdlp.proxy(),
                      params={"url": f"https://www.youtube.com/watch?v={vid}", "format": "json"}) as r:
            return str((await r.json())["title"])[:200] if r.status == 200 else None
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, KeyError, TypeError):
        return None


def tonquelle(url: str, lautstaerke: float) -> discord.AudioSource:
    vor = "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5"
    if ytdlp.proxy():       # die Adresse gilt nur für die IP, die sie geholt hat
        vor += f" -http_proxy {shlex.quote(ytdlp.proxy())}"
    return discord.PCMVolumeTransformer(discord.FFmpegPCMAudio(url, before_options=vor, options="-vn"), lautstaerke)


class Jukebox(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.spieler = Spieler()
        self._tuer, self._pult, self._pip = asyncio.Lock(), asyncio.Lock(), asyncio.Lock()
        self._aufgaben: set[asyncio.Task] = set()
        self._fehlversuche = 0
        self._leer_seit: float | None = None
        self._ton_zuletzt = 0.0
        self._update_zuletzt = -float(UPDATE_ABSTAND)
        self._update_tag = None

    async def cog_load(self):
        if not (shutil.which("ffmpeg") and shutil.which("yt-dlp")):
            print("ℹ️ Musik: ffmpeg oder yt-dlp fehlt, im Sprachkanal bleibt es still.")
        self.aufpasser.start()

    async def cog_unload(self):
        self.aufpasser.cancel()
        for aufgabe in list(self._aufgaben):
            aufgabe.cancel()
        await asyncio.gather(*self._aufgaben, return_exceptions=True)
        await self._gehe()

    def _nebenbei(self, coro) -> None:
        aufgabe = asyncio.get_running_loop().create_task(coro)
        self._aufgaben.add(aufgabe)
        aufgabe.add_done_callback(self._fertig_nebenbei)

    def _fertig_nebenbei(self, aufgabe: asyncio.Task) -> None:
        self._aufgaben.discard(aufgabe)
        if not aufgabe.cancelled() and aufgabe.exception():
            log.error("Musik", exc_info=aufgabe.exception())

    # ---- Wer ist wo --------------------------------------------------------------------

    def _vc(self):
        vc = self.bot.server.voice_client if self.bot.server else None
        return vc if vc and vc.is_connected() else None

    @staticmethod
    def _menschen(vc) -> set[str]:
        return {str(m.id) for m in vc.channel.members if not m.bot} if vc else set()

    def _titel(self, vid: str) -> str:
        return daten["musik"].get(vid, {}).get("titel") or UNBENANNT

    def stand(self, uid: str) -> dict:
        s, vc = self.spieler, self._vc()
        member = self.bot.server.get_member(int(uid))
        meiner = member.voice.channel if member and member.voice else None

        def zeige(e):
            return {"vid": e["vid"], "titel": self._titel(e["vid"]), "von": e["von"],
                    "stern": daten["musik"].get(e["vid"], {}).get("stern", False)}
        return {
            "kanal": vc.channel.name if vc else None, "mein_kanal": meiner.name if meiner else None,
            "dabei": bool(vc and meiner and vc.channel.id == meiner.id),
            "laeuft": {**zeige(s.aktuell), "dauer": s.aktuell["dauer"], "position": s.position()}
            if s.aktuell else None,
            "laedt": zeige(s.laedt) if s.laedt else None, "pausiert": s.pause_bei is not None,
            "schlange": [zeige(e) for e in s.reihenfolge()],
            "stimmen": len(s.stimmen), "gestimmt": uid in s.stimmen,
            "noetig": noetige_stimmen(len(self._menschen(vc))),
            "stufe": s.stufe, "stufen": len(LAUTSTAERKEN), "auswahl": s.auswahl, "hinweis": s.hinweis,
            "sammlung": [zeige({"vid": vid, "von": e["von"]}) for vid, e in
                         sorted(daten["musik"].items(), key=lambda x: (x[1]["stern"], x[1]["am"]), reverse=True)
                         ][:SAMMLUNG_ZEIGEN],
        }

    # ---- Bedienen ----------------------------------------------------------------------

    async def tu(self, member, was, wert=None) -> str | None:
        """Eine Bedienung aus Lehrerzimmer oder Chat; gibt die Meldung dazu zurück."""
        uid, s = str(member.id), self.spieler
        if was == "stern":      # geht auch von daheim
            eintrag = daten["musik"].get(wert) if isinstance(wert, str) else None
            if eintrag is None:
                raise GehtNicht("⚠️ Dieses Stück ist nicht in der Sammlung.")
            eintrag["stern"] = not eintrag["stern"]
            speichern()
            return None
        tat = {"dazu": self._dazu, "weg": self._weg, "pause": self._pause, "weiter": self._weiter,
               "naechstes": self._naechstes, "lauter": self._lauter, "leiser": self._leiser,
               "auswahl": self._auswahl, "stopp": self._stopp}.get(was) if isinstance(was, str) else None
        if tat is None:
            raise GehtNicht("Das kenne ich nicht.")
        kanal = member.voice.channel if member.voice else None
        if kanal is None:
            raise GehtNicht("🎧 Setz dich zuerst in einen Sprachkanal.")
        vc = self._vc()
        if vc and vc.channel.id != kanal.id and self._menschen(vc) and (s.aktuell or s.laedt):
            raise GehtNicht(f"🎵 Gaia spielt gerade in **{vc.channel.name}**.")
        if vc is None and s.aktuell and was not in ("dazu", "stopp"):
            raise GehtNicht("⏳ Die Verbindung zum Sprachkanal ist gerade weg. Versuch es gleich noch einmal.")
        s.hinweis, self._fehlversuche = None, 0
        return await tat(uid, wert, kanal, member.guild_permissions.manage_messages)

    async def _dazu(self, uid, wert, kanal, mod):
        vid = video_id(wert)
        await self._komm(kanal)
        self.spieler.dazu(uid, vid)
        if not daten["musik"].get(vid, {}).get("titel"):
            merke(daten["musik"], vid, uid, await hole_titel(vid), jetzt().isoformat())
            speichern()
        self._nebenbei(self._spiele())
        return f"🎵 **{discord.utils.escape_markdown(self._titel(vid))}** ist in der Warteschlange."

    async def _weg(self, uid, wert, kanal, mod):
        self.spieler.weg(uid, wert, mod)

    async def _pause(self, uid, wert, kanal, mod):
        s = self.spieler
        if s.aktuell is None or s.pause_bei is not None:
            raise GehtNicht("⏸️ Gerade läuft nichts.")
        self._vc().pause()
        s.pausiere()

    async def _weiter(self, uid, wert, kanal, mod):
        s = self.spieler
        if s.pause_bei is not None:
            self._vc().resume()
            s.setze_fort()
        elif s.aktuell is None and (s.schlange or s.auswahl):
            await self._komm(kanal)
            self._nebenbei(self._spiele())
        else:
            raise GehtNicht("▶️ Es ist nichts angehalten.")

    async def _naechstes(self, uid, wert, kanal, mod):
        s, vc = self.spieler, self._vc()
        if s.aktuell is None:
            raise GehtNicht("⏭️ Gerade läuft nichts.")
        if s.stimme(uid, self._menschen(vc), mod):
            self._ueberspringe(vc)
            return "⏭️ Weiter zum nächsten Stück."
        return f"🗳️ {len(s.stimmen)} von {noetige_stimmen(len(self._menschen(vc)))} Stimmen für das nächste Stück."

    async def _lauter(self, uid, wert, kanal, mod):
        self._stelle(1)

    async def _leiser(self, uid, wert, kanal, mod):
        self._stelle(-1)

    def _stelle(self, um: int) -> None:
        s, vc = self.spieler, self._vc()
        s.stufe = min(max(s.stufe + um, 0), len(LAUTSTAERKEN) - 1)
        if vc and vc.source:
            vc.source.volume = LAUTSTAERKEN[s.stufe]

    async def _auswahl(self, uid, wert, kanal, mod):
        s = self.spieler
        s.auswahl = bool(wert)
        if s.auswahl and not any(e["stern"] for e in daten["musik"].values()):
            s.auswahl = False
            raise GehtNicht("⭐ Gib zuerst ein paar Stücken einen Stern, daraus sucht Gaia aus.")
        if s.auswahl and s.aktuell is None:
            await self._komm(kanal)
            self._nebenbei(self._spiele())

    async def _stopp(self, uid, wert, kanal, mod):
        if self._vc() is None:
            raise GehtNicht("🎵 Gaia ist in keinem Sprachkanal.")
        self.spieler.schlange.clear()
        await self._gehe()
        return "👋 Gaia hat den Sprachkanal verlassen."

    # ---- Kommen und gehen --------------------------------------------------------------

    async def _komm(self, kanal) -> None:
        async with self._tuer:
            vc = self._vc()
            if vc and vc.channel.id == kanal.id:
                return
            try:
                if vc:
                    await self._gehe()
                elif kanal.guild.voice_client:      # Rest einer abgerissenen Verbindung
                    await kanal.guild.voice_client.disconnect(force=True)
                await kanal.connect(timeout=15, self_deaf=True)
            except Exception as e:      # discord.py wirft hier je nach Ursache ganz Verschiedenes
                log.warning("Musik: %s nicht betreten: %r", kanal.id, e)
                raise GehtNicht("⚠️ Ich komme nicht in diesen Sprachkanal. "
                                "Gaia braucht dort „Verbinden“ und „Sprechen“.") from None
            self._leer_seit, self._ton_zuletzt = None, time.monotonic()

    async def _gehe(self) -> None:
        self.spieler.beende()       # zuerst: Der Rückruf vom laufenden Stück ist damit veraltet
        vc = self.bot.server.voice_client if self.bot.server else None
        if vc:
            await vc.disconnect(force=True)

    # ---- Abspielen ---------------------------------------------------------------------

    async def _lade(self, vid: str) -> dict:
        try:
            ton = await ytdlp.hole_ton(vid)
        except ytdlp.TonFehler:
            # YouTube ändert ständig etwas, oft hilft eine neue Version von yt-dlp
            if time.monotonic() - self._update_zuletzt < UPDATE_ABSTAND or not await self._aktualisiere():
                raise
            ton = await ytdlp.hole_ton(vid)
        if not ton["dauer"]:
            raise ytdlp.TonFehler("Livestreams kann Gaia nicht abspielen.")
        if ton["dauer"] > HOECHSTLAENGE:
            raise ytdlp.TonFehler("Das Stück ist länger als drei Stunden.")
        return ton

    async def _aktualisiere(self) -> bool:
        if self._pip.locked():
            return False
        async with self._pip:
            self._update_zuletzt = time.monotonic()
            return await ytdlp.aktualisiere()

    async def _spiele(self) -> None:
        """Startet das nächste Stück, wenn gerade keines läuft."""
        s = self.spieler
        async with self._pult:
            while self._fehlversuche < FEHLVERSUCHE_MAX:
                vc = self._vc()
                if vc is None or s.aktuell or not self._menschen(vc):
                    return
                eintrag = s.laedt = s.naechstes(daten["musik"])
                if eintrag is None:
                    return
                try:
                    ton = await self._lade(eintrag["vid"])
                    if self._vc() is not vc:        # inzwischen weggeschickt
                        return
                    merke(daten["musik"], eintrag["vid"], eintrag["von"], str(ton["titel"])[:200],
                          jetzt().isoformat())
                    speichern()
                    quelle = tonquelle(ton["url"], LAUTSTAERKEN[s.stufe])
                    kennung = s.starte(eintrag, ton["dauer"])
                    schleife = asyncio.get_running_loop()
                    vc.play(quelle, after=lambda e: schleife.call_soon_threadsafe(self._zu_ende, kennung, e))
                    return
                except (ytdlp.TonFehler, discord.DiscordException) as e:
                    log.warning("Musik: %s nicht gespielt: %s", eintrag["vid"], e)
                    s.beende()
                    s.gescheitert(eintrag["vid"])
                    s.hinweis = f"{e if isinstance(e, ytdlp.TonFehler) else 'Der Ton lässt sich nicht abspielen.'} " \
                                f"„{self._titel(eintrag['vid'])}“ wird übersprungen."
                    self._fehlversuche += 1
                finally:
                    s.laedt = None

    def _ueberspringe(self, vc) -> None:
        self.spieler.beende()
        vc.stop()
        self._nebenbei(self._spiele())

    def _zu_ende(self, kennung: int, fehler) -> None:
        """Ein Stück ist von selbst zu Ende. Nach Überspringen oder Gehen ist die Kennung veraltet."""
        s = self.spieler
        if s.aktuell is None or s.aktuell["kennung"] != kennung:
            return
        if fehler:
            log.warning("Musik: %s abgerissen: %s", s.aktuell["vid"], fehler)
        if s.position() < KURZ:
            s.hinweis = f"YouTube hat für „{self._titel(s.aktuell['vid'])}“ keinen Ton geliefert."
            self._fehlversuche += 1
        else:
            self._fehlversuche = 0
        self._ton_zuletzt = time.monotonic()
        s.beende()
        self._nebenbei(self._spiele())

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, vorher, nachher):
        s, vc = self.spieler, self._vc()
        if member.id == self.bot.user.id:
            if nachher.channel is None:     # von Hand getrennt
                s.beende()
        elif vc and s.aktuell and s.genug_stimmen(self._menschen(vc)):
            self._ueberspringe(vc)

    @tasks.loop(seconds=15)
    async def aufpasser(self):
        """Geht, wenn niemand mehr zuhört, und hält yt-dlp aktuell."""
        try:
            if jetzt().hour == UPDATE_STUNDE and self._update_tag != jetzt().date():
                self._update_tag = jetzt().date()
                self._nebenbei(self._aktualisiere())
            vc, uhr = self._vc(), time.monotonic()
            if vc is None:
                if self.bot.server and self.bot.server.voice_client is None:
                    self.spieler.beende()
                return
            if self._menschen(vc):
                self._leer_seit = None
            elif self._leer_seit is None:
                self._leer_seit = uhr
            if vc.is_playing() or self.spieler.laedt:
                self._ton_zuletzt = uhr
            leer = self._leer_seit is not None and uhr - self._leer_seit >= LEER_GEHEN
            if leer:
                self.spieler.schlange.clear()
            if leer or uhr - self._ton_zuletzt >= STILL_GEHEN:
                await self._gehe()
        except Exception:
            log.exception("Musik: Aufpasser")

    @aufpasser.before_loop
    async def _warte(self):
        await self.bot.wait_until_ready()

    # ---- Befehle -----------------------------------------------------------------------

    @commands.hybrid_group(name="musik", fallback="liste", invoke_without_command=True)
    @commands.guild_only()
    async def musik(self, ctx):
        """Zeigt, was im Sprachkanal läuft und was wartet."""
        st = self.stand(str(ctx.author.id))

        def zeile(e):
            von = "Gaia" if e["von"] == GAIA else f"<@{e['von']}>"
            return f"**{discord.utils.escape_markdown(e['titel'])}** (von {von})"
        zeilen = [f"{'⏸️' if st['pausiert'] else '▶️'} {zeile(st['laeuft'])}"] if st["laeuft"] else []
        zeilen += [f"⏳ {zeile(st['laedt'])}"] if st["laedt"] else []
        zeilen += [f"{i}. {zeile(e)}" for i, e in enumerate(st["schlange"][:10], 1)]
        zeilen += [f"⚠️ {st['hinweis']}"] if st["hinweis"] else []
        await ctx.send(embed=discord.Embed(
            title="🎵 Musik", color=discord.Color.green(),
            description="\n".join(zeilen) or "Gerade ist es still. Setz dich in einen Sprachkanal und "
                                             "wünsch dir etwas: `!musik dazu <YouTube-Link>`"))

    async def _befehl(self, ctx, was: str, wert=None) -> None:
        await ctx.defer()       # Verbinden dauert manchmal länger als die drei Sekunden von Discord
        await ctx.send(await self.tu(ctx.author, was, wert) or "👍")

    @musik.command(name="dazu")
    @commands.guild_only()
    async def musik_dazu(self, ctx, *, link: str):
        """Stellt ein Stück von YouTube in die Warteschlange."""
        await self._befehl(ctx, "dazu", link)

    @musik.command(name="pause")
    @commands.guild_only()
    async def musik_pause(self, ctx):
        """Hält die Musik an."""
        await self._befehl(ctx, "pause")

    @musik.command(name="weiter")
    @commands.guild_only()
    async def musik_weiter(self, ctx):
        """Setzt die Musik fort."""
        await self._befehl(ctx, "weiter")

    @musik.command(name="naechstes")
    @commands.guild_only()
    async def musik_naechstes(self, ctx):
        """Springt zum nächsten Stück. Bei fremden wird abgestimmt."""
        await self._befehl(ctx, "naechstes")

    @musik.command(name="stopp")
    @commands.guild_only()
    async def musik_stopp(self, ctx):
        """Leert die Warteschlange und schickt Gaia aus dem Sprachkanal."""
        await self._befehl(ctx, "stopp")


async def setup(bot: commands.Bot):
    await bot.add_cog(Jukebox(bot))
