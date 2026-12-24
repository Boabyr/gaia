"""Rollen am Server: welche Gaia braucht, wie sie dort heißen und ob Gaia sie vergeben darf.

Gaia kennt seine Rollen unter festen Namen (konfig.py, shop.py). Heißt eine am Server anders,
ordnet die Moderation sie zu; das steht in daten["rollen"] als Name -> Rollen-ID.
Hier liegt auch die ID der Nachricht, auf der Rollen-Reaktionen zählen. Gespeichert schlägt
dabei die Umgebungsvariable.
"""
import difflib
import os
import re

import discord

import zustand
from fehler import GehtNicht
from konfig import STARTROLLE, level_rewards, reaction_role_map
from shop import list_items
from zustand import daten

SCHLUESSEL = "rollen_message_id"

# Mit einer solchen Rolle könnte sich jedes Mitglied selbst zur Moderation machen
HEIKEL = ("administrator", "manage_guild", "manage_roles", "manage_channels", "manage_messages",
          "manage_webhooks", "manage_nicknames", "manage_threads", "manage_events", "manage_expressions",
          "kick_members", "ban_members", "moderate_members", "mute_members", "deafen_members",
          "move_members", "mention_everyone", "view_audit_log")


def _als_int(wert):
    try:
        return int(str(wert).strip())
    except (TypeError, ValueError):
        return None


def lade_rollen_message_id(global_data: dict, env_wert=None):
    gespeichert = _als_int(global_data.get(SCHLUESSEL))
    if gespeichert is not None:
        return gespeichert
    return _als_int(env_wert)


def setze_rollen_message_id(global_data: dict, message_id, speichere_daten=None):
    wert = _als_int(message_id)
    global_data[SCHLUESSEL] = wert
    if speichere_daten:
        speichere_daten()
    return wert


# ---- Zuordnen ----------------------------------------------------------------------------


def gebraucht() -> list[tuple[str, str]]:
    """(Zweck, Name) aller Rollen, die Gaia vergibt."""
    liste = [("Fach", name) for name in reaction_role_map.values()]
    liste += [("Shop", i["name"]) for i in list_items().values() if i["type"] == "role"]
    liste += [(f"Orden ab Level {level}", name) for level, name in level_rewards.items()]
    if STARTROLLE:
        liste.append(("Neue Mitglieder", STARTROLLE))
    return liste


def finde(guild, name: str):
    """Die Rolle am Server: die zugeordnete, sonst die mit genau diesem Namen."""
    zugeordnet = daten["rollen"].get(name)
    return (discord.utils.find(lambda r: str(r.id) == zugeordnet, guild.roles) if zugeordnet else None) \
        or discord.utils.get(guild.roles, name=name)


def problem(rolle) -> str | None:
    """Warum Gaia diese Rolle nicht vergeben kann oder soll."""
    if rolle.managed:
        return "gehört einem Bot oder Discord"
    if any(getattr(rolle.permissions, recht) for recht in HEIKEL):
        return "hat Rechte der Moderation"
    if not rolle.guild.me.guild_permissions.manage_roles:
        return "Gaia fehlt das Recht „Rollen verwalten“"
    if not rolle.is_assignable():
        return "steht über der Rolle von Gaia"
    return None


async def vergib(member, rolle, grund: str | None = None) -> None:
    """Gibt eine Rolle, aber nie eine mit Moderationsrechten. Jede Vergabe läuft hier durch."""
    if hindernis := problem(rolle):
        raise GehtNicht(f"⚠️ **{rolle.name}** kann ich nicht vergeben: {hindernis}.")
    await member.add_roles(rolle, reason=grund)


