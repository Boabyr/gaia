import json
import os

DATA_FILE = "data_moodlecoins.json"

def lade_daten():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def speichere_daten(daten):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(daten, f, indent=4, ensure_ascii=False)

def add_moodlecoins(user_id: int, amount: int = 1, reason: str = "aktivität"):
    """Vergibt MoodleCoins an einen User für eine bestimmte Aktivität."""
    daten = lade_daten()
    if str(user_id) not in daten:
        daten[str(user_id)] = {"coins": 0, "history": []}
    daten[str(user_id)]["coins"] += amount
    daten[str(user_id)]["history"].append({"reason": reason, "amount": amount})
    speichere_daten(daten)
    return daten[str(user_id)]["coins"]

def get_moodlecoins(user_id: int):
    """Gibt den aktuellen Stand der MoodleCoins zurück."""
    daten = lade_daten()
    if str(user_id) not in daten:
        return 0
    return daten[str(user_id)]["coins"]

def spend_moodlecoins(user_id: int, amount: int, purpose: str):
    """Zieht Coins ab, wenn ein User etwas kauft."""
    daten = lade_daten()
    if str(user_id) not in daten or daten[str(user_id)]["coins"] < amount:
        return False  # nicht genug Coins
    daten[str(user_id)]["coins"] -= amount
    daten[str(user_id)]["history"].append({"reason": f"kauf:{purpose}", "amount": -amount})
    speichere_daten