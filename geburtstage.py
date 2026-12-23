import calendar
import json
import os
import discord
from datetime import datetime, timedelta

from zeit import TZ, jetzt


FEIERTAGE_DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "feiertage.json")
VORWARNUNG_TAGE = 3  # Vorlauf für die Geburtstags-Ankündigung


# ---------------------------------------------------------------------------------------
# Osterdatum berechnen (Gaußsche Formel)

def berechne_ostern(jahr: int) -> datetime:
    a = jahr % 19
    b = jahr // 100
    c = jahr % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    monat = (h + l - 7 * m + 114) // 31
    tag = ((h + l - 7 * m + 114) % 31) + 1
    return datetime(jahr, monat, tag)


# ---------------------------------------------------------------------------------------
# Feiertage laden (mit Osterberechnung)

def lade_feiertage() -> list[dict]:
    with open(FEIERTAGE_DATEI, "r", encoding="utf-8") as f:
        rohdaten = json.load(f)

    heute = jetzt()
    ostern = berechne_ostern(heute.year)
    ergebnis = []

    for key, eintrag in rohdaten.items():
        if "easter_offset" in eintrag:
            datum = ostern + timedelta(days=eintrag["easter_offset"])
            ergebnis.append({
                "key": key,
                "name": eintrag["name"],
                "nachricht": eintrag["nachricht"],
                "month": datum.month,
                "day": datum.day
            })
        else:
            ergebnis.append({
                "key": key,
                "name": eintrag["name"],
                "nachricht": eintrag["nachricht"],
                "month": eintrag["month"],
                "day": eintrag["day"]
            })

    return ergebnis


# ---------------------------------------------------------------------------------------
# Heutige Feiertage ermitteln

def heutige_feiertage() -> list[dict]:
    heute = jetzt()
    return [
        f for f in lade_feiertage()
        if f["month"] == heute.month and f["day"] == heute.day
    ]


# ---------------------------------------------------------------------------------------
# Geburtstage laden und speichern

def parse_geburtstag(text: str) -> tuple[int, int]:
    """'15.03' oder '15.03.' -> (tag, monat). ValueError bei allem, was es nicht gibt."""
    tag, monat = (int(teil) for teil in text.strip().rstrip(".").split("."))
    datetime(2024, monat, tag)  # Schaltjahr: der 29.2. ist erlaubt, der 31.2. nicht
    return tag, monat


def _am(jahr: int, monat: int, tag: int) -> datetime:
    """Geburtstag in diesem Jahr; der 29.2. wird sonst am 28.2. gefeiert."""
    if (monat, tag) == (2, 29) and not calendar.isleap(jahr):
        tag = 28
    return datetime(jahr, monat, tag, tzinfo=TZ)


def naechster_geburtstag(monat: int, tag: int, heute: datetime) -> datetime:
    """Nächster Termin ab heute (0 Uhr)."""
    dieses_jahr = _am(heute.year, monat, tag)
    if dieses_jahr.date() < heute.date():
        return _am(heute.year + 1, monat, tag)
    return dieses_jahr


def _am_tag(global_data: dict, tag) -> list[str]:
    treffer = []
    for uid, datum in lade_geburtstage(global_data).items():
        monat, geb_tag = (int(teil) for teil in datum.split("-"))
        if _am(tag.year, monat, geb_tag).date() == tag:
            treffer.append(uid)
    return treffer


def lade_geburtstage(global_data: dict) -> dict:
    return global_data.get("geburtstage", {})


def speichere_geburtstag(uid: str, datum: str, global_data: dict, speichere_daten):
    if "geburtstage" not in global_data:
        global_data["geburtstage"] = {}
    global_data["geburtstage"][uid] = datum
    speichere_daten()


def loesche_geburtstag(uid: str, global_data: dict, speichere_daten):
    if "geburtstage" in global_data and uid in global_data["geburtstage"]:
        del global_data["geburtstage"][uid]
        speichere_daten()
        return True
    return False


# ---------------------------------------------------------------------------------------
# Heutige Geburtstagskinder ermitteln

def heutige_geburtstagskinder(global_data: dict) -> list[str]:
    return _am_tag(global_data, jetzt().date())


