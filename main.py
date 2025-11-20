import discord
from discord.ext import commands
import os
import importlib
import pkgutil

# Shop importieren
from shop import list_items, get_item

# MoodleCoins-Logik importieren
from moodlecoins import add_moodlecoins, get_moodlecoins, spend_moodlecoins

# Adventkalender-Cog importieren
import adventkalender

# Bot-Setup
intents = discord.Intents.default()
intents.message_content = True   # wichtig, damit Nachrichten gelesen werden können
intents.members = True           # wichtig für Rollenverwaltung

bot = commands.Bot(command_prefix="!", intents=intents)

# -----------------------------
# Events
# -----------------------------

@bot.event
async def on_ready():
    print(f"✅ Bot ist online als {bot.user}")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Beispiel: Vergibt 1 MoodleCoin pro Nachricht
    neuer_stand = add_moodlecoins(message.author.id, 1, reason="nachricht")
    print(f"{message.author} hat jetzt {neuer_stand} MoodleCoins.")

    # WICHTIG: damit Commands weiterhin funktionieren
    await bot.process_commands(message)

# -----------------------------
# Commands
# -----------------------------

@bot.command(name="coins")
async def coins_command(ctx):
    """Zeigt den aktuellen MoodleCoin-Stand des Users."""
    stand = get_moodlecoins(ctx.author.id)
    await ctx.send(f"💰 Du hast aktuell **{stand} MoodleCoins**.")

@bot.command(name="buyrole")
async def buyrole_command(ctx, role_name: str):
    """Kauft eine Rolle mit MoodleCoins."""
    cost = 50  # Beispielpreis
    if spend_moodlecoins(ctx.author.id, cost, f"rolle:{role_name}"):
        role = discord.utils.get(ctx.guild.roles, name=role_name)
        if role:
            await ctx.author.add_roles(role)
            await ctx.send(f"✅ Du hast die Rolle **{role_name}** für {cost} MoodleCoins gekauft!")
        else:
            await ctx.send("❌ Diese Rolle existiert nicht.")
    else:
        await ctx.send("❌ Du hast nicht genug MoodleCoins.")

@bot.command(name="buymusic")
async def buymusic_command(ctx):
    """Kauft Zugriff auf den Musikbot."""
    cost = 30
    if spend_moodlecoins(ctx.author.id, cost, "musikbot"):
        await ctx.send("🎵 Du hast den Musikbot freigeschaltet!")
        # Hier könnte ein Musikbot-Befehl oder Invite gestartet werden
    else:
        await ctx.send("❌ Nicht genug MoodleCoins.")

@bot.command(name="hilfe")
async def hilfe_command(ctx):
    """Zeigt eine Übersicht aller Befehle."""
    befehle = [
        "!coins – zeigt deinen MoodleCoin-Stand",
        "!buyrole <Rolle> – kauft eine Rolle (50 Coins)",
        "!buymusic – schaltet den Musikbot frei (30 Coins)",
        "!hilfe – zeigt diese Übersicht"
    ]
    await ctx.send("📜 **Verfügbare Befehle:**\n" + "\n".join(befehle))

@bot.command(name="shop")
async def shop_command(ctx):
    """Zeigt alle verfügbaren Shop-Items."""
    items = list_items()
    msg = "🛒 **MoodleCoin-Shop**\n"
    for key, item in items.items():
        msg += f"- `{key}`: {item['name']} ({item['price']} Coins) – {item['description']}\n"
    await ctx.send(msg)

@bot.command(name="buy")
async def buy_command(ctx, item_key: str):
    """Kauft ein Item aus dem Shop."""
    item = get_item(item_key)
    if not item:
        await ctx.send("❌ Dieses Item existiert nicht im Shop.")
        return

    if spend_moodlecoins(ctx.author.id, item["price"], f"kauf:{item_key}"):
        if item["type"] == "role":
            role = discord.utils.get(ctx.guild.roles, name=item["name"])
            if role:
                await ctx.author.add_roles(role)
                await ctx.send(f"✅ Du hast die Rolle **{item['name']}** gekauft!")
            else:
                await ctx.send("⚠️ Rolle existiert nicht auf dem Server.")
        else:
            await ctx.send(f"✅ Du hast **{item['name']}** gekauft!")
    else:
        await ctx.send("❌ Nicht genug MoodleCoins.")

# -----------------------------
# Automatisches Laden aller Cogs
# -----------------------------

def load_all_cogs(bot, package="."):
    """
    Lädt alle Python-Dateien im Projekt als Cogs, wenn sie eine setup(bot)-Funktion enthalten.
    """
    for finder, name, ispkg in pkgutil.iter_modules([package]):
        if name.endswith(".py"):
            continue
        try:
            module = importlib.import_module(name)
            if hasattr(module, "setup"):
                module.setup(bot)
                print(f"📦 Cog {name} geladen.")
        except Exception as e:
            print(f"⚠️ Fehler beim Laden von {name}: {e}")

# -----------------------------
# Start
# -----------------------------
@bot.event
async def setup_hook():
# Load cogs asynchronously
    try:
        await bot.load_extension("tamagotchi")
        print("📦 Cog tamagotchi geladen.")
    except Exception as e:
        print(f"⚠️ Fehler beim Laden von tamagotchi: {e}")

    try:
        await bot.load_extension("adventkalender")
        print("📦 Cog adventkalender geladen.")
    except Exception as e:
        print(f"⚠️ Fehler beim Laden von adventkalender: {e}")

    try:
        await bot.load_extension("shop")
        print("📦 Cog shop geladen.")
    except Exception as e:
        print(f"⚠️ Fehler beim Laden von shop: {e}")

TOKEN = os.getenv("DISCORD_TOKEN")  # Token aus Umgebungsvariable

bot.run(TOKEN)