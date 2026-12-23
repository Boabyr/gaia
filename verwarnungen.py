import discord
from datetime import datetime, timezone, timedelta


# ---------------------------------------------------------------------------------------
# Konstanten

MAX_VERWARNUNGEN = 3
MUTE_DAUER_MINUTEN = 60  # nach 3 Verwarnungen: 60 Minuten Timeout
VERFALL_TAGE = 30  # ältere Verwarnungen zählen nicht mehr mit


# ---------------------------------------------------------------------------------------
# Hilfsfunktionen

def aktive_verwarnungen(liste: list, jetzt: datetime | None = None,
                        tage: int = VERFALL_TAGE) -> list:
    """Verwarnungen der letzten `tage` Tage. Einträge ohne/mit kaputtem
    Zeitstempel bleiben drin, damit nichts stillschweigend verschwindet."""
    jetzt = jetzt or datetime.now(timezone.utc)
    grenze = jetzt - timedelta(days=tage)
    aktiv = []
    for eintrag in liste:
        roh = eintrag.get("zeitpunkt")
        if not roh:
            aktiv.append(eintrag)
            continue
        try:
            zeitpunkt = datetime.fromisoformat(roh)
        except (TypeError, ValueError):
            aktiv.append(eintrag)
            continue
        if zeitpunkt.tzinfo is None:
            zeitpunkt = zeitpunkt.replace(tzinfo=timezone.utc)
        if zeitpunkt >= grenze:
            aktiv.append(eintrag)
    return aktiv


def get_verwarnungen(uid: str, global_data: dict) -> list:
    """Nur die noch gültigen Verwarnungen (siehe VERFALL_TAGE)."""
    return aktive_verwarnungen(global_data.get("verwarnungen", {}).get(uid, []))


def verwarnung_hinzufuegen(uid: str, grund: str, moderator_id: str, global_data: dict, speichere_daten) -> int:
    if "verwarnungen" not in global_data:
        global_data["verwarnungen"] = {}
    if uid not in global_data["verwarnungen"]:
        global_data["verwarnungen"][uid] = []

    global_data["verwarnungen"][uid].append({
        "grund": grund,
        "von": moderator_id,
        "zeitpunkt": datetime.now(timezone.utc).isoformat()
    })
    speichere_daten()
    # zählt nur, was noch nicht verfallen ist
    return len(aktive_verwarnungen(global_data["verwarnungen"][uid]))


def verwarnungen_loeschen(uid: str, global_data: dict, speichere_daten):
    if uid in global_data.get("verwarnungen", {}):
        global_data["verwarnungen"][uid] = []
        speichere_daten()


async def verwarne(member: discord.Member, grund: str, moderator_id: str,
                   global_data: dict, speichere_daten) -> dict:
    """Verwarnt, schreibt eine DM und schaltet bei zu vielen stumm.

    Ergebnis: {"anzahl": n, "mute": None | "stumm" | "fehler"}.
    """
    uid = str(member.id)
    anzahl = verwarnung_hinzufuegen(uid, grund, moderator_id, global_data, speichere_daten)
    try:
        await member.send(
            f"⚠️ Du hast auf **{member.guild.name}** eine Verwarnung erhalten.\n"
            f"**Grund:** {grund}\n"
            f"**Verwarnungen:** {anzahl}/{MAX_VERWARNUNGEN}\n"
            f"Bei {MAX_VERWARNUNGEN} Verwarnungen binnen {VERFALL_TAGE} Tagen folgt ein temporärer Mute."
        )
    except discord.HTTPException:
        pass  # DMs zu

    if anzahl < MAX_VERWARNUNGEN:
        return {"anzahl": anzahl, "mute": None}
    try:
        await member.timeout(timedelta(minutes=MUTE_DAUER_MINUTEN),
                             reason=f"Automatisch: {MAX_VERWARNUNGEN} Verwarnungen erreicht")
    except discord.HTTPException:
        return {"anzahl": anzahl, "mute": "fehler"}
    verwarnungen_loeschen(uid, global_data, speichere_daten)  # nach dem Mute von vorn
    return {"anzahl": anzahl, "mute": "stumm"}


# ---------------------------------------------------------------------------------------
# Commands

async def cmd_warn(ctx, member: discord.Member, grund: str, global_data: dict, speichere_daten):
    if not ctx.author.guild_permissions.kick_members:
        await ctx.send("🚫 Du hast keine Berechtigung, Verwarnungen auszusprechen.")
        return

    if member.bot:
        await ctx.send("🤖 Bots können nicht verwarnt werden.")
        return

    ergebnis = await verwarne(member, grund, str(ctx.author.id), global_data, speichere_daten)

    embed = discord.Embed(
        title="⚠️ Verwarnung ausgesprochen",
        color=discord.Color.orange()
    )
    embed.add_field(name="User", value=member.mention, inline=True)
    embed.add_field(name="Verwarnungen", value=f"{ergebnis['anzahl']}/{MAX_VERWARNUNGEN}", inline=True)
    embed.add_field(name="Grund", value=grund, inline=False)
    embed.add_field(name="Moderator", value=ctx.author.mention, inline=False)
    await ctx.send(embed=embed)

    if ergebnis["mute"] == "stumm":
        await ctx.send(embed=discord.Embed(
            title="🔇 Automatischer Mute",
            description=(
                f"{member.mention} hat {MAX_VERWARNUNGEN} Verwarnungen erreicht und wurde für "
                f"**{MUTE_DAUER_MINUTEN} Minuten** gemutet."
            ),
            color=discord.Color.red()
        ))
    elif ergebnis["mute"] == "fehler":
        await ctx.send("⚠️ Der automatische Mute hat nicht geklappt.")


async def cmd_verwarnungen(ctx, member: discord.Member, global_data: dict):
    uid = str(member.id)
    liste = get_verwarnungen(uid, global_data)

    if not liste:
        await ctx.send(f"✅ {member.display_name} hat keine aktiven Verwarnungen.")
        return

    lines = []
    for i, v in enumerate(liste, start=1):
        zeitpunkt = datetime.fromisoformat(v["zeitpunkt"]).strftime("%d.%m.%Y %H:%M")
        mod = ctx.guild.get_member(int(v["von"]))
        mod_name = mod.display_name if mod else f"User {v['von']}"
        lines.append(f"**{i}.** {zeitpunkt} | _{v['grund']}_ | von {mod_name}")

    embed = discord.Embed(
        title=f"⚠️ Verwarnungen: {member.display_name}",
        description="\n".join(lines),
        color=discord.Color.orange()
    )
    embed.set_footer(text=f"{len(liste)}/{MAX_VERWARNUNGEN} Verwarnungen")
    await ctx.send(embed=embed)


async def cmd_verwarnungen_loeschen(ctx, member: discord.Member, global_data: dict, speichere_daten):
    if not ctx.author.guild_permissions.kick_members:
        await ctx.send("🚫 Keine Berechtigung.")
        return

    verwarnungen_loeschen(str(member.id), global_data, speichere_daten)
    await ctx.send(f"🗑️ Alle Verwarnungen von {member.mention} wurden entfernt.")