async def lege_fehlende_an(guild) -> tuple[list[str], list[str]]:
    """Legt fehlende Rollen ohne jedes Recht an. Gibt (neu, übersprungen) zurück."""
    neu, aehnlich = [], []
    for b in scanne(guild)["braucht"]:
        if b["rolle"]:
            continue
        if b["vorschlag"]:      # „Mathe“ gibt es schon: zuordnen statt doppelt anlegen
            aehnlich.append(f"{b['name']} (vielleicht **{b['vorschlag']['name']}**?)")
            continue
        await guild.create_role(name=b["name"], permissions=discord.Permissions.none(), reason="Gaia einrichten")
        neu.append(b["name"])
    return neu, aehnlich


def ordne_zu(guild, name: str, rollen_id: str) -> str:
    """Verbindet Gaias Rolle mit einer am Server; ohne ID gilt wieder der Name."""
    if name not in [n for _, n in gebraucht()]:
        raise GehtNicht("⚠️ Diese Rolle kennt Gaia nicht.")
    if not rollen_id:
        daten["rollen"].pop(name, None)
        return f"✅ Für **{name}** gilt wieder die Rolle mit diesem Namen."
    rolle = next((r for r in _echte(guild) if str(r.id) == rollen_id), None)
    if rolle is None:
        raise GehtNicht("⚠️ Diese Rolle gibt es am Server nicht mehr.")
    if grund := problem(rolle):
        raise GehtNicht(f"⚠️ **{rolle.name}** geht nicht: {grund}.")
    daten["rollen"][name] = rollen_id
    return f"✅ **{name}** ist jetzt die Rolle **{rolle.name}**."


def _echte(guild) -> list:
    """Alle Rollen außer @everyone, die höchste zuerst."""
    return [r for r in reversed(guild.roles) if not r.is_default()]


def _kern(name: str) -> str:
    return re.sub(r"[^a-zäöüß0-9]", "", name.lower())


def _aehnlich(name: str, rollen: list):
    """Die Rolle, die vermutlich gemeint ist: Mathe für Mathematik, 🧪 Chemie für Chemie."""
    gesucht = _kern(name)
    for r in rollen:
        kern = _kern(r.name)
        if kern == gesucht or min(len(kern), len(gesucht)) >= 4 and (kern in gesucht or gesucht in kern):
            return r
    namen = {_kern(r.name): r for r in rollen}
    treffer = difflib.get_close_matches(gesucht, namen, n=1, cutoff=0.8)
    return namen[treffer[0]] if treffer else None


def scanne(guild) -> dict:
    """Bestandsaufnahme, JSON-fähig: was Gaia braucht und was es am Server gibt."""
    alle = _echte(guild)
    probleme = {r.id: problem(r) for r in alle}
    vergeben = {r.id for _, name in gebraucht() if (r := finde(guild, name))}
    frei = [r for r in alle if not probleme[r.id] and r.id not in vergeben]
    braucht = []
    for zweck, name in gebraucht():
        rolle = finde(guild, name)
        vorschlag = None if rolle else _aehnlich(name, frei)
        braucht.append({"zweck": zweck, "name": name, "rolle": str(rolle.id) if rolle else None,
                        "heisst": rolle.name if rolle else None,
                        "problem": probleme.get(rolle.id) if rolle else None,
                        "zugeordnet": name in daten["rollen"],
                        "vorschlag": {"id": str(vorschlag.id), "name": vorschlag.name} if vorschlag else None})
    return {"braucht": braucht,
            "server": [{"id": str(r.id), "name": r.name, "leute": len(r.members), "problem": probleme[r.id]}
                       for r in alle]}


# ---- Bericht zum Weitergeben ---------------------------------------------------------------

# Mehr braucht Gaia nicht, insbesondere nicht „Administrator“.
BOT_RECHTE = {
    "read_messages": "Kanäle ansehen", "send_messages": "Nachrichten senden",
    "send_messages_in_threads": "Nachrichten in Threads senden", "embed_links": "Links einbetten",
    "attach_files": "Dateien anhängen", "read_message_history": "Nachrichtenverlauf lesen",
    "add_reactions": "Reaktionen hinzufügen", "manage_messages": "Nachrichten verwalten",
    "manage_roles": "Rollen verwalten", "moderate_members": "Mitglieder im Timeout halten",
    "view_audit_log": "Audit-Log einsehen", "connect": "Verbinden", "speak": "Sprechen",
}


