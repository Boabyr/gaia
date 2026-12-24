import discord
from datetime import date, datetime, timezone, timedelta
import logging
import re

from zeit import TZ, nach_wien

TEXT_MAX = 300  # wie im Lehrerzimmer


# ---------------------------------------------------------------------------------------
# Zeitparser

def parse_zeit(zeitstr: str) -> datetime | None:
    """
    Parst Zeitangaben wie:
    - "17:00" (heute um 17:00 Uhr, Vienna-Zeit)
    - "30m" (in 30 Minuten)
    - "2h" (in 2 Stunden)
    - "1d" (in 1 Tag)
    """
    jetzt = datetime.now(timezone.utc)

    # Format: HH:MM (als Wiener Lokalzeit gemeint)
    uhrzeit = _parse_uhrzeit(zeitstr)
    if uhrzeit:
        stunde, minute = uhrzeit
        ziel_wien = jetzt.astimezone(TZ).replace(
            hour=stunde, minute=minute, second=0, microsecond=0)
        # Falls Uhrzeit heute schon vorbei, auf morgen verschieben
        if ziel_wien <= jetzt.astimezone(TZ):
            ziel_wien += timedelta(days=1)
        return ziel_wien.astimezone(timezone.utc)

    # Format: Xm / Xh / Xd
    match = re.fullmatch(r"(\d{1,4})([mhd])", zeitstr.strip())
    if match:
        wert, einheit = int(match.group(1)), match.group(2)
        if einheit == "m":
            return jetzt + timedelta(minutes=wert)
        elif einheit == "h":
            return jetzt + timedelta(hours=wert)
        elif einheit == "d":
            return jetzt + timedelta(days=wert)

    # Format: TT.MM. / TT.MM.JJJJ (ohne Uhrzeit -> 09:00)
    ziel = _parse_datum(zeitstr, standard_uhrzeit=(9, 0))
    if ziel:
        return ziel

    # Format: heute / morgen / übermorgen (ohne Uhrzeit -> 09:00)
    return _parse_tagwort(zeitstr, standard_uhrzeit=(9, 0))


DATUM_MUSTER = re.compile(r"(\d{1,2})\.(\d{1,2})\.?(\d{4})?")
TAGWOERTER = {"heute": 0, "morgen": 1, "übermorgen": 2, "uebermorgen": 2}


def _mit_uhrzeit(basis_datum, stunde: int, minute: int) -> datetime:
    """Baut aus Datum + Uhrzeit ein UTC-datetime (Eingabe gilt als Wiener Zeit)."""
    ziel = datetime(basis_datum.year, basis_datum.month, basis_datum.day,
                    stunde, minute, tzinfo=TZ)
    return ziel.astimezone(timezone.utc)


def _parse_uhrzeit(zeitstr: str):
    treffer = re.fullmatch(r"(\d{1,2}):(\d{2})", zeitstr.strip())
    if not treffer:
        return None
    stunde, minute = int(treffer.group(1)), int(treffer.group(2))
    if stunde > 23 or minute > 59:
        return None
    return stunde, minute


def _parse_datum(datumstr: str, standard_uhrzeit=(9, 0), uhrzeit=None):
    treffer = DATUM_MUSTER.fullmatch(datumstr.strip())
    if not treffer:
        return None
    tag, monat = int(treffer.group(1)), int(treffer.group(2))
    jetzt_wien = datetime.now(timezone.utc).astimezone(TZ)
    jahr = int(treffer.group(3)) if treffer.group(3) else jetzt_wien.year
    stunde, minute = uhrzeit or standard_uhrzeit
    try:
        ziel = _mit_uhrzeit(date(jahr, monat, tag), stunde, minute)
    except ValueError:
        return None
    # Datum ohne Jahresangabe und schon vorbei -> nächstes Jahr
    if not treffer.group(3) and ziel <= datetime.now(timezone.utc):
        try:
            ziel = _mit_uhrzeit(date(jahr + 1, monat, tag), stunde, minute)
        except ValueError:
            return None
    return ziel


def _parse_tagwort(wort: str, standard_uhrzeit=(9, 0), uhrzeit=None):
    versatz = TAGWOERTER.get(wort.strip().lower())
    if versatz is None:
        return None
    stunde, minute = uhrzeit or standard_uhrzeit
    basis = datetime.now(timezone.utc).astimezone(TZ).date() + timedelta(days=versatz)
    return _mit_uhrzeit(basis, stunde, minute)


def parse_zeit_und_text(eingabe: str):
    """Trennt Zeitangabe und Erinnerungstext.

    Erlaubt u. a.:
        "30m Protokoll abgeben"
        "17:00 Protokoll abgeben"
        "24.12. 18:00 Skript hochladen"
        "24.12.2026 18:00 Skript hochladen"
        "morgen 09:00 Termin"
    Gibt (faellig, text) zurück, (None, "") wenn nichts passt.
    """
    teile = eingabe.strip().split()
    if not teile:
        return None, ""

    # Zwei Tokens: Datum/Tagwort + Uhrzeit
    if len(teile) >= 2:
        uhrzeit = _parse_uhrzeit(teile[1])
        if uhrzeit:
            ziel = _parse_datum(teile[0], uhrzeit=uhrzeit) or _parse_tagwort(teile[0], uhrzeit=uhrzeit)
            if ziel:
                return ziel, " ".join(teile[2:]).strip()

    # Ein Token
    ziel = parse_zeit(teile[0])
    if ziel:
        return ziel, " ".join(teile[1:]).strip()

    return None, ""


# ---------------------------------------------------------------------------------------
# Erinnerung speichern

