"""Webserver für das Lehrerzimmer: Anmeldung über Discord, Schnittstelle, Web-App.

Läuft im Bot-Prozess auf derselben Event-Loop. Was es zu sehen und zu tun gibt, steht in
cogs/lehrerzimmer.py; hier geht es nur darum, wer fragt und ob er darf.
"""
import asyncio
import json
import logging
import os
import re
import time
from collections import deque

import aiohttp
from aiohttp import web

from fehler import GehtNicht

log = logging.getLogger(__name__)
NETZFEHLER = (aiohttp.ClientError, asyncio.TimeoutError)
TOKEN_MUSTER = re.compile(r"[A-Za-z0-9._-]{1,200}")
CODE_MUSTER = re.compile(r"[A-Za-z0-9]{1,100}")
MERKEN_SEKUNDEN = 600
# Discord sperrt IPs mit vielen fehlgeschlagenen Anmeldungen, darum nie ungebremst nachfragen
ABFRAGEN_MAX, ABFRAGEN_FENSTER = 30, 60
BILD_SEKUNDEN, BILDER_MAX = 3600, 300
UEBERLASTET = "Gerade ist viel los. Versuch es in einer Minute noch einmal."


class DiscordUeberlastet(Exception):
    """Discord antwortet mit 429 oder 5xx."""


class Abbruch(Exception):
    def __init__(self, status: int, fehler: str):
        super().__init__(fehler)
        self.status, self.fehler = status, fehler


class Takt:
    """Höchstens so viele Anfragen an Discord je Minute."""

    def __init__(self, uhr):
        self._uhr, self._zeiten = uhr, deque()

    def pruefe(self) -> None:
        jetzt = self._uhr()
        while self._zeiten and self._zeiten[0] <= jetzt - ABFRAGEN_FENSTER:
            self._zeiten.popleft()
        if len(self._zeiten) >= ABFRAGEN_MAX:
            raise Abbruch(503, UEBERLASTET)
        self._zeiten.append(jetzt)


class Anmeldung:
    """Token -> User-ID, mit Gedächtnis auch für abgelehnte Tokens."""

    def __init__(self, hole_nutzer, uhr=time.monotonic):
        self._hole, self._uhr, self._takt = hole_nutzer, uhr, Takt(uhr)
        self._bekannt: dict[str, tuple[str | None, float]] = {}

    async def nutzer(self, token: str) -> str | None:
        jetzt = self._uhr()
        treffer = self._bekannt.get(token)
        if treffer and treffer[1] > jetzt:
            return treffer[0]
        self._takt.pruefe()
        uid = await self._hole(token)
        self._bekannt = {t: w for t, w in self._bekannt.items() if w[1] > jetzt}
        self._bekannt[token] = (uid, jetzt + MERKEN_SEKUNDEN)
        return uid


async def _json_body(request: web.Request) -> dict:
    try:
        body = await request.json()
        # Halbe Surrogate sind gültiges JSON, aber nicht speicherbar: Einmal in den Daten,
        # scheitert jedes weitere speichern().
        json.dumps(body, ensure_ascii=False).encode("utf-8")
    except Exception:
        return {}
    return body if isinstance(body, dict) else {}