def fehlende_rechte(rechte) -> list[str]:
    return [text for recht, text in BOT_RECHTE.items() if not getattr(rechte, recht)]


def _rechte(rolle) -> str:
    if rolle.permissions.administrator:
        return "Administrator (alles)"
    return ", ".join(recht for recht, an in rolle.permissions if an) or "keine eigenen"


def _zelle(text) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def bericht(guild) -> str:
    """Rollen, Rechte und Kanäle als Markdown. Ohne Namen von Mitgliedern."""
    scan, ich = scanne(guild), guild.me
    fehlt = fehlende_rechte(ich.guild_permissions)
    zeilen = [
        f"# Rollen-Scan: {_zelle(guild.name)}", "",
        f"Server-ID `{guild.id}`, {guild.member_count} Mitglieder.", "",
        "## Gaia selbst", "",
        f"- Höchste Rolle: {_zelle(ich.top_role.name)} (Platz {ich.top_role.position})",
        f"- Fehlende Rechte: {', '.join(fehlt) or 'keine'}",
        *(["- Gaia ist Administrator. Das ist nicht nötig, die Rechte aus der README genügen."]
          if ich.guild_permissions.administrator else []),
        "", "## Rollen, die Gaia braucht", "", "| Rolle | Zweck | Am Server | Hinweis |", "|---|---|---|---|"]
    for b in scan["braucht"]:
        hinweis = b["problem"] or (f"vielleicht „{b['vorschlag']['name']}“?" if b["vorschlag"] else "")
        zeilen.append(f"| {_zelle(b['name'])} | {b['zweck']} | {_zelle(b['heisst'] or 'fehlt')} | {_zelle(hinweis)} |")
    zeilen += ["", "## Alle Rollen, die höchste zuerst", "",
               "| Platz | Rolle | ID | Mitglieder | Kann Gaia vergeben? | Rechte |", "|---|---|---|---|---|---|"]
    probleme = {r["id"]: r["problem"] for r in scan["server"]}
    for r in reversed(guild.roles):
        geht = "für alle" if r.is_default() else probleme[str(r.id)] or "ja"
        leute = guild.member_count if r.is_default() else len(r.members)
        zeilen.append(f"| {r.position} | {_zelle(r.name)} | `{r.id}` | {leute} | {_zelle(geht)} | {_rechte(r)} |")
    zeilen += ["", "## Kanäle", "", "| Kanal | Art | ID | Gaia fehlt hier |", "|---|---|---|---|"]
    for k in guild.channels:
        sprache = isinstance(k, (discord.VoiceChannel, discord.StageChannel))
        if not sprache and not isinstance(k, discord.TextChannel):
            continue
        noetig = ("read_messages", "connect", "speak") if sprache else \
            ("read_messages", "send_messages", "embed_links", "read_message_history", "add_reactions")
        rechte = k.permissions_for(ich)
        weg = [BOT_RECHTE[n] for n in noetig if not getattr(rechte, n)]
        zeilen.append(f"| {_zelle(k.name)} | {'Sprache' if sprache else 'Text'} | `{k.id}` | {', '.join(weg)} |")
    return "\n".join(zeilen) + "\n"


def lege_bericht_ab(guild) -> str:
    """Schreibt den Bericht auch in den Datenordner, damit man ihn am Server prüfen kann."""
    text = bericht(guild)
    try:
        with open(os.path.join(zustand.DATEN_ORDNER, "rollen-scan.md"), "w", encoding="utf-8") as f:
            f.write(text)
    except OSError as e:
        print(f"⚠️ rollen-scan.md nicht geschrieben: {e}")
    return text