def erinnerung_hinzufuegen(uid: str, text: str, faellig: datetime, global_data: dict, speichere_daten):
    if "erinnerungen" not in global_data:
        global_data["erinnerungen"] = {}
    if uid not in global_data["erinnerungen"]:
        global_data["erinnerungen"][uid] = []

    global_data["erinnerungen"][uid].append({
        "text": text,
        "faellig": faellig.isoformat()
    })
    speichere_daten()


def offene_erinnerungen(uid: str, global_data: dict) -> list:
    """Noch nicht fällige Erinnerungen, sortiert wie in !meine_erinnerungen."""
    jetzt_utc = datetime.now(timezone.utc)
    liste = global_data.get("erinnerungen", {}).get(uid, [])
    offen = []
    for e in liste:
        try:
            if datetime.fromisoformat(e["faellig"]) > jetzt_utc:
                offen.append(e)
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(offen, key=lambda x: x["faellig"])


def loesche_erinnerung(uid: str, nummer: int, global_data: dict, speichere_daten):
    """Löscht die Erinnerung mit der Nummer aus !meine_erinnerungen (1-basiert)."""
    offen = offene_erinnerungen(uid, global_data)
    if nummer < 1 or nummer > len(offen):
        return None
    ziel = offen[nummer - 1]
    liste = global_data["erinnerungen"][uid]
    for i, eintrag in enumerate(liste):
        if eintrag is ziel:
            del liste[i]
            break
    speichere_daten()
    return ziel


def erinnerungen_loeschen(uid: str, global_data: dict, speichere_daten):
    if uid in global_data.get("erinnerungen", {}):
        global_data["erinnerungen"][uid] = []
        speichere_daten()


# ---------------------------------------------------------------------------------------
# Commands

async def cmd_erinnere(ctx, eingabe: str, global_data: dict, speichere_daten):
    faellig, text = parse_zeit_und_text(eingabe)
    if not faellig or not text:
        await ctx.send(
            "⚠️ Ungültige Angabe. Beispiele:\n"
            "`!erinnerung 17:00 Protokoll abgeben`\n"
            "`!erinnerung 30m Termin anrufen`\n"
            "`!erinnerung 2h Essen bestellen`\n"
            "`!erinnerung morgen 09:00 Referat üben`\n"
            "`!erinnerung 24.12. 18:00 Skript hochladen`\n"
            "`!erinnerung 24.12.2026 18:00 Skript hochladen`"
        )
        return

    if len(text) > TEXT_MAX:
        await ctx.send(f"⚠️ Der Text darf höchstens {TEXT_MAX} Zeichen lang sein.")
        return

    uid = str(ctx.author.id)
    erinnerung_hinzufuegen(uid, text, faellig, global_data, speichere_daten)

    zeitstr_lesbar = nach_wien(faellig).strftime("%d.%m.%Y um %H:%M")
    await ctx.send(
        f"⏰ Alles klar! Ich erinnere dich am **{zeitstr_lesbar}** Uhr an:\n_{text}_"
    )


async def cmd_meine_erinnerungen(ctx, global_data: dict):
    uid = str(ctx.author.id)
    liste = global_data.get("erinnerungen", {}).get(uid, [])

    if not liste:
        await ctx.send("📭 Du hast keine offenen Erinnerungen.")
        return

    jetzt = datetime.now(timezone.utc)
    aktive = [e for e in liste if datetime.fromisoformat(e["faellig"]) > jetzt]

    if not aktive:
        await ctx.send("✅ Keine offenen Erinnerungen mehr.")
        return

    lines = []
    for nummer, e in enumerate(sorted(aktive, key=lambda x: x["faellig"]), start=1):
        faellig = nach_wien(datetime.fromisoformat(e["faellig"])).strftime("%d.%m. %H:%M")
        lines.append(f"**{nummer}.** ⏰ {faellig} – {e['text']}")
    lines.append("\n_Einzeln löschen: `!erinnerung loeschen <Nummer>`_")

    embed = discord.Embed(
        title="📋 Deine Erinnerungen",
        description="\n".join(lines),
        color=discord.Color.blurple()
    )
    try:
        await ctx.author.send(embed=embed)
        await ctx.send("📬 Ich hab dir deine Erinnerungen per DM geschickt!")
    except discord.Forbidden:
        await ctx.send(embed=embed)


# ---------------------------------------------------------------------------------------
# Task: fällige Erinnerungen verschicken (läuft minütlich in cogs/erinnerungen.py)

async def pruefe_erinnerungen(client, global_data, speichere_daten):
    jetzt = datetime.now(timezone.utc)
    erinnerungen = global_data.get("erinnerungen", {})
    geaendert = False

    # Kopie: Während des Sendens kann jemand eine neue Erinnerung anlegen
    for uid, liste in list(erinnerungen.items()):
        faellige = [e for e in liste if datetime.fromisoformat(e["faellig"]) <= jetzt]
        if not faellige:
            continue

        member = None
        for guild in client.guilds:
            member = guild.get_member(int(uid))
            if member:
                break

        for e in faellige:
            if member:
                try:
                    await member.send(
                        f"⏰ **Erinnerung:** {e['text']}\n"
                        f"_(Eingestellt für {nach_wien(datetime.fromisoformat(e['faellig'])).strftime('%d.%m.%Y %H:%M')} Uhr)_"
                    )
                except discord.HTTPException as fehler:
                    # Trotzdem entfernen, sonst hält eine unzustellbare alle anderen auf
                    logging.warning("Erinnerung für %s nicht zugestellt: %s", uid, fehler)

        # Fällige entfernen
        global_data["erinnerungen"][uid] = [
            e for e in liste if datetime.fromisoformat(e["faellig"]) > jetzt
        ]
        geaendert = True

    if geaendert:
        speichere_daten()
