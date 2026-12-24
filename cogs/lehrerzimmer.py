"""Das Lehrerzimmer (Discord Activity): was die Web-App sieht und was man dort tun kann."""
import logging
import time
from datetime import datetime, timedelta, timezone

import aiohttp
import discord
from aiohttp import web
from discord.ext import commands

import abwesenheit
import adventkalender
import dienste
import geburtstage
import katze
import konfig
import lernzeit
import pinnwand
import quiz
import rollen
import statistik
import treffen
import verbotsworte
import webserver
import wochenziel
from cogs.coins import kaufe
from erinnerung import erinnerung_hinzufuegen, loesche_erinnerung, offene_erinnerungen
from fehler import GehtNicht
from moodlecoins import COINS_TAGESBONUS, get_moodlecoins
from shop import list_items
from spiele.galgen import woerter
from spiele.grundlage import COMPUTER
from spiele.tische import SPIELE, Tische
from umfrage import setze_reaktionen, umfrage_embed
from utils import (XP_SCHWELLEN, get_profil_stats, get_title, quiz_rangliste, xp_summe,
                   zeitraum_grenzen)
from zeit import TZ, heute, jetzt, nach_wien
from zustand import daten, speichern

log = logging.getLogger(__name__)
DISCORD_API = "https://discord.com/api"
BILD_MAX = 512 * 1024
POST_PAUSE = 60         # Sekunden zwischen zwei Beiträgen einer Person im Chat
ERINNERUNGEN_MAX = 25


def _zeitpunkt(wert) -> datetime | None:
    """Eingabefeld datetime-local (Wiener Zeit)."""
    try:
        return datetime.fromisoformat(wert).replace(tzinfo=TZ)
    except (TypeError, ValueError):
        return None


async def starte_activity(interaction: discord.Interaction) -> bool:
    try:
        await interaction.response.launch_activity()
        return True
    except discord.HTTPException as e:
        log.warning("Lehrerzimmer: Discord startet die Activity nicht: %s", e)
        return False


class Eingang(discord.ui.View):
    """Zwei Türen: In Discord geht nicht für alle, solange Discord die App nicht verifiziert hat."""

    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(label="Im Browser", url=konfig.WEB_URL))

    @discord.ui.button(label="In Discord", style=discord.ButtonStyle.primary, custom_id="lehrerzimmer:discord")
    async def in_discord(self, interaction: discord.Interaction, knopf: discord.ui.Button):
        if not await starte_activity(interaction):
            await interaction.response.send_message("⚠️ Das klappt gerade nicht. Nimm bitte die Tür im Browser.",
                                                    ephemeral=True)


