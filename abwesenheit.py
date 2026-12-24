import discord
from datetime import date, datetime, time, timezone, timedelta

import zeit


# ---------------------------------------------------------------------------------------
# Hilfsfunktionen

def _eintraege(uid: str, global_data: dict) -> list[dict]:
    """Alle Einträge einer Person. Früher gab es nur einen, der lag ohne Liste da."""
    roh = global_data.get("abwesenheiten", {}).get(uid) or []
    return [roh] if isinstance(roh, dict) else roh


def _setze(uid: str, eintraege: list[dict], global_data: dict) -> None:
    if eintraege:
        global_data.setdefault("abwesenheiten", {})[uid] = eintraege
    else:
        global_data.get("abwesenheiten", {}).pop(uid, None)


def _neue_nr(eintraege: list[dict]) -> int:
    return max((e.get("nr", 0) for e in eintraege), default=0) + 1


def _laeuft(eintrag: dict, jetzt: datetime) -> bool:
    return _beginn(eintrag) <= jetzt < datetime.fromisoformat(eintrag["bis"])


def ist_abwesend(uid: str, global_data: dict) -> bool:
    jetzt = datetime.now(timezone.utc)
    return any(_laeuft(e, jetzt) for e in _eintraege(uid, global_data))


def _beginn(eintrag: dict) -> datetime:
    """"von" fehlt bei allem, was über den Befehl kommt: gilt ab sofort."""
    return (datetime.fromisoformat(eintrag["von"]) if eintrag.get("von")
            else datetime.min.replace(tzinfo=timezone.utc))


# ---------------------------------------------------------------------------------------
# Abwesenheit mit Datum von/bis. "von" und "bis" liegen als Zeitpunkte in Wiener Zeit.

GRUND_MAX = 100
TAGE_MAX = 365
URLAUBE_MAX = 10
RUECKKEHR_STUNDEN = range(9, 22)    # Gruß nicht mitten in der Nacht


def _datum(wert) -> date:
    try:
        return date.fromisoformat(wert)
    except (TypeError, ValueError):
        raise ValueError("Das Datum verstehe ich nicht (JJJJ-MM-TT).") from None


def trage_urlaub_ein(uid: str, von, bis, grund, global_data: dict, speichere_daten,
                     jetzt: datetime | None = None) -> str:
    """Urlaub von/bis (JJJJ-MM-TT, beide Tage zählen mit)."""
    heute = zeit.nach_wien(jetzt or zeit.jetzt()).date()
    von, bis = _datum(von), _datum(bis)
    if bis < von:
        raise ValueError("Das Ende liegt vor dem Anfang. Bitte tausch die Daten.")
    if bis < heute:
        raise ValueError("Der Urlaub ist schon vorbei.")
    if (bis - von).days >= TAGE_MAX or (von - heute).days > TAGE_MAX:
        raise ValueError("Höchstens ein Jahr.")
    grund = " ".join(grund.split()) if isinstance(grund, str) else ""
    if len(grund) > GRUND_MAX:
        raise ValueError(f"Der Grund darf höchstens {GRUND_MAX} Zeichen haben.")
    ab, ende = datetime.combine(von, time.min, zeit.TZ), datetime.combine(bis, time(23, 59), zeit.TZ)
    bisher = _eintraege(uid, global_data)
    if any(_beginn(e) <= ende and ab < datetime.fromisoformat(e["bis"]) for e in bisher):
        raise ValueError("Für diese Zeit bist du schon eingetragen.")
    if len(bisher) >= URLAUBE_MAX:
        raise ValueError(f"Mehr als {URLAUBE_MAX} Einträge gehen nicht.")
    _setze(uid, [*bisher, {"nr": _neue_nr(bisher), "von": ab.isoformat(), "bis": ende.isoformat(),
                           "grund": grund}], global_data)
    speichere_daten()
    if von > heute:
        return "Eingetragen. Bis dahin sehen wir uns noch."
    return "Eingetragen. Erhol dich gut."


def streiche_urlaub(uid: str, global_data: dict, speichere_daten,
                    jetzt: datetime | None = None, nr: int | None = None) -> str:
    """Streicht den Urlaub mit dieser Nummer, ohne Nummer alles, was gerade läuft."""
    jetzt = jetzt or zeit.jetzt()
    bisher = _eintraege(uid, global_data)
    weg = [e for e in bisher if (_laeuft(e, jetzt) if nr is None else e.get("nr", 0) == nr)]
    if not weg:
        raise ValueError("Du bist gar nicht weg.")
    war_weg = any(_laeuft(e, jetzt) for e in weg)
    _setze(uid, [e for e in bisher if e not in weg], global_data)
    speichere_daten()
    return "Willkommen zurück. Schön, dass du wieder da bist." if war_weg else "Gestrichen."


def urlaube(global_data: dict, jetzt: datetime | None = None) -> list[dict]:
    """Laufende und geplante, die laufenden zuerst. Kaputte Einträge fallen heraus."""
    jetzt = jetzt or zeit.jetzt()
    liste = []
    for uid in global_data.get("abwesenheiten", {}):
        for eintrag in _eintraege(uid, global_data):
            try:
                bis = datetime.fromisoformat(eintrag["bis"])
                weg = _beginn(eintrag) <= jetzt
                von = (zeit.nach_wien(datetime.fromisoformat(eintrag["von"])).date().isoformat()
                       if eintrag.get("von") else None)
                if bis <= jetzt:
                    continue
            except (KeyError, TypeError, ValueError):
                continue
            liste.append({"id": eintrag.get("nr", 0), "uid": uid, "von": von,
                          "bis": zeit.nach_wien(bis).date().isoformat(),
                          "grund": eintrag.get("grund") or "", "weg": weg})
    return sorted(liste, key=lambda u: (not u["weg"], u["bis"] if u["weg"] else u["von"], u["uid"]))


def abwesenheit_eintragen(uid: str, tage: int, grund: str, global_data: dict, speichere_daten):
    """Ab sofort weg. Ersetzt, was gerade läuft; geplante Urlaube bleiben."""
    jetzt = datetime.now(timezone.utc)
    geplant = [e for e in _eintraege(uid, global_data) if _beginn(e) > jetzt]
    _setze(uid, [{"nr": _neue_nr(geplant), "bis": (jetzt + timedelta(days=tage)).isoformat(),
                  "grund": grund}, *geplant], global_data)
    speichere_daten()


def nimm_abgelaufene(global_data: dict) -> list[str]:
    """Räumt vorbei gegangene Einträge weg. Liefert, wer damit wieder da ist (Rückkehrgruß)."""
    jetzt = datetime.now(timezone.utc)
    zurueck = []
    for uid in list(global_data.get("abwesenheiten", {})):
        alle = _eintraege(uid, global_data)
        rest = [e for e in alle if datetime.fromisoformat(e["bis"]) > jetzt]
        if len(rest) < len(alle):
            _setze(uid, rest, global_data)
            if not any(_laeuft(e, jetzt) for e in rest):
                zurueck.append(uid)
    return zurueck


# ---------------------------------------------------------------------------------------
# Commands

async def cmd_abwesend(ctx, tage: int, grund: str, global_data: dict, speichere_daten):
    if tage < 1 or tage > 365:
        await ctx.send("⚠️ Bitte gib eine Anzahl von 1–365 Tagen an.")
        return
    uid = str(ctx.author.id)
    abwesenheit_eintragen(uid, tage, grund, global_data, speichere_daten)
    bis = datetime.now(timezone.utc) + timedelta(days=tage)
    await ctx.send(
        f"🏖️ **{ctx.author.display_name}** ist jetzt abwesend bis **{bis.strftime('%d.%m.%Y')}**.\n"
        f"Grund: _{grund}_\nBis bald, dein Platz bleibt frei! 📚"
    )


async def cmd_zurueck(ctx, global_data: dict, speichere_daten):
    uid = str(ctx.author.id)
    if not ist_abwesend(uid, global_data):
        await ctx.send("⚠️ Du warst gar nicht als abwesend eingetragen.")
        return
    streiche_urlaub(uid, global_data, speichere_daten)
    await ctx.send(
        f"🎉 Willkommen zurück, **{ctx.author.display_name}**! "
        f"Die Lernrunde hat auf dich gewartet. 📚"
    )


async def cmd_abwesenheit_liste(ctx, global_data: dict):
    liste = urlaube(global_data)
    if not liste:
        await ctx.send("✅ Gerade ist niemand abwesend – alle sind da!")
        return

    def tag(iso: str) -> str:
        return date.fromisoformat(iso).strftime("%d.%m.%Y")

    lines = []
    for u in liste:
        member = ctx.guild.get_member(int(u["uid"]))
        name = member.display_name if member else f"User {u['uid']}"
        ab = "" if u["weg"] else f"ab {tag(u['von'])} "
        lines.append(f"**{name}** – {ab}bis {tag(u['bis'])} | _{u['grund'] or '–'}_")
    if len(lines) > 20:
        lines[20:] = [f"… und {len(lines) - 20} weitere"]

    embed = discord.Embed(
        title="🏖️ Gerade abwesend",
        description="\n".join(lines),
        color=discord.Color.blurple()
    )
    await ctx.send(embed=embed)


# ---------------------------------------------------------------------------------------
# Task: Rückkehrsgrüße (läuft minütlich in cogs/erinnerungen.py)

async def pruefe_rueckkehr(client, global_data, speichere_daten, greetings_channel_id: int):
    if zeit.jetzt().hour not in RUECKKEHR_STUNDEN:
        return
    channel = client.get_channel(greetings_channel_id)
    if not channel:
        return
    zurueck = nimm_abgelaufene(global_data)
    if zurueck:
        speichere_daten()       # vor dem Senden: lieber ein Gruß zu wenig als jede Minute einer

    for uid in zurueck:
        member = channel.guild.get_member(int(uid))
        name = member.mention if member else f"<@{uid}>"
        await channel.send(
            f"🎉 {name} ist wieder zurück! Willkommen, die Lernrunde freut sich. 📚"
        )
