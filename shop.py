# shop.py
# Zentrales Shop-Modul für MoodleCoins

SHOP_ITEMS = {
    "rolle_vip": {
        "name": "VIP",
        "type": "role",
        "price": 50,
        "description": "Exklusive VIP-Rolle mit besonderen Rechten."
    },
    "rolle_eventmanager": {
        "name": "Event-Manager",
        "type": "role",
        "price": 75,
        "description": "Organisiere Events und erhalte Sonderrechte."
    },
    "musikbot": {
        "name": "Musikbot",
        "type": "feature",
        "price": 30,
        "description": "Schaltet den Musikbot frei."
    },
    "advent_special": {
        "name": "Advent-Special",
        "type": "feature",
        "price": 20,
        "description": "Exklusiver Adventkalender-Inhalt."
    }
}

def list_items():
    """Gibt alle Shop-Items zurück."""
    return SHOP_ITEMS

def get_item(key: str):
    """Gibt ein einzelnes Item zurück, wenn es existiert."""
    return SHOP_ITEMS.get(key)
