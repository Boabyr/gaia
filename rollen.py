"""Konfiguration der Reaction-Role-Nachricht.

Die ID der Nachricht, auf der Rollen-Reaktionen zählen, kam bisher aus
keiner Quelle (immer None) – dadurch waren Reaction-Roles wirkungslos.
Reihenfolge: in data.json gespeicherter Wert schlägt Umgebungsvariable.
"""
SCHLUESSEL = "rollen_message_id"


def _als_int(wert):
    try:
        return int(str(wert).strip())
    except (TypeError, ValueError):
        return None


def lade_rollen_message_id(global_data: dict, env_wert=None):
    gespeichert = _als_int(global_data.get(SCHLUESSEL))
    if gespeichert is not None:
        return gespeichert
    return _als_int(env_wert)


def setze_rollen_message_id(global_data: dict, message_id, speichere_daten=None):
    wert = _als_int(message_id)
    global_data[SCHLUESSEL] = wert
    if speichere_daten:
        speichere_daten()
    return wert
