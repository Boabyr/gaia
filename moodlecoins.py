"""MoodleCoins: die Währung für Shop und Tierarzt. XP sind der Rang, Coins kann man ausgeben."""
from zustand import daten, speichern

COINS_NACHRICHT = 1
COINS_TAGESBONUS = 5
COINS_QUIZ = 5


def get_moodlecoins(user_id) -> int:
    return daten["coins"].get(str(user_id), 0)


def add_moodlecoins(user_id, menge: int) -> int:
    """Schreibt Coins gut und gibt den neuen Stand zurück."""
    daten["coins"][str(user_id)] = get_moodlecoins(user_id) + menge
    speichern()
    return get_moodlecoins(user_id)


def spend_moodlecoins(user_id, menge: int) -> bool:
    """Zieht Coins ab. False, wenn es nicht reicht (dann wird nichts abgezogen)."""
    if menge < 0 or get_moodlecoins(user_id) < menge:
        return False
    daten["coins"][str(user_id)] = get_moodlecoins(user_id) - menge
    speichern()
    return True