def baue_app(*, client_id: str, web_url: str, tausche_code, hole_nutzer, ist_mitglied, hole_bild,
             stand, aktion, tisch, musik, static_dir: str) -> web.Application:
    """stand(uid), tisch(uid) und musik(uid) liefern JSON-Daten, aktion(uid, body) (async) ebenso."""
    anmeldung, tausch_takt = Anmeldung(hole_nutzer), Takt(time.monotonic)
    bilder: dict[str, tuple[bytes, str, float]] = {}

    @web.middleware
    async def fehler_abfangen(request, handler):
        try:
            return await handler(request)
        except GehtNicht as e:
            return web.json_response({"fehler": str(e)}, status=409)
        except Abbruch as e:
            return web.json_response({"fehler": e.fehler}, status=e.status)
        except DiscordUeberlastet:
            return web.json_response({"fehler": UEBERLASTET}, status=503)
        except NETZFEHLER:
            return web.json_response({"fehler": "Discord ist gerade nicht erreichbar."}, status=502)
        except web.HTTPException:
            raise
        except Exception:
            log.exception("Lehrerzimmer: %s %s", request.method, request.path)
            return web.json_response({"fehler": "Da ist etwas schiefgegangen."}, status=500)

    async def wer(request) -> str:
        kopf = request.headers.get("Authorization", "")
        token = kopf.removeprefix("Bearer ").strip()
        uid = await anmeldung.nutzer(token) if TOKEN_MUSTER.fullmatch(token) else None
        if not uid:
            raise Abbruch(401, "Du bist nicht angemeldet.")
        if not ist_mitglied(uid):
            raise Abbruch(403, "Das Lehrerzimmer ist nur für Mitglieder unseres Servers.")
        return uid

    async def konfig(request):
        return web.json_response({"client_id": client_id, "browser": bool(web_url)})   # öffentlich, kein Geheimnis

    async def token(request):
        body = await _json_body(request)
        code, rueckweg = body.get("code"), body.get("rueckweg")
        if not isinstance(code, str) or not CODE_MUSTER.fullmatch(code):
            raise Abbruch(400, "Der Anmeldecode fehlt.")
        if rueckweg is not None and rueckweg != f"{web_url}/":
            raise Abbruch(400, "Diese Adresse ist nicht für die Anmeldung eingerichtet (WEB_URL).")
        tausch_takt.pruefe()
        zugang = await tausche_code(code, rueckweg)
        if not zugang:
            raise Abbruch(502, "Die Anmeldung bei Discord hat nicht geklappt.")
        return web.json_response({"access_token": zugang})

    async def hole_stand(request):
        return web.json_response(stand(await wer(request)))

    async def hole_tisch(request):
        return web.json_response(tisch(await wer(request)))

    async def hole_musik(request):
        return web.json_response(musik(await wer(request)))

    async def tu_etwas(request):
        uid = await wer(request)
        return web.json_response(await aktion(uid, await _json_body(request)))

    async def bild(request):
        # Ohne Anmeldung, weil <img> keine Kopfzeile schickt; Profilbilder sind ohnehin öffentlich
        uid = request.match_info["uid"]
        if not ist_mitglied(uid):
            raise web.HTTPNotFound()
        treffer = bilder.get(uid)
        if treffer is None or treffer[2] < time.monotonic():
            neu = await hole_bild(uid)
            if neu is None:
                raise web.HTTPNotFound()
            if len(bilder) >= BILDER_MAX:
                bilder.clear()
            treffer = bilder[uid] = (*neu, time.monotonic() + BILD_SEKUNDEN)
        return web.Response(body=treffer[0], content_type=treffer[1],
                            headers={"Cache-Control": f"max-age={BILD_SEKUNDEN}"})

    async def unbekannt(request):
        raise Abbruch(404, "Das gibt es nicht.")

    async def statisch(request):
        wurzel = os.path.realpath(static_dir)
        gefragt = request.match_info["pfad"]
        pfad = os.path.realpath(os.path.join(wurzel, gefragt))
        if os.path.commonpath([wurzel, pfad]) != wurzel or not os.path.isfile(pfad):
            if gefragt.startswith("assets/"):       # ehrlich 404, sonst bekäme der Browser HTML als JS
                raise web.HTTPNotFound()
            pfad = os.path.join(wurzel, "index.html")
            if not os.path.isfile(pfad):
                raise web.HTTPNotFound()
        # Die Dateien in assets/ haben einen Hash im Namen, index.html muss immer frisch sein
        dauer = "max-age=31536000, immutable" if gefragt.startswith("assets/") else "no-cache"
        return web.FileResponse(pfad, headers={"Cache-Control": dauer})

    app = web.Application(middlewares=[fehler_abfangen], client_max_size=64 * 1024)
    app.router.add_get("/api/konfig", konfig)
    app.router.add_post("/api/token", token)
    app.router.add_get("/api/stand", hole_stand)
    app.router.add_get("/api/tisch", hole_tisch)
    app.router.add_get("/api/musik", hole_musik)
    app.router.add_post("/api/aktion", tu_etwas)
    app.router.add_get("/api/bild/{uid}", bild)
    app.router.add_route("*", "/api/{rest:.*}", unbekannt)
    app.router.add_get("/{pfad:.*}", statisch)
    return app