class Lehrerzimmer(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.tische = Tische(dienste.spiel_zu_ende)
        self._runner: web.AppRunner | None = None
        self._session: aiohttp.ClientSession | None = None
        self._letzter_post: dict[str, float] = {}
        self.aktionen = {name.removeprefix("tu_"): getattr(self, name)
                         for name in dir(self) if name.startswith("tu_")}

    # ---- Server starten und anhalten ---------------------------------------------------

    async def cog_load(self):
        if not (konfig.DISCORD_CLIENT_ID and konfig.DISCORD_CLIENT_SECRET):
            print("ℹ️ Lehrerzimmer: DISCORD_CLIENT_ID oder DISCORD_CLIENT_SECRET fehlt, der Webserver bleibt aus.")
            return
        try:
            self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10))
            self._runner = web.AppRunner(self.baue_app(), access_log=None)
            await self._runner.setup()
            await web.TCPSite(self._runner, "0.0.0.0", konfig.WEB_PORT).start()
            if konfig.WEB_URL:
                self.bot.add_view(Eingang())       # Knöpfe überleben so einen Neustart
            print(f"✅ Lehrerzimmer: Webserver läuft auf Port {konfig.WEB_PORT}.")
        except Exception:
            log.exception("Lehrerzimmer: Webserver konnte nicht starten, der Bot läuft ohne ihn weiter")
            await self.cog_unload()

    async def cog_unload(self):
        if self._runner:
            await self._runner.cleanup()
        if self._session:
            await self._session.close()
        self._runner = self._session = None

    def baue_app(self, **ersatz) -> web.Application:
        return webserver.baue_app(**{
            "client_id": konfig.DISCORD_CLIENT_ID, "web_url": konfig.WEB_URL, "tausche_code": self._tausche_code,
            "hole_nutzer": self._hole_nutzer, "ist_mitglied": lambda uid: self._member(uid) is not None,
            "hole_bild": self._hole_bild, "stand": self.stand, "aktion": self.aktion,
            "tisch": lambda uid: {"tisch": self.tische.sicht(uid), "tische": self.tische.liste()},
            "musik": lambda uid: self.bot.get_cog("Jukebox").stand(uid),
            "static_dir": konfig.WEB_STATIC, **ersatz})

    @commands.hybrid_command(name="lehrerzimmer")
    async def lehrerzimmer(self, ctx):
        """Öffnet das Lehrerzimmer: Katze, Quiz, Spiele, Treffen und mehr."""
        if not self._runner:
            await ctx.send("🏫 Das Lehrerzimmer ist noch nicht eingerichtet.", ephemeral=True)
        elif konfig.WEB_URL:
            await ctx.send("🏫 Wo möchtest du das Lehrerzimmer öffnen?", view=Eingang(), ephemeral=True)
        elif not (ctx.interaction and await starte_activity(ctx.interaction)):
            await ctx.send("🏫 Ins Lehrerzimmer kommst du mit `/lehrerzimmer` oder über den "
                           "Aktivitäten-Knopf im Sprachkanal.", ephemeral=True)

    # ---- Discord -----------------------------------------------------------------------

    async def _tausche_code(self, code: str, rueckweg: str | None) -> str | None:
        """rueckweg ist nur bei der Anmeldung im Browser gesetzt; Discord vergleicht ihn."""
        form = {"client_id": konfig.DISCORD_CLIENT_ID, "client_secret": konfig.DISCORD_CLIENT_SECRET,
                "grant_type": "authorization_code", "code": code}
        if rueckweg:
            form["redirect_uri"] = rueckweg
        async with self._session.post(f"{DISCORD_API}/oauth2/token", data=form) as r:
            self._pruefe_last(r)
            if r.status != 200:
                log.warning("Lehrerzimmer: Discord lehnt den Anmeldecode ab (%s)", r.status)
                return None
            return (await r.json()).get("access_token")

    async def _hole_nutzer(self, token: str) -> str | None:
        async with self._session.get(f"{DISCORD_API}/oauth2/@me",
                                     headers={"Authorization": f"Bearer {token}"}) as r:
            self._pruefe_last(r)
            if r.status != 200:
                return None
            angaben = await r.json()
        # Ein Zugang, den sich eine fremde App geholt hat, gilt hier nicht
        if angaben["application"]["id"] != konfig.DISCORD_CLIENT_ID or "user" not in angaben:
            return None
        return angaben["user"]["id"]

    @staticmethod
    def _pruefe_last(antwort) -> None:
        if antwort.status == 429 or antwort.status >= 500:
            raise webserver.DiscordUeberlastet()

    async def _hole_bild(self, uid: str) -> tuple[bytes, str] | None:
        url = self._member(uid).display_avatar.replace(size=128, static_format="png").url
        async with self._session.get(url) as r:
            art = r.content_type
            if r.status != 200 or not art.startswith("image/"):
                return None
            inhalt = b""
            async for teil in r.content.iter_chunked(16 * 1024):
                inhalt += teil
                if len(inhalt) > BILD_MAX:
                    return None
            return inhalt, art

    def _member(self, uid: str):
        server = self.bot.server
        member = server.get_member(int(uid)) if server and uid.isdecimal() else None
        return None if member is None or member.bot else member

    def _hat(self, uid: str, name: str) -> bool:
        member = self._member(uid)
        rolle = rollen.finde(member.guild, name)
        return rolle is not None and rolle in member.roles

    def _ist_admin(self, uid: str) -> bool:
        return self._member(uid).guild_permissions.administrator

    def _pruefe_admin(self, uid: str) -> None:
        if not self._ist_admin(uid):
            raise GehtNicht("⛔ Das darf nur die Moderation.")

    async def _poste(self, uid: str, **inhalt):
        """Schreibt für jemanden in den Kanal für Lerntreffen und Umfragen, höchstens einmal pro Minute."""
        kanal = self.bot.get_cog("Gemeinsam").kanal()
        if kanal is None:
            raise GehtNicht("⚠️ Es ist kein Kanal dafür eingestellt (TREFFEN_CHANNEL_ID).")
        if time.monotonic() - self._letzter_post.get(uid, -POST_PAUSE) < POST_PAUSE:
            raise GehtNicht("⏳ Bitte warte eine Minute bis zum nächsten Beitrag im Chat.")
        try:
            nachricht = await kanal.send(**inhalt)
        except discord.HTTPException as e:
            log.warning("Lehrerzimmer: Beitrag nicht gesendet: %s", e)
            raise GehtNicht("⚠️ Ich darf in diesem Kanal nicht schreiben.") from None
        self._letzter_post[uid] = time.monotonic()
        return nachricht

    # ---- Ansicht -----------------------------------------------------------------------

    def stand(self, uid: str) -> dict:
        ergebnis = {
            "ich": self._ich(uid),
            "namen": {**{str(m.id): m.display_name for m in self.bot.server.members if not m.bot}, **COMPUTER},
            "katze": self._katze(uid), "advent": self._advent(uid),
            "wochenziel": wochenziel.stand(daten, heute()),
            "treffen": [{**{k: t[k] for k in ("nr", "titel", "ort", "von", "antworten")},
                         "beginn": treffen.beginn(t).isoformat()}
                        for t in treffen.kommende(daten["treffen"], jetzt())],
            "lernen": self._lernen(uid), "quiz": self._quiz(), "ranglisten": self._ranglisten(),
            "shop": [{"key": key, **{k: i[k] for k in ("name", "price", "description")},
                      "hat": self._hat(uid, i["name"])}
                     for key, i in list_items().items()],
            "sprueche": daten["sprueche"][::-1],
            "beitraege": [{"nr": mid, **{k: b[k] for k in ("uid", "text", "sterne", "kanal", "url", "datum")}}
                          for mid, b in sorted(daten["beitraege"].items(), key=lambda x: -int(x[0]))],
            "ereignisse": [{"tage": tage, "datum": wann.date().isoformat(), "art": art, "was": was}
                           for tage, wann, art, was in geburtstage.ereignisse(daten, 45)],
            "abwesend": abwesenheit.urlaube(daten),
            "spiele": self._spiele(), "rueckblick": statistik.rueckblick(uid),
            "moderation": ({"worte": daten["verbotsworte"], "vorschlaege": daten["vorschlaege"],
                            "rollen": rollen.scanne(self.bot.server)}
                           if self._ist_admin(uid) else None),
        }
        speichern()     # Katze und Wochenziel können beim Ansehen neu entstehen
        return ergebnis

    def _ich(self, uid: str) -> dict:
        member, s = self._member(uid), get_profil_stats(uid, daten)
        return {
            "uid": uid, "admin": self._ist_admin(uid), "mod": member.guild_permissions.manage_messages,
            "coins": get_moodlecoins(uid), "xp": s["xp"], "level": s["level"], "titel": s["title"],
            "ab": XP_SCHWELLEN[s["level"] - 1], "bis": s["naechstes_level_xp"], "rest": s["verbleibend"],
            "naechster_titel": get_title(s["level"] + 1) if s["verbleibend"] else None,
            "serie": s["streak_aktuell"], "serie_max": s["streak_max"], "nachrichten": s["messages"],
            "tagesbonus": daten["daily_bonus"].get(uid) != heute().isoformat(),
            "bonus_coins": COINS_TAGESBONUS,
            "orden": [{"level": lv, "name": name, "da": s["level"] >= lv}
                      for lv, name in konfig.level_rewards.items()],
            "faecher": [{"emoji": e, "name": name, "text": konfig.rollen_beschreibung[e], "hat": self._hat(uid, name)}
                        for e, name in konfig.reaction_role_map.items() if rollen.finde(member.guild, name)],
            "geburtstag": daten["geburtstage"].get(uid),
            "erinnerungen": [{"nr": i, "text": e["text"], "wann": e["faellig"]}
                             for i, e in enumerate(offene_erinnerungen(uid, daten), 1)],
        }

    def _katze(self, uid: str) -> dict:
        k = dienste.meine_katze(uid)
        phase, tage = katze.alter(k)
        frei = {a: katze.frei_ab(k, a) for a in ("kuscheln", "spielen")}
        return {"name": k.get("name", ""), "fell": k.get("fell", katze.FELLE[0]), "felle": katze.FELLE,
                "phase": phase, "tage": tage, "gesund": k["gesund"], "schlaeft": katze.schlaeft(k),
                "event": k["event"], "event_text": katze.EVENT_TEXT.get(k["event"]),
                "gefuettert": sum(k["fuettern"].values()), "futter_max": katze.MAX_FUTTER,
                "frei": {a: wann.isoformat() if wann and wann > jetzt() else None for a, wann in frei.items()},
                "coins": katze.COINS, "arzt": katze.ARZT_KOSTEN}

    def _advent(self, uid: str) -> dict | None:
        inhalt = adventkalender.tuerchen(heute())
        if inhalt is None:
            return None
        offen = daten["advent_geoeffnet"].get(uid) == heute().isoformat()
        return {"tag": heute().day, "quiz": inhalt["type"] == "quiz", "offen": offen,
                "geloest": daten["advent_geloest"].get(uid) == heute().isoformat(),
                "text": inhalt["text"] if offen else None}

    def _lernen(self, uid: str) -> dict:
        konto, montag = daten["lernzeit"].get(uid, {}), heute() - timedelta(days=heute().weekday())
        fokus = daten["fokus"].get(uid)
        return {"fokus": {**fokus, "ende": lernzeit.ende(fokus).isoformat()} if fokus else None,
                "andere": [{"uid": u, "fach": f["fach"], "ende": lernzeit.ende(f).isoformat()}
                           for u, f in daten["fokus"].items() if u != uid],
                "tage": [konto.get((montag + timedelta(days=i)).isoformat(), 0) for i in range(7)],
                "heute": heute().weekday(), "gesamt": lernzeit.summe(konto),
                "min": lernzeit.MIN_FOKUS, "max": lernzeit.MAX_FOKUS,
                "bonus_ab": dienste.FOKUS_BONUS_AB, "bonus_coins": dienste.COINS_FOKUS}

    @staticmethod
    def _quiz() -> dict:
        return {"faecher": quiz.kategorien(), "xp": dienste.QUIZ_XP, "coins": dienste.COINS_QUIZ,
                "rang": [{"uid": u, "richtig": r, "versuche": v}
                         for u, r, v, _ in quiz_rangliste(daten["quiz_stats"])]}

    @staticmethod
    def _ranglisten() -> dict:
        def oben(paare):
            return sorted(([u, p] for u, p in paare if p), key=lambda x: -x[1])[:15]
        ergebnis = {}
        for zeitraum in ("woche", "monat", "alltime"):
            von, bis = zeitraum_grenzen(zeitraum, jetzt())
            punkte = xp_summe(daten["xp_verlauf"], von, bis) if von else daten["user_xp"]
            ergebnis[zeitraum] = {"xp": oben(punkte.items()),
                                  "lernzeit": oben(lernzeit.rangliste(daten["lernzeit"], von))}
        return ergebnis

    def _spiele(self) -> dict:
        rekorde = daten["bestwerte"].get("kopfrechnen", {})
        return {"tische": self.tische.liste(), "faecher": list(woerter()),
                "regeln": {k: {"name": s.NAME, "min": s.MIN, "max": s.MAX} for k, s in SPIELE.items()},
                "xp": dienste.SPIEL_XP, "coins": dienste.COINS_SPIEL,
                "kopfrechnen": sorted(([u, n] for u, n in rekorde.items() if n), key=lambda x: -x[1])[:10]}

    # ---- Aktionen ----------------------------------------------------------------------
    # Jede bekommt die User-ID und den JSON-Inhalt und gibt eine Meldung zurück (oder ein dict
    # mit weiteren Angaben für die Web-App). GehtNicht zeigt die Web-App als Hinweis an.

    async def aktion(self, uid: str, body: dict) -> dict:
        tu = self.aktionen.get(body.get("aktion")) if isinstance(body.get("aktion"), str) else None
        if tu is None:
            raise GehtNicht("Das kenne ich nicht.")
        if self._member(uid).is_timed_out():
            raise GehtNicht("🔇 Du bist gerade stummgeschaltet und kannst nur zusehen.")
        try:
            ergebnis = await tu(uid, body)
        except ValueError as e:         # so melden abwesenheit.py und geburtstage.py falsche Eingaben
            raise GehtNicht(f"⚠️ {e}") from None
        ergebnis = ergebnis if isinstance(ergebnis, dict) else {"meldung": ergebnis}
        if tu in (self.tu_spielzug, self.tu_musik):      # haben ihre eigene schnelle Abfrage
            return ergebnis
        await self.bot.get_cog("XP").melde_aufstiege(self.bot.server, self.bot.get_cog("Gemeinsam").kanal())
        return {**ergebnis, "stand": self.stand(uid)}

    async def tu_tagesbonus(self, uid, b):
        return dienste.tagesbonus_holen(uid)

    async def tu_katze_pflegen(self, uid, b):
        if b.get("was") not in dienste.KATZE_TEXT:
            raise GehtNicht("Das kann deine Katze nicht.")
        return dienste.katze_pflegen(uid, b["was"])

    async def tu_katze_arzt(self, uid, b):
        return dienste.katze_zum_arzt(uid)

    async def tu_katze_anpassen(self, uid, b):
        return dienste.katze_anpassen(uid, b.get("name"), b.get("fell"))

    async def tu_tuerchen(self, uid, b):
        return dienste.tuerchen_oeffnen(uid)

    async def tu_advent_antwort(self, uid, b):
        return dienste.advent_antworten(uid, str(b.get("text") or ""))

    # Im Lehrerzimmer hat jede Person ihre eigene Frage, darum "web:" statt einer Kanal-ID.

    async def tu_quiz_frage(self, uid, b):
        return {"frage": quiz.neue_frage(f"web:{uid}", str(b["fach"]) if b.get("fach") else None)}

    async def tu_quiz_antwort(self, uid, b):
        nummer = b.get("nummer")
        if not isinstance(nummer, int) or not quiz.ist_auswahl(f"web:{uid}", str(nummer)):
            raise GehtNicht("⚠️ Diese Frage ist nicht mehr offen. Hol dir eine neue.")
        richtig, text = dienste.quiz_antworten(uid, f"web:{uid}", nummer)
        return {"meldung": text, "richtig": richtig,
                "loesung": nummer if richtig else quiz.loesung(f"web:{uid}")}

    async def tu_fokus_start(self, uid, b):
        minuten = b.get("minuten")
        return dienste.fokus_starten(uid, minuten if isinstance(minuten, int) else 0, str(b.get("fach") or ""))

    async def tu_fokus_stopp(self, uid, b):
        if uid not in daten["fokus"]:       # der Minutentakt war schneller
            return "📖 Deine Fokuszeit ist schon gebucht."
        return dienste.fokus_beenden(uid)

    async def tu_treffen_neu(self, uid, b):
        t = dienste.treffen_ansetzen(uid, b.get("titel"), _zeitpunkt(b.get("wann")), b.get("ort"))
        angekuendigt = await self.bot.get_cog("Gemeinsam").kuendige_an(t)
        return "✅ Das Lerntreffen ist angesetzt" + (" und im Chat angekündigt." if angekuendigt else ".")

    async def tu_treffen_zusage(self, uid, b):
        text = dienste.treffen_zusagen(uid, b.get("nr"), b.get("antwort"))
        await self.bot.get_cog("Gemeinsam").zeige_treffen(b["nr"])
        return text

    async def tu_treffen_absagen(self, uid, b):
        mod = self._member(uid).guild_permissions.manage_messages
        t = treffen.streiche(daten["treffen"], b.get("nr"), uid, mod)
        speichern()
        await self.bot.get_cog("Gemeinsam").nimm_ab(t)
        return "🗑️ Das Treffen ist abgesagt."

    async def tu_spruch_neu(self, uid, b):
        if self._member(str(b.get("uid"))) is None:
            raise GehtNicht("⚠️ Von wem ist der Spruch?")
        return dienste.spruch_neu(uid, str(b["uid"]), b.get("text"))

    async def tu_spruch_weg(self, uid, b):
        pinnwand.spruch_weg(daten["sprueche"], b.get("nr"), uid,
                            self._member(uid).guild_permissions.manage_messages)
        speichern()
        return "🗑️ Der Spruch ist abgenommen."

    async def tu_umfrage(self, uid, b):
        frage = " ".join(str(b.get("frage") or "").split())[:200]
        roh = b.get("optionen") if isinstance(b.get("optionen"), list) else []
        optionen = [o for o in (" ".join(str(o or "").split())[:100] for o in roh) if o]
        if not frage or not 2 <= len(optionen) <= 10:
            raise GehtNicht("⚠️ Eine Umfrage braucht eine Frage und zwei bis zehn Antworten.")
        dienste.pruefe_text(frage, *optionen)
        nachricht = await self._poste(uid, embed=umfrage_embed(frage, optionen, self._member(uid).display_name))
        await setze_reaktionen(nachricht, len(optionen))
        return "📊 Die Umfrage steht im Chat."

    async def tu_kaufen(self, uid, b):
        return await kaufe(self._member(uid), str(b.get("artikel") or ""))

    async def tu_fach(self, uid, b):
        name = b.get("name")
        member = self._member(uid)
        rolle = rollen.finde(member.guild, name) \
            if name in list(konfig.reaction_role_map.values()) else None
        if rolle is None:
            raise GehtNicht("⚠️ Dieses Fach gibt es nicht.")
        try:
            await (rollen.vergib(member, rolle) if b.get("an") else member.remove_roles(rolle))
        except discord.HTTPException:
            raise GehtNicht("⚠️ Ich darf diese Rolle nicht vergeben.") from None
        return f"✅ {name} ist {'eingetragen' if b.get('an') else 'ausgetragen'}."

    async def tu_geburtstag(self, uid, b):
        if not b.get("datum"):
            geburtstage.loesche_geburtstag(uid, daten, speichern)
            return "🗑️ Dein Geburtstag ist gelöscht."
        try:
            tag, monat = geburtstage.parse_geburtstag(str(b["datum"]))
        except ValueError:
            raise GehtNicht("⚠️ Dieses Datum gibt es nicht. Bitte so: 24.12.") from None
        geburtstage.speichere_geburtstag(uid, f"{monat:02d}-{tag:02d}", daten, speichern)
        return "🎂 Dein Geburtstag ist eingetragen."

    async def tu_erinnerung_neu(self, uid, b):
        text, wann = " ".join(str(b.get("text") or "").split())[:300], _zeitpunkt(b.get("wann"))
        if not text or wann is None or wann <= jetzt():
            raise GehtNicht("⚠️ Eine Erinnerung braucht einen Text und einen Zeitpunkt in der Zukunft.")
        if len(offene_erinnerungen(uid, daten)) >= ERINNERUNGEN_MAX:
            raise GehtNicht(f"⚠️ Mehr als {ERINNERUNGEN_MAX} offene Erinnerungen gehen nicht.")
        # Wie beim Befehl in UTC: sortiert wird nach dem Text
        erinnerung_hinzufuegen(uid, text, wann.astimezone(timezone.utc), daten, speichern)
        return f"⏰ Ich erinnere dich am {nach_wien(wann):%d.%m. um %H:%M} Uhr per Direktnachricht."

    async def tu_erinnerung_weg(self, uid, b):
        nr = b.get("nr")
        if not isinstance(nr, int) or loesche_erinnerung(uid, nr, daten, speichern) is None:
            raise GehtNicht("⚠️ Diese Erinnerung gibt es nicht mehr.")
        return "🗑️ Die Erinnerung ist gelöscht."

    async def tu_abwesend(self, uid, b):
        dienste.pruefe_text(b.get("grund"))
        return abwesenheit.trage_urlaub_ein(uid, b.get("von"), b.get("bis"), b.get("grund"), daten, speichern)

    async def tu_abwesend_weg(self, uid, b):
        return abwesenheit.streiche_urlaub(uid, daten, speichern, nr=b.get("id") or 0)

    async def tu_wort_vorschlagen(self, uid, b):
        if not str(b.get("wort") or "").strip() or not verbotsworte.schlage_vor(daten, str(b["wort"])[:50]):
            raise GehtNicht("⚠️ Dieses Wort steht schon auf der Liste.")
        speichern()
        return "✅ Danke, die Moderation sieht sich deinen Vorschlag an."

    async def tu_wort_dazu(self, uid, b):
        self._pruefe_admin(uid)
        if not str(b.get("wort") or "").strip() or not verbotsworte.fuege_hinzu(daten, str(b["wort"])[:50]):
            raise GehtNicht("⚠️ Dieses Wort steht schon auf der Liste.")
        speichern()
        return "✅ Das Wort ist ab jetzt verboten."

    async def tu_wort_weg(self, uid, b):
        """Nimmt ein Wort von der Liste oder verwirft einen Vorschlag."""
        self._pruefe_admin(uid)
        verbotsworte.entferne(daten, str(b.get("wort") or ""))
        speichern()
        return "🗑️ Das Wort ist von der Liste."

    async def tu_rolle_zuordnen(self, uid, b):
        self._pruefe_admin(uid)
        text = rollen.ordne_zu(self.bot.server, b.get("name"), str(b.get("rolle") or ""))
        speichern()
        return text

    # ---- Musik -------------------------------------------------------------------------

    async def tu_musik(self, uid, b):
        jukebox = self.bot.get_cog("Jukebox")
        text = await jukebox.tu(self._member(uid), b.get("was"), b.get("wert"))
        return {"meldung": text, "musik": jukebox.stand(uid)}

    # ---- Spiele ------------------------------------------------------------------------

    async def tu_tisch_neu(self, uid, b):
        self.tische.neu(uid, str(b.get("art")))
        return {"tisch": self.tische.sicht(uid)}

    async def tu_tisch_dazu(self, uid, b):
        self.tische.tritt_bei(uid, b.get("nr"))
        return {"tisch": self.tische.sicht(uid)}

    async def tu_tisch_weg(self, uid, b):
        self.tische.verlasse(uid)
        return {"tisch": None}

    async def tu_tisch_computer(self, uid, b):
        self.tische.setze_computer(uid, b.get("anzahl"))
        return {"tisch": self.tische.sicht(uid)}

    async def tu_tisch_start(self, uid, b):
        dienste.pruefe_text(b.get("wort"), b.get("hinweis"))
        self.tische.starte(uid, b)
        return {"tisch": self.tische.sicht(uid)}

    async def tu_tisch_einladen(self, uid, b):
        t = self.tische.von(uid)
        if t is None or t.eingeladen:
            raise GehtNicht("Für diesen Tisch gibt es schon eine Einladung.")
        name = discord.utils.escape_markdown(self._member(uid).display_name)
        await self._poste(uid, content=f"🎲 {name} sucht Leute für **{t.regeln.NAME}**. "
                                       "Kommt mit `/lehrerzimmer` an den Tisch!")
        t.eingeladen = True
        return {"meldung": "📣 Die Einladung steht im Chat.", "tisch": self.tische.sicht(uid)}

    async def tu_spielzug(self, uid, b):
        self.tische.zug(uid, b)
        return {"tisch": self.tische.sicht(uid)}


async def setup(bot: commands.Bot):
    await bot.add_cog(Lehrerzimmer(bot))
