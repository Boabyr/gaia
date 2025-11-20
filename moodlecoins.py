import json
import os

DATA_FILE = "data_moodlecoins.json"

def lade_daten():
    """Load Moodlecoin data from JSON file, return dict."""
    if not os.path.exists(DATA_FILE):
        return {}  # start fresh if file missing

    with open(DATA_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            # file exists but is empty or corrupted
            return {}

def speichere_daten(daten):
    """Save Moodlecoin data back to JSON file."""
    with open(DATA_FILE, "w") as f:
        json.dump(daten, f, indent=2)

def add_moodlecoins(user_id, amount, reason=""):
    """
    Add Moodlecoins to a user.
    user_id: Discord user ID (int or str)
    amount: number of coins to add (int)
    reason: optional string describing why
    """
    daten = lade_daten()
    user_id = str(user_id)  # ensure consistent key type

    # initialize if user not present
    if user_id not in daten:
        daten[user_id] = {"coins": 0, "history": []}

    # update balance
    daten[user_id]["coins"] += amount

    # log reason
    if reason:
        daten[user_id]["history"].append({"amount": amount, "reason": reason})

    speichere_daten(daten)
    return daten[user_id]["coins"]

def get_moodlecoins(user_id):
    """Return current coin balance for a user."""
    daten = lade_daten()
    user_id = str(user_id)
    if user_id in daten:
        return daten[user_id]["coins"]
    return 0

def spend_moodlecoins(user_id, amount, reason=""):
    """
    Spend Moodlecoins from a user.
    user_id: Discord user ID (int or str)
    amount: number of coins to spend (int)
    reason: optional string describing why
    Returns: new balance if successful, or None if insufficient funds
    """
    daten = lade_daten()
    user_id = str(user_id)

    if user_id not in daten:
        return None  # user has no coins yet

    # check balance
    if daten[user_id]["coins"] < amount:
        return None  # not enough coins

    # deduct coins
    daten[user_id]["coins"] -= amount

    # log reason
    if reason:
        daten[user_id]["history"].append({"amount": -amount, "reason": reason})

    speichere_daten(daten)
    return daten[user_id]["coins"]