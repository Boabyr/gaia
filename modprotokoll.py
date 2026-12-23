"""Moderations-Protokoll: Audit-Log-Einträge als lesbare Meldung für #bot-log.

Jede Moderation (Timeout, Kick, Bann, fremde Nachricht gelöscht, Leute verschoben oder
getrennt, Spitzname geändert, Rollen vergeben) landet mit Namen im Mod-Kanal. So sieht
man, wer seine Rechte überstrapaziert. Aktionen des Bots selbst werden nicht gemeldet.

Hinweis: Discord fasst gelöschte Nachrichten desselben Moderators im selben Kanal
für ein paar Minuten zu einem Eintrag zusammen. Gemeldet wird dann nur der erste.
"""
import discord

ROT, ORANGE, GELB, GRAU = (discord.Color.red(), discord.Color.orange(),
                           discord.Color.gold(), discord.Color.dark_grey())
_FEHLT = object()


def _name(ziel) -> str:
    if ziel is None:
        return "?"
    return getattr(ziel, "mention", None) or str(getattr(ziel, "id", ziel))


def _diff(seite, feld):
    return getattr(seite, feld, _FEHLT)


def _mitglied_geaendert(entry) -> tuple[str, list[str]] | None:
    vor, nach = entry.before, entry.after
    teile, titel = [], "✏️ Mitglied geändert"
    bis = _diff(nach, "timed_out_until")
    if bis is not _FEHLT:
        if bis:
            teile.append(f"Timeout bis {discord.utils.format_dt(bis, 'f')} ({discord.utils.format_dt(bis, 'R')})")
            titel = "⏳ Timeout"
        else:
            teile.append("Timeout aufgehoben")
            titel = "⏳ Timeout aufgehoben"
    nick = _diff(nach, "nick")
    if nick is not _FEHLT:
        alt = _diff(vor, "nick")
        teile.append(f"Spitzname: {(alt if alt is not _FEHLT else None) or '–'} → {nick or '–'}")
    for feld, an, aus in (("mute", "im Sprachkanal stummgeschaltet", "Stummschaltung aufgehoben"),
                          ("deaf", "im Sprachkanal taub geschaltet", "Taubschaltung aufgehoben")):
        wert = _diff(nach, feld)
        if wert is not _FEHLT:
            teile.append(an if wert else aus)
            if wert and titel.startswith("✏️"):
                titel = "🔇 Stummgeschaltet"
    return (titel, teile) if teile else None


def beschreibe(entry, bot_id=None) -> tuple[str, str, discord.Color] | None:
    """(Titel, Text, Farbe) für den Mod-Kanal, oder None, wenn es nichts zu melden gibt."""
    user = getattr(entry, "user", None)
    if user is None or (bot_id is not None and getattr(user, "id", None) == bot_id):
        return None
    A = discord.AuditLogAction
    aktion = entry.action
    extra = getattr(entry, "extra", None)
    wer = f"**Wer:** {_name(user)}"
    wen = f"\n**Wen:** {_name(entry.target)}" if getattr(entry, "target", None) is not None else ""
    grund = f"\n**Grund:** {entry.reason}" if getattr(entry, "reason", None) else ""

    if aktion == A.kick:
        return "👢 Kick", wer + wen + grund, ROT
    if aktion == A.ban:
        return "🔨 Bann", wer + wen + grund, ROT
    if aktion == A.unban:
        return "🕊️ Bann aufgehoben", wer + wen + grund, GRAU
    if aktion == A.member_update:
        geaendert = _mitglied_geaendert(entry)
        if geaendert is None:
            return None
        titel, teile = geaendert
        farbe = ORANGE if titel.startswith(("⏳ Timeout", "🔇")) and "aufgehoben" not in titel else GRAU
        return titel, wer + wen + "\n" + "\n".join(teile) + grund, farbe
    if aktion == A.member_role_update:
        dazu = [r.name for r in (_diff(entry.after, "roles") if _diff(entry.after, "roles") is not _FEHLT else [])]
        weg = [r.name for r in (_diff(entry.before, "roles") if _diff(entry.before, "roles") is not _FEHLT else [])]
        teile = ([f"+ {', '.join(dazu)}"] if dazu else []) + ([f"− {', '.join(weg)}"] if weg else [])
        if not teile:
            return None
        return "🎭 Rollen geändert", wer + wen + "\n" + "\n".join(teile) + grund, GRAU
    if aktion == A.member_move:
        anzahl = getattr(extra, "count", 1)
        kanal = getattr(extra, "channel", None)
        return "↪️ Im Sprachkanal verschoben", f"{wer}\n{anzahl} Person(en) nach {_name(kanal)} verschoben", GELB
    if aktion == A.member_disconnect:
        anzahl = getattr(extra, "count", 1)
        return "🔌 Aus dem Sprachkanal geworfen", f"{wer}\n{anzahl} Person(en) getrennt", GELB
    if aktion == A.message_delete:
        kanal = getattr(extra, "channel", None)
        return "🗑️ Fremde Nachricht gelöscht", f"{wer}\n**Von:** {_name(entry.target)} in {_name(kanal)}", GELB
    if aktion == A.message_bulk_delete:
        anzahl = getattr(extra, "count", "?")
        return "🧹 Nachrichten massenhaft gelöscht", f"{wer}\n{anzahl} Nachrichten in {_name(entry.target)}", ORANGE
    return None
