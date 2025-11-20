import discord
from discord.ext import commands
from datetime import datetime, timedelta
import json
import os
import random

from moodlecoins import add_moodlecoins, spend_moodlecoins

DATA_FILE = "data_tamagotchi.json"

def lade_daten():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def speichere_daten(daten):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(daten, f, indent=4, ensure_ascii=False)

def berechne_alter(start_date: str):
    start = datetime.fromisoformat(start_date)
    diff = datetime.now() - start
    monate = diff.days // 30
    if monate < 2:
        return "Kitten"
    elif monate < 6:
        return "Jungkatze"
    elif monate < 12:
        return "Erwachsene Katze"
    else:
        return "Senior"

class Tamagotchi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def ist_nacht(self, daten, user_id):
        """Katze schläft zwischen 22:00 und 06:00 Uhr, oder bei Event 'schlaeft_frueh'."""
        now = datetime.now().hour
        if daten[user_id].get("event") == "schlaeft_frueh":
            return now >= 20 or now < 6
        return now >= 22 or now < 6

    def zufalls_event(self, daten, user_id):
        """Prüft einmal pro Tag auf Zufallsereignisse."""
        heute = datetime.now().date().isoformat()
        if "last_event_check" not in daten[user_id] or daten[user_id]["last_event_check"] != heute:
            daten[user_id]["last_event_check"] = heute
            events = [
                ("bonus_spielen", 0.1),
                ("kuscheltag", 0.07),
                ("mürrisch", 0.05),
                ("schlaeft_frueh", 0.05),
                ("krank", 0.05),
                ("selbstheilung", 0.02)
            ]
            for name, chance in events:
                if random.random() < chance:
                    if name == "selbstheilung" and not daten[user_id]["gesund"]:
                        daten[user_id]["gesund"] = True
                        daten[user_id]["event"] = None
                        speichere_daten(daten)
                        return "selbstheilung"
                    else:
                        daten[user_id]["event"] = name
                        if name == "krank":
                            daten[user_id]["gesund"] = False
                        speichere_daten(daten)
                        return name
        return daten[user_id].get("event")

    @commands.command(name="fuettern")
    async def fuettern(self, ctx):
        daten = lade_daten()
        user_id = str(ctx.author.id)
        heute = datetime.now().date().isoformat()

        # initialize user only once
        if user_id not in daten:
            daten[user_id] = {
                "start": datetime.now().isoformat(),
                "fuettern": {},
                "kuscheln": None,
                "spielen": None,
                "gesund": True,
                "event": None
            }

        event = self.zufalls_event(daten, user_id)

        if self.ist_nacht(daten, user_id):
            await ctx.send("😴 Deine Katze schläft gerade. Bitte warte bis zum Morgen.")
            return
        if not daten[user_id]["gesund"]:
            await ctx.send("🤒 Deine Katze ist krank und will nicht fressen. Geh mit !arzt zum Tierarzt.")
            return

        fuettern_count = daten[user_id]["fuettern"].get(heute, 0)
        if fuettern_count >= 3:
            await ctx.send("🐱 Deine Katze ist satt und will heute nichts mehr essen.")
            return

        # increment and persist
        daten[user_id]["fuettern"][heute] = fuettern_count + 1
        speichere_daten(daten)

        coins = add_moodlecoins(ctx.author.id, 5, reason="tamagotchi_fuettern")
        await ctx.send(f"🐾 Deine Katze hat gefressen und schnurrt zufrieden. (+5 MoodleCoins, Stand: {coins})")


    @commands.command(name="streicheln")
    async def streicheln(self, ctx):
        daten = lade_daten()
        user_id = str(ctx.author.id)
        now = datetime.now()

        if user_id not in daten:
            daten[user_id] = {"start": datetime.now().isoformat(), "fuettern": {}, "kuscheln": None, "spielen": None, "gesund": True, "event": None}

        event = self.zufalls_event(daten, user_id)

        if self.ist_nacht(daten, user_id):
            await ctx.send("😴 Deine Katze schläft gerade. Kuscheln geht erst morgen wieder.")
            return
        if not daten[user_id]["gesund"]:
            await ctx.send("🤒 Deine Katze ist krank und will nicht kuscheln. Geh mit !arzt zum Tierarzt.")
            return
        if event == "mürrisch":
            await ctx.send("🐱 Deine Katze ist heute mürrisch und will nicht kuscheln.")
            return

        last_kuscheln = daten[user_id]["kuscheln"]
        if last_kuscheln and now - datetime.fromisoformat(last_kuscheln) < timedelta(hours=2):
            await ctx.send("🐱 Deine Katze möchte gerade ihre Ruhe haben. Versuch es später nochmal.")
            return

        daten[user_id]["kuscheln"] = now.isoformat()
        speichere_daten(daten)

        reward = 3
        if event == "kuscheltag":
            reward = 6
        coins = add_moodlecoins(ctx.author.id, reward, reason="tamagotchi_kuscheln")
        await ctx.send(f"🐾 Deine Katze schnurrt glücklich. (+{reward} MoodleCoins, Stand: {coins})")

    @commands.command(name="spielen")
    async def spielen(self, ctx):
        daten = lade_daten()
        user_id = str(ctx.author.id)
        now = datetime.now()

        if user_id not in daten:
            daten[user_id] = {"start": datetime.now().isoformat(), "fuettern": {}, "kuscheln": None, "spielen": None, "gesund": True, "event": None}

        event = self.zufalls_event(daten, user_id)

        if self.ist_nacht(daten, user_id):
            await ctx.send("😴 Deine Katze schläft gerade. Spielen geht erst morgen wieder.")
            return
        if not daten[user_id]["gesund"]:
            await ctx.send("🤒 Deine Katze ist krank und will nicht spielen. Geh mit !arzt zum Tierarzt.")
            return

        last_spielen = daten[user_id]["spielen"]
        if last_spielen and now - datetime.fromisoformat(last_spielen) < timedelta(hours=1):
            await ctx.send("🐱 Deine Katze ist müde vom Spielen. Versuch es später nochmal.")
            return

        daten[user_id]["spielen"] = now.isoformat()
        speichere_daten(daten)

        reward = 4
        if event == "bonus_spielen":
            reward = 8
        coins = add_moodlecoins(ctx.author.id, reward, reason="tamagotchi_spielen")
        await ctx.send(f"🐾 Deine Katze spielt fröhlich mit dir. (+{reward} MoodleCoins, Stand: {coins})")

    @commands.command(name="arzt")
    async def arzt(self, ctx):
        daten = lade_daten()
        user_id = str(ctx.author.id)

        if user_id not in daten:
            daten[user_id] = {"start": datetime.now().isoformat(), "fuettern": {}, "kuscheln": None, "spielen": None, "gesund": True, "event": None}

        if daten[user_id]["gesund"]:
            await ctx.send("🐱 Deine Katze ist gesund und braucht keinen Arzt.")
            return

        if spend_moodlecoins(ctx.author.id, 10, "tamagotchi_arzt"):
            daten[user_id]["gesund"] = True
            daten[user_id]["event"] = None
            speichere_daten(daten)
            await ctx.send("🩺 Deine Katze wurde behandelt und ist wieder gesund! (Kosten: 10 MoodleCoins)")

# Setup-Funktion für den Bot
async def setup(bot):
    await bot.add_cog(Tamagotchi(bot))   # oder AdventKalender(bot), Shop(bot) etc.