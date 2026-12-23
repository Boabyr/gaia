"""yt-dlp als eigener Prozess: Tonadresse zu einem Video holen und yt-dlp aktuell halten.

Ohne Discord. `starte` ist `asyncio.create_subprocess_exec`, Tests geben einen Ersatz mit.
Die Texte in TonFehler sehen Mitglieder; Einzelheiten stehen nur im Log.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import signal
import sys

log = logging.getLogger(__name__)

YTDLP_TIMEOUT = 30
PIP_TIMEOUT = 180
VID_MUSTER = re.compile(r"[A-Za-z0-9_-]{11}")


class TonFehler(Exception):
    """Kein Ton zu holen. Der Text ist für Mitglieder gedacht."""


async def _lauf(args, starte, timeout):
    """Prozess laufen lassen -> (Exit-Code, stdout, stderr).

    Bei Timeout oder Abbruch wird er gekillt und eingesammelt, sonst bleibt ein Zombie.
    """
    # Eigene Prozessgruppe: yt-dlp startet Deno, und der muss beim Killen mit weg
    prozess = await starte(*args, stdout=asyncio.subprocess.PIPE,
                           stderr=asyncio.subprocess.PIPE, start_new_session=True)
    try:
        aus, err = await asyncio.wait_for(prozess.communicate(), timeout)
    except BaseException:
        try:
            pid = getattr(prozess, "pid", None)
            if pid:
                os.killpg(pid, signal.SIGKILL)
            else:
                prozess.kill()
        except ProcessLookupError:
            pass  # war schon von selbst fertig
        await prozess.wait()
        raise
    return prozess.returncode, aus, err


def _letzte_zeile(text: bytes) -> str:
    zeilen = text.decode("utf-8", "replace").strip().splitlines()
    return zeilen[-1] if zeilen else ""


# Fragt YouTube nach "Sign in to confirm you're not a bot", klappt es oft noch über
# den visionOS-Zugang (am Hetzner-Server 2026-12-23 so gesehen).
ERSATZ_ZUGANG = "visionos"
BOT_SPERRE = ("confirm you", "not a bot")


# YouTube sperrt Rechenzentren. JUKEBOX_PROXY zeigt auf einen HTTP-Proxy, der über
# einen Heimanschluss hinausgeht (discord-bots: docs/jukebox-heimtunnel.md). Abruf
# und Ton müssen beide darüber laufen: die Tonadresse gilt nur für die abrufende IP.
PROXY_VAR = "JUKEBOX_PROXY"
TUNNEL_ZU = ("unable to connect to proxy", "proxyerror", "tunnel connection failed")


def proxy() -> str | None:
    return os.environ.get(PROXY_VAR) or None


def _argumente(vid: str, zugang: str | None) -> list:
    args = ["yt-dlp", "-J", "-f", "bestaudio", "--no-playlist", "--no-warnings"]
    if proxy():
        args += ["--proxy", proxy()]
    if zugang:
        args += ["--extractor-args", f"youtube:player_client={zugang}"]
    cookies = os.environ.get("YTDLP_COOKIES")
    if cookies:
        args += ["--cookies", cookies]
    return args + ["--", f"https://www.youtube.com/watch?v={vid}"]


async def hole_ton(vid, *, starte=asyncio.create_subprocess_exec,
                   timeout=YTDLP_TIMEOUT) -> dict:
    """{"url", "titel", "dauer"} zum Video; `dauer` ist bei Livestreams None.

    Sperrt YouTube den Standardzugang als Bot, wird einmal über ERSATZ_ZUGANG nachgefragt.
    """
    if not isinstance(vid, str) or not VID_MUSTER.fullmatch(vid):
        raise TonFehler("Das ist kein YouTube-Video.")

    for zugang in (None, ERSATZ_ZUGANG):
        try:
            code, aus, err = await _lauf(_argumente(vid, zugang), starte, timeout)
        except asyncio.TimeoutError:  # vor OSError: ist selbst einer
            log.warning("yt-dlp %s: nach %s s abgebrochen", vid, timeout)
            raise TonFehler("YouTube antwortet nicht.") from None
        except OSError as e:
            log.error("yt-dlp laesst sich nicht starten: %s", e)
            raise TonFehler("Das Laden von YouTube ist nicht eingerichtet.") from None
        if code == 0:
            break
        letzte = _letzte_zeile(err)
        log.warning("yt-dlp %s (%s): Exit %s, %s", vid, zugang or "standard", code, letzte)
        klein = err.decode("utf-8", "replace").lower()
        if proxy() and any(m in klein for m in TUNNEL_ZU):
            raise TonFehler("Der Weg zu YouTube ist gerade zu (JUKEBOX_PROXY).")
        gesperrt = any(m in klein for m in BOT_SPERRE)
        if not gesperrt or zugang:
            raise TonFehler("YouTube gibt dieses Stück nicht her.")

    try:
        daten = json.loads(aus)
        url = daten.get("url") or daten["requested_formats"][0]["url"]
        titel, dauer = daten.get("title") or vid, daten.get("duration")
    except (ValueError, AttributeError, KeyError, IndexError, TypeError):
        log.warning("yt-dlp %s: unbrauchbare Antwort, %s", vid, _letzte_zeile(err))
        raise TonFehler("YouTube hat unbrauchbar geantwortet.") from None
    if not url:
        log.warning("yt-dlp %s: keine Tonadresse", vid)
        raise TonFehler("Für dieses Stück gibt es keinen Ton.")
    return {"url": url, "titel": titel, "dauer": dauer}


async def _version(starte) -> str:
    try:
        code, aus, _ = await _lauf(["yt-dlp", "--version"], starte, YTDLP_TIMEOUT)
    except (asyncio.TimeoutError, OSError):
        return "?"
    return _letzte_zeile(aus) if code == 0 else "?"


async def aktualisiere(starte=asyncio.create_subprocess_exec) -> bool:
    """yt-dlp per pip hochziehen. True, wenn pip sauber durchlief."""
    alt = await _version(starte)
    try:
        code, _, err = await _lauf(
            [sys.executable, "-m", "pip", "install", "-q", "-U", "yt-dlp[default]"],
            starte, PIP_TIMEOUT)
    except asyncio.TimeoutError:
        log.warning("yt-dlp-Update: nach %s s abgebrochen", PIP_TIMEOUT)
        return False
    except OSError as e:
        log.warning("yt-dlp-Update: pip laesst sich nicht starten: %s", e)
        return False
    if code != 0:
        log.warning("yt-dlp-Update: Exit %s, %s", code, _letzte_zeile(err))
        return False
    log.info("yt-dlp aktualisiert: %s -> %s", alt, await _version(starte))
    return True