def kommende_geburtstage(global_data: dict, tage: int = 3, heute=None) -> list[str]:
    """UIDs, die in genau `tage` Tagen Geburtstag haben (für die Vorwarnung)."""
    return _am_tag(global_data, (heute or jetzt().date()) + timedelta(days=tage))


# ---------------------------------------------------------------------------------------
# Glückwunsch-Task (läuft täglich in cogs/geburtstage.py)

async def glueckwunsch_task(client, global_data, add_xp, darf_xp_bekommen, greetings_channel_id: int):
    channel = client.get_channel(greetings_channel_id)
    if not channel:
        print("❌ Glückwunsch-Channel nicht gefunden – prüfe GREETINGS_CHANNEL_ID.")
        return

    # Geburtstage
    kinder = heutige_geburtstagskinder(global_data)
    for uid in kinder:
        member = channel.guild.get_member(int(uid))
        name = member.mention if member else f"<@{uid}>"

        await channel.send(
            f"🎂 **Herzlichen Glückwunsch, {name}!** 🎉\n"
            f"Heute ist dein großer Tag – mögen alle Kreiden halten und alle Prüfungen gnädig sein. "
            f"Auf dich! 🎈"
        )

        if darf_xp_bekommen(uid, "geburtstag"):
            add_xp(uid, 100, "geburtstag")
            await channel.send(f"🎁 {name} bekommt heute **100 Bonus-XP** zum Geburtstag!")

    # Feiertage
    feiertage = heutige_feiertage()
    for feiertag in feiertage:
        await channel.send(
            f"🗓️ **{feiertag['name']}** – {feiertag['nachricht']}"
        )

    # Vorwarnung: wer hat in drei Tagen Geburtstag?
    bald = kommende_geburtstage(global_data, tage=VORWARNUNG_TAGE)
    for uid in bald:
        member = channel.guild.get_member(int(uid))
        name = member.display_name if member else f"<@{uid}>"
        await channel.send(
            f"📆 In **{VORWARNUNG_TAGE} Tagen** hat **{name}** Geburtstag – "
            f"Zeit, sich etwas Nettes zu überlegen. 🎈"
        )


# ---------------------------------------------------------------------------------------
# Commands

async def cmd_geburtstag_eintragen(ctx, datum_str: str, global_data: dict, speichere_daten):
    """
    Erwartet Datum im Format TT.MM – kein Jahrgang wird gespeichert.
    Beispiel: !geburtstag 15.03
    """
    uid = str(ctx.author.id)
    try:
        tag, monat = parse_geburtstag(datum_str)
        datum = f"{monat:02d}-{tag:02d}"
    except ValueError:
        await ctx.send("⚠️ Bitte gib dein Datum im Format `TT.MM` an, z.B. `!geburtstag 15.03`.")
        return

    speichere_geburtstag(uid, datum, global_data, speichere_daten)
    await ctx.send(
        f"✅ Dein Geburtstag ({tag:02d}.{monat:02d}) wurde eingetragen. "
        f"Am großen Tag bekommst du eine Überraschung! 🎂"
    )


async def cmd_geburtstag_loeschen(ctx, global_data: dict, speichere_daten):
    uid = str(ctx.author.id)
    if loesche_geburtstag(uid, global_data, speichere_daten):
        await ctx.send("🗑️ Dein Geburtstag wurde aus der Liste entfernt.")
    else:
        await ctx.send("⚠️ Kein Geburtstag von dir eingetragen.")


async def cmd_geburtstag_admin_eintragen(ctx, member: discord.Member, datum_str: str, global_data: dict, speichere_daten):
    """Admin-Variante: !geburtstag_admin @user TT.MM"""
    try:
        tag, monat = parse_geburtstag(datum_str)
        datum = f"{monat:02d}-{tag:02d}"
    except ValueError:
        await ctx.send("⚠️ Format: `!geburtstag_admin @User TT.MM`")
        return

    speichere_geburtstag(str(member.id), datum, global_data, speichere_daten)
    await ctx.send(
        f"✅ Geburtstag von {member.mention} auf {tag:02d}.{monat:02d} eingetragen."
    )


