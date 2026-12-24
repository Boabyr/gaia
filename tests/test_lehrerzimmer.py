"""Lehrerzimmer: Anmeldung, Ansicht und jede Aktion über echtes HTTP."""
import json
import os
import tempfile
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from aiohttp.test_utils import TestClient, TestServer

import dienste
import quiz
import webserver
import zustand
from cogs.lehrerzimmer import Lehrerzimmer
from moodlecoins import add_moodlecoins, get_moodlecoins
from tests.basis import Basis, mitglied, server
from zeit import jetzt


class LehrerzimmerTest(Basis):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.vip, self.chemie = self.rolle("VIP"), self.rolle("Chemie")
        self.server = server(mitglied(1, "Ada", admin=True), mitglied(2, "Ben"), rollen=[self.vip, self.chemie])
        for ziel, wert in ((type(self.bot), self.server),):
            p = patch.object(ziel, "server", wert)
            p.start()
            self.addCleanup(p.stop)
        self.kanal = MagicMock(id=5)
        self.kanal.send = AsyncMock(return_value=MagicMock(id=7, channel=SimpleNamespace(id=5), add_reaction=AsyncMock()))
        self.kanal.get_partial_message.return_value.edit = AsyncMock()
        self.bot.get_channel = lambda i: self.kanal
        self.bot.get_cog("Gemeinsam").kanal = lambda: self.kanal
        self.web = tempfile.TemporaryDirectory()
        os.mkdir(self.web.name + "/assets")
        for datei, text in (("index.html", "<div id=root>"), ("assets/a.js", "1"), ("../geheim-gaia", "x")):
            with open(os.path.join(self.web.name, datei), "w") as f:
                f.write(text)
        self.cog: Lehrerzimmer = self.bot.get_cog("Lehrerzimmer")
        self.hole = AsyncMock(side_effect=lambda t: {"ada": "1", "ben": "2", "fremd": "3"}.get(t))
        self.tausche = AsyncMock(return_value="ada")
        app = self.cog.baue_app(client_id="42", web_url="https://gaia.test", hole_nutzer=self.hole, static_dir=self.web.name,
                                tausche_code=self.tausche, hole_bild=AsyncMock(return_value=(b"bild", "image/png")))
        self.client = TestClient(TestServer(app))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()
        os.remove(os.path.join(self.web.name, "../geheim-gaia"))
        self.web.cleanup()
        await super().asyncTearDown()

    async def tu(self, aktion, wer="ada", erwartet=200, **mehr):
        r = await self.client.post("/api/aktion", json={"aktion": aktion, **mehr},
                                   headers={"Authorization": f"Bearer {wer}"})
        body = await r.json()
        self.assertEqual(r.status, erwartet, body)
        return body

    async def test_anmeldung(self):
        async def status(kopf):
            return (await self.client.get("/api/stand", headers=kopf)).status
        self.assertEqual(await status({}), 401)
        self.assertEqual(await status({"Authorization": "Bearer kaputt!"}), 401)
        self.hole.assert_not_awaited()
        for _ in range(2):
            self.assertEqual(await status({"Authorization": "Bearer falsch"}), 401)
        self.hole.assert_awaited_once()     # abgelehnt bleibt abgelehnt
        self.assertEqual(await status({"Authorization": "Bearer fremd"}), 403)
        self.assertEqual(await status({"Authorization": "Bearer ada"}), 200)
        for i in range(40):
            letzter = await status({"Authorization": f"Bearer x{i}"})
        self.assertEqual(letzter, 503)
        self.assertLessEqual(self.hole.await_count, webserver.ABFRAGEN_MAX)
        self.assertEqual(await (await self.client.get("/api/konfig")).json(), {"client_id": "42", "browser": True})
        r = await self.client.post("/api/token", json={"code": "abc"})
        self.assertEqual(await r.json(), {"access_token": "ada"})
        self.tausche.assert_awaited_with("abc", None)
        r = await self.client.post("/api/token", json={"code": "abc", "rueckweg": "https://gaia.test/"})
        self.tausche.assert_awaited_with("abc", "https://gaia.test/")
        for schlecht in ({"code": "../x"}, {"code": "abc", "rueckweg": "https://boese.test/"}):
            self.assertEqual((await self.client.post("/api/token", json=schlecht)).status, 400)
        self.hole.side_effect = webserver.DiscordUeberlastet
        self.assertEqual((await self.client.get("/api/stand", headers={"Authorization": "Bearer neu"})).status, 503)

    async def test_zugang_einer_fremden_app_gilt_nicht(self):
        antwort = MagicMock(status=200, json=AsyncMock(return_value={"application": {"id": "42"}, "user": {"id": "1"}}))
        self.cog._session = MagicMock()
        self.cog._session.get.return_value.__aenter__ = AsyncMock(return_value=antwort)
        self.cog._session.close = AsyncMock()
        for unsere, erwartet in (("42", "1"), ("43", None)):
            with patch("konfig.DISCORD_CLIENT_ID", unsere):
                self.assertEqual(await self.cog._hole_nutzer("t"), erwartet)

    async def test_eingang(self):
        c = self.ctx()
        await self.ruf("lehrerzimmer", c)
        self.assertIn("noch nicht", c.send.await_args.args[0])
        self.cog._runner = MagicMock(cleanup=AsyncMock())
        with patch("konfig.WEB_URL", "https://gaia.test"):
            await self.ruf("lehrerzimmer", c)
        self.assertEqual({k.label for k in c.send.await_args.kwargs["view"].children}, {"Im Browser", "In Discord"})

    async def test_dateien(self):
        for pfad, status, inhalt in (("/", 200, "<div id=root>"), ("/irgendwas", 200, "<div id=root>"),
                                     ("/assets/a.js", 200, "1"), ("/assets/fehlt.js", 404, None),
                                     ("/%2e%2e/geheim-gaia", 200, "<div id=root>"), ("/api/bild/1", 200, "bild"),
                                     ("/api/bild/9", 404, None), ("/api/bild/x", 404, None), ("/api/nix", 404, None)):
            r = await self.client.get(pfad)
            self.assertEqual(r.status, status, pfad)
            if inhalt:
                self.assertEqual(await r.text(), inhalt, pfad)

    async def test_stand_und_rechte(self):
        dienste.buche_lernzeit("2", 30)
        s = self.cog.stand("2")
        self.assertEqual(s["ranglisten"]["woche"], {"xp": [["2", 18]], "lernzeit": [["2", 30]]})
        json.dumps(s)
        self.assertIsNone(s["moderation"])
        self.assertEqual(s["namen"]["1"], "Ada")
        self.assertIsNotNone(self.cog.stand("1")["moderation"])
        await self.tu("wort_dazu", "ben", 409, wort="mist")
        await self.tu("wort_vorschlagen", "ben", wort="mist")
        await self.tu("wort_dazu", wort="Mist")
        await self.tu("spruch_neu", "ben", 409, uid="1", text="So ein Mist")
        self.assertEqual(zustand.daten["vorschlaege"], [])
        await self.tu("wort_weg", wort="Mist")
        self.assertEqual(zustand.daten["verbotsworte"], [])

    async def test_katze_und_taegliches(self):
        with patch("katze.schlaeft", return_value=False), patch("random.random", return_value=0.99):
            b = await self.tu("katze_pflegen", was="fuettern")
            self.assertEqual((b["stand"]["katze"]["gefuettert"], b["stand"]["ich"]["coins"]), (1, 5))
            await self.tu("katze_pflegen", erwartet=409, was="baden")
            await self.tu("katze_arzt", erwartet=409)
            b = await self.tu("katze_anpassen", name=" Frau  Mieze ", fell="rot")
            self.assertEqual((b["stand"]["katze"]["name"], b["stand"]["katze"]["fell"]), ("Frau Mieze", "rot"))
            await self.tu("katze_anpassen", erwartet=409, name="x", fell="lila")
        b = await self.tu("tagesbonus")
        self.assertFalse(b["stand"]["ich"]["tagesbonus"])
        await self.tu("tagesbonus", erwartet=409)

    async def test_quiz(self):
        b = await self.tu("quiz_frage", fach="Chemie")
        self.assertEqual(b["frage"]["fach"], "Chemie")
        richtig = quiz._offen["web:1"]["richtig"]
        b = await self.tu("quiz_antwort", nummer=richtig % 3 + 1)
        self.assertEqual((b["richtig"], b["loesung"]), (False, richtig))
        await self.tu("quiz_antwort", erwartet=409, nummer=richtig)
        await self.tu("quiz_frage")
        self.assertTrue((await self.tu("quiz_antwort", nummer=quiz._offen["web:1"]["richtig"]))["richtig"])
        self.assertEqual(get_moodlecoins("1"), 5)

    async def test_gemeinsames(self):
        wann = f"{jetzt() + timedelta(days=2):%Y-%m-%dT18:00}"
        b = await self.tu("treffen_neu", titel="Akkorde", wann=wann, ort="Musiksaal")
        self.assertTrue(b["stand"]["treffen"][0]["beginn"].startswith(wann))
        await self.tu("treffen_neu", erwartet=409, titel="x", wann="morgen")
        await self.tu("treffen_zusage", "ben", nr=1, antwort="vielleicht")
        await self.tu("treffen_absagen", "ben", 409, nr=1)
        await self.tu("treffen_absagen", nr=1)
        self.assertEqual(self.kanal.get_partial_message.return_value.edit.await_count, 2)
        await self.tu("fokus_start", minuten=25, fach="Physik")
        self.assertEqual(self.cog.stand("2")["lernen"]["andere"][0]["uid"], "1")
        await self.tu("fokus_start", "ben", 409, minuten="viel")
        await self.tu("fokus_stopp")
        await self.tu("spruch_neu", uid="2", text="Kreide ist auch nur Kalk")
        await self.tu("spruch_neu", erwartet=409, uid="99", text="x")
        await self.tu("spruch_weg", "ben", nr=1)
        await self.tu("umfrage", frage="Kaffee?", optionen=["Ja", "Nein", ""])
        await self.tu("umfrage", erwartet=409, frage="Noch eine?", optionen=["Ja", "Nein"])   # zu schnell
        await self.tu("umfrage", "ben", 409, frage="Kaffee?", optionen=["Ja"])

    async def test_eigenes(self):
        await self.tu("geburtstag", datum="29.02.")
        self.assertEqual(self.cog.stand("1")["ich"]["geburtstag"], "02-29")
        await self.tu("geburtstag", erwartet=409, datum="31.02.")
        await self.tu("geburtstag", datum=None)
        await self.tu("erinnerung_neu", text="Skript", wann=f"{jetzt() + timedelta(days=1):%Y-%m-%dT09:00}")
        await self.tu("erinnerung_neu", erwartet=409, text="Skript", wann="2020-01-01T09:00")
        self.assertEqual(len(self.cog.stand("1")["ich"]["erinnerungen"]), 1)
        await self.tu("erinnerung_weg", nr=1)
        await self.tu("erinnerung_weg", erwartet=409, nr=1)
        heute = f"{jetzt():%Y-%m-%d}"
        await self.tu("abwesend", von=heute, bis=heute, grund="Schikurs")
        await self.tu("abwesend", erwartet=409, von="x", bis=heute)
        eintrag = self.cog.stand("1")["abwesend"][0]
        await self.tu("abwesend_weg", id=eintrag["id"])
        await self.tu("kaufen", erwartet=409, artikel="rolle_vip")
        add_moodlecoins("1", 50)
        await self.tu("kaufen", artikel="rolle_vip")
        self.server.members[0].add_roles.assert_awaited_once()
        await self.tu("fach", name="Chemie", an=True)
        for name in ("VIP", "Physik", None, ["Chemie"]):    # nur Fächer, die es am Server gibt
            await self.tu("fach", erwartet=409, name=name, an=True)

    async def test_im_timeout_nur_zusehen(self):
        self.server.members[1].is_timed_out.return_value = True
        await self.tu("umfrage", wer="ben", erwartet=409, frage="Wann?", optionen=["Mo", "Di"])
        self.kanal.send.assert_not_awaited()
        r = await self.client.get("/api/stand", headers={"Authorization": "Bearer ben"})
        self.assertEqual(r.status, 200)

    async def test_spielen(self):
        await self.tu("tisch_neu", art="letzte_stunde")
        await self.tu("tisch_start", erwartet=409)
        await self.tu("tisch_dazu", "ben", nr=1)
        await self.tu("tisch_start", "ben", 409)
        await self.tu("tisch_einladen")
        await self.tu("tisch_einladen", erwartet=409)
        await self.tu("tisch_start")
        spiel = self.cog.tische.von("1").spiel
        spiel.dran, spiel.haende[spiel.leute[0]] = 0, ["vertretung"]
        b = await self.tu("spielzug", {"1": "ada", "2": "ben"}[spiel.leute[0]], art="legen",
                          karte="vertretung", fach="biologie")
        self.assertEqual(b["tisch"]["spiel"]["sieger"], [spiel.leute[0]])
        self.assertEqual((get_moodlecoins(spiel.leute[0]), zustand.daten["user_xp"][spiel.leute[0]]), (3, 10))
        r = await self.client.get("/api/tisch", headers={"Authorization": "Bearer ben"})
        self.assertEqual((await r.json())["tisch"]["siege"], {spiel.leute[0]: 1})
        await self.tu("tisch_weg", "ben")
        self.assertIsNone(self.cog.tische.sicht("2"))

    async def test_kaputte_anfragen(self):
        for body in (b"kein json", b"[]", b'{"aktion": ["x"]}', b'{"aktion": "spruch_neu", "text": "\\ud800"}',
                     b'{"aktion": "__init__"}'):
            r = await self.client.post("/api/aktion", data=body, headers={"Authorization": "Bearer ada"})
            self.assertEqual(r.status, 409, body)
