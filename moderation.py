"""Hilfsfunktionen für Moderation: Mute-Dauer und Mod-Log."""
import re
from datetime import datetime, timedelta, timezone

import discord

# Discord erlaubt Timeouts von maximal 28 Tagen
MAX_MUTE = timedelta(days=28)
DAUER_MUSTER = re.compile(r"^(\d{1,5})\s*([mhd]?)$", re.IGNORECASE)


def parse_dauer(text: str):
    """'30m', '2h', '1d' oder eine blanke Zahl (= Minuten). Sonst None."""
    if not text:
        return None
    treffer = DAUER_MUSTER.match(str(text).strip())
    if not treffer:
        return None
    wert = int(treffer.group(1))
    einheit = (treffer.group(2) or "m").lower()
    dauer = {"m": timedelta(minutes=wert),
             "h": timedelta(hours=wert),
             "d": timedelta(days=wert)}[einheit]
    if dauer <= timedelta(0) or dauer > MAX_MUTE:
        return None
    return dauer


def dauer_lesbar(dauer: timedelta) -> str:
    minuten = int(dauer.total_seconds() // 60)
    if minuten % 1440 == 0:
        return f"{minuten // 1440} Tag(e)"
    if minuten % 60 == 0:
        return f"{minuten // 60} Stunde(n)"
    return f"{minuten} Minute(n)"


# ---------------------------------------------------------------------------------------
# Mod-Log

MODLOG_NAME = "bot-log"  # Rückfall, wenn MODLOG_CHANNEL_ID fehlt oder Gaia dort nicht schreiben darf


def modlog_kanal(bot):
    """Mod-Kanal: MODLOG_CHANNEL_ID aus der Umgebung, sonst ein privates #bot-log auf Gaias Server."""
    from konfig import MODLOG_CHANNEL_ID
    kandidaten = [bot.get_channel(MODLOG_CHANNEL_ID) if MODLOG_CHANNEL_ID else None]
    # Im Protokoll stehen Verwarnungen: nie in einen Kanal ausweichen, den alle lesen können
    kandidaten += [c for c in (bot.server.text_channels if bot.server else [])
                   if c.name == MODLOG_NAME and not c.permissions_for(c.guild.default_role).view_channel]
    kanal = next((c for c in kandidaten if c and c.permissions_for(c.guild.me).send_messages), None)
    if kanal is None:
        print(f"⚠️ Kein Mod-Log-Kanal, in dem Gaia schreiben darf (MODLOG_CHANNEL_ID={MODLOG_CHANNEL_ID}, #{MODLOG_NAME}).")
    return kanal


async def lege_modlog_an(guild):
    """Neuer Kanal nur für den Besitzer (der sieht immer alles), Administratoren und Gaia."""
    return await guild.create_text_channel(MODLOG_NAME, reason="Gaia einrichten", overwrites={
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, embed_links=True,
                                              attach_files=True, read_message_history=True)})


async def modlog(bot, titel: str, text: str, farbe=None, view=None) -> None:
    """Schreibt eine Moderationsaktion in den Mod-Kanal.

    Der konfig-Import in modlog_kanal steht bewusst im Funktionsrumpf: `konfig`
    verlangt beim Import Pflicht-Umgebungsvariablen (DISCORD_TOKEN etc.), die
    in Tests, die nur `parse_dauer`/`dauer_lesbar` aus diesem Modul brauchen,
    nicht gesetzt sind.
    """
    channel = modlog_kanal(bot)
    if channel is None:
        return
    embed = discord.Embed(title=titel, description=text,
                          color=farbe or discord.Color.dark_grey(),
                          timestamp=datetime.now(timezone.utc))
    try:
        await channel.send(embed=embed, **({"view": view} if view else {}))
    except discord.HTTPException as e:
        print(f"⚠️ Mod-Log fehlgeschlagen: {e}")
