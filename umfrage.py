import discord
from datetime import datetime, timezone


ABSTIMMUNGS_EMOJIS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]


# ---------------------------------------------------------------------------------------
# Umfrage erstellen

async def cmd_umfrage(ctx, frage: str, optionen: list[str]):
    if len(optionen) < 2:
        await ctx.send("⚠️ Du brauchst mindestens 2 Optionen. Beispiel: `!umfrage \"Frage?\" Option1 Option2`")
        return
    if len(optionen) > 10:
        await ctx.send("⚠️ Maximal 10 Optionen pro Umfrage.")
        return

    msg = await ctx.send(embed=umfrage_embed(frage, optionen, ctx.author.display_name))
    await setze_reaktionen(msg, len(optionen))


async def setze_reaktionen(msg, anzahl: int):
    for emoji in ABSTIMMUNGS_EMOJIS[:anzahl]:
        await msg.add_reaction(emoji)


def umfrage_embed(frage: str, optionen: list[str], von: str) -> discord.Embed:
    beschreibung = "\n".join(
        f"{ABSTIMMUNGS_EMOJIS[i]} {opt}" for i, opt in enumerate(optionen)
    )

    embed = discord.Embed(
        title=f"📊 {frage}"[:256],
        description=beschreibung,
        color=discord.Color.dark_gold(),
        timestamp=datetime.now(timezone.utc)
    )
    embed.set_footer(text=f"Umfrage von {von}")
    return embed


# ---------------------------------------------------------------------------------------
# Ja/Nein-Umfrage

async def cmd_jaein(ctx, frage: str):
    embed = discord.Embed(
        title=f"❓ {frage}",
        description="👍 Ja  |  👎 Nein",
        color=discord.Color.dark_gold(),
        timestamp=datetime.now(timezone.utc)
    )
    embed.set_footer(text=f"Umfrage von {ctx.author.display_name}")

    msg = await ctx.send(embed=embed)
    await msg.add_reaction("👍")
    await msg.add_reaction("👎")