async def cmd_geburtstag_admin_loeschen(ctx, member: discord.Member, global_data: dict, speichere_daten):
    if loesche_geburtstag(str(member.id), global_data, speichere_daten):
        await ctx.send(f"🗑️ Geburtstag von {member.mention} wurde entfernt.")
    else:
        await ctx.send(f"⚠️ Kein Geburtstag für {member.mention} eingetragen.")


async def cmd_meingeburtstag(ctx, global_data: dict):
    uid = str(ctx.author.id)
    geburtstage = lade_geburtstage(global_data)

    if uid not in geburtstage:
        await ctx.send(
            "📭 Du hast noch keinen Geburtstag eingetragen. "
            "Nutze `!geburtstag TT.MM` um dich anzumelden!"
        )
        return

    datum = geburtstage[uid]
    monat, tag = int(datum.split("-")[0]), int(datum.split("-")[1])

    heute = jetzt()
    tage_bis = (naechster_geburtstag(monat, tag, heute).date() - heute.date()).days

    if tage_bis == 0:
        await ctx.send("🎂 Heute ist dein Geburtstag! Herzlichen Glückwunsch! 🎉")
    elif tage_bis == 1:
        await ctx.send("🎂 Morgen ist dein Geburtstag! Die Torte sollte langsam in den Ofen.")
    else:
        await ctx.send(
            f"🎂 Dein Geburtstag ist am **{tag:02d}.{monat:02d}** – "
            f"noch **{tage_bis} Tage** bis zum großen Fest!"
        )


async def cmd_feiertage_liste(ctx):
    feiertage = lade_feiertage()
    feiertage.sort(key=lambda f: (f["month"], f["day"]))

    lines = [f"**{f['day']:02d}.{f['month']:02d}** – {f['name']}" for f in feiertage]

    embed = discord.Embed(
        title="🗓️ Österreichische Feiertage",
        description="\n".join(lines),
        color=discord.Color.dark_gold()
    )
    embed.set_footer(text="Osterabhängige Feiertage werden jährlich neu berechnet.")
    await ctx.send(embed=embed)


async def cmd_naechste_ereignisse(ctx, global_data: dict, tage: int = 7):
    """Zeigt Geburtstage und Feiertage der nächsten X Tage."""
    heute = jetzt()
    ereignisse = []

    # Geburtstage prüfen
    for uid, datum in global_data.get("geburtstage", {}).items():
        monat, tag = int(datum.split("-")[0]), int(datum.split("-")[1])
        kandidat = naechster_geburtstag(monat, tag, heute)
        delta = (kandidat.date() - heute.date()).days
        if 0 <= delta <= tage:
            member = ctx.guild.get_member(int(uid))
            name = member.display_name if member else f"User {uid}"
            ereignisse.append((delta, kandidat, "🎂", f"Geburtstag: **{name}**"))

    # Feiertage prüfen
    for f in lade_feiertage():
        try:
            kandidat = datetime(heute.year, f["month"], f["day"], tzinfo=TZ)
        except ValueError:
            continue
        if kandidat < heute.replace(hour=0, minute=0, second=0, microsecond=0):
            kandidat = datetime(heute.year + 1, f["month"], f["day"], tzinfo=TZ)
        delta = (kandidat.date() - heute.date()).days
        if 0 <= delta <= tage:
            ereignisse.append((delta, kandidat, "🗓️", f["name"]))

    if not ereignisse:
        await ctx.send(f"📭 Keine Ereignisse in den nächsten {tage} Tagen.")
        return

    ereignisse.sort(key=lambda x: x[0])

    lines = []
    for delta, datum, emoji, text in ereignisse:
        datum_str = datum.strftime("%d.%m.")
        if delta == 0:
            wann = "**heute**"
        elif delta == 1:
            wann = "**morgen**"
        else:
            wann = f"in {delta} Tagen"
        lines.append(f"{emoji} {datum_str} – {text} ({wann})")

    embed = discord.Embed(
        title=f"📅 Ereignisse der nächsten {tage} Tage",
        description="\n".join(lines),
        color=discord.Color.dark_gold()
    )
    await ctx.send(embed=embed)
