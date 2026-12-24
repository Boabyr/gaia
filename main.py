"""Startpunkt von Gaia: Bot anlegen, Cogs laden, Slash-Befehle anmelden."""
import logging

import discord
from discord.ext import commands

import rollen
import zustand
from konfig import ROLLEN_MESSAGE_ID_ENV, SERVER_ID, TOKEN
from rollen import lade_rollen_message_id

COGS = ["xp", "coins", "quiz", "katze", "spass", "erinnerungen", "geburtstage",
        "abwesenheit", "gemeinsam", "pinnwand", "jukebox", "lehrerzimmer", "moderation", "verwaltung", "kern"]

# Slash-Befehl -> Recht, ab dem Discord ihn im Menü zeigt. Geprüft wird trotzdem im Befehl.
ADMIN_RECHTE = {
    "warn": "kick_members", "verwarnungen": "kick_members",
    "mute": "moderate_members", "unmute": "moderate_members",
    **dict.fromkeys(["verwarnungen_loeschen", "verbot_liste", "verbot_hinzufuegen", "verbot_loeschen",
                     "addxp", "removexp", "geburtstag_admin", "geburtstag_admin_loeschen",
                     "einrichten", "rollenmenue", "rollenscan", "rollenmessage", "export"], "administrator"),
}


class GaiaBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents, help_command=None,
                         allowed_mentions=discord.AllowedMentions(everyone=False, roles=False))
        self.rollen_message_id = None
        self._angemeldet = False

    @property
    def server(self):
        """Der Server, um den es geht: SERVER_ID, sonst der erste."""
        return self.get_guild(SERVER_ID) if SERVER_ID else next(iter(self.guilds), None)

    async def on_message(self, message):
        # cogs/kern.py ruft process_commands selbst auf, sonst liefe jeder Befehl doppelt
        return

    async def setup_hook(self):
        self.rollen_message_id = lade_rollen_message_id(zustand.daten, ROLLEN_MESSAGE_ID_ENV)
        for name in COGS:
            await self.load_extension(f"cogs.{name}")
        for name, recht in ADMIN_RECHTE.items():
            self.tree.get_command(name).default_permissions = discord.Permissions(**{recht: True})

    async def on_ready(self):
        print(f"✅ Gaia ist online als {self.user}")
        if self._angemeldet:  # on_ready kommt nach jedem Verbindungsabbruch wieder
            return
        self._angemeldet = True
        if self.server:
            try:
                rollen.lege_bericht_ab(self.server)
            except Exception:       # nur ein Bericht, daran darf der Start nicht scheitern
                logging.exception("Rollen-Scan beim Start")
        server = [discord.Object(id=SERVER_ID)] if SERVER_ID else self.guilds
        for guild in server:
            try:
                self.tree.copy_global_to(guild=guild)
                print(f"✅ {len(await self.tree.sync(guild=guild))} Slash-Befehle auf Server {guild.id}.")
            except discord.HTTPException:
                logging.exception("Slash-Befehle auf %s nicht angemeldet (!-Befehle gehen trotzdem)", guild.id)

    async def close(self):
        await super().close()
        if zustand.speicher is not None:
            zustand.speichern()
            zustand.schliessen()
            zustand.speicher = None


def main():
    if not TOKEN:
        raise SystemExit("DISCORD_TOKEN fehlt. Siehe README, Abschnitt Einrichtung.")
    zustand.starten()
    GaiaBot().run(TOKEN, root_logger=True)


if __name__ == "__main__":
    main()
