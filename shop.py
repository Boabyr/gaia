"""Angebot im MoodleCoin-Shop. Hier Artikel ergänzen; Rollen müssen am Server so heißen."""

SHOP_ITEMS = {
    "rolle_vip": {
        "name": "VIP",
        "type": "role",
        "price": 50,
        "description": "Die VIP-Rolle.",
    },
    "rolle_eventmanager": {
        "name": "Event-Manager",
        "type": "role",
        "price": 75,
        "description": "Rolle für alle, die Treffen organisieren.",
    },
}


def list_items() -> dict:
    return SHOP_ITEMS


def get_item(key: str) -> dict | None:
    return SHOP_ITEMS.get(key.strip().lower())
