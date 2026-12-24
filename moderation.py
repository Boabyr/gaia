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

MODLOG_NAME = "bot-log"  # Rückfall, wenn MODLOG_CHANNEL_ID nicht gesetzt ist


def modlog_kanal(bot):
    """Mod-Kanal: MODLOG_CHANNEL_ID aus der Umgebung, sonst der Textkanal #bot-log."""
    from konfig import MODLOG_CHANNEL_ID
    kanal = bot.get_channel(MODLOG_CHANNEL_ID) if MODLOG_CHANNEL_ID else None
    if kanal is None:
        kanal = next((c for g in getattr(bot, "guilds", []) for c in getattr(g, "text_channels", [])
                      if c.name == MODLOG_NAME), None)
    if kanal is None:
        print(f"⚠️ Mod-Log-Kanal nicht gefunden (MODLOG_CHANNEL_ID={MODLOG_CHANNEL_ID}, #{MODLOG_NAME}).")
    return kanal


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
