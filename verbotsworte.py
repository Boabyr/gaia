"""Verbotswörter: aktive Liste und Vorschläge. Die Erkennung liegt in utils.finde_verbotswort."""


def finde_eintrag(liste, wort: str) -> str | None:
    """Eintrag ohne Rücksicht auf Groß- und Kleinschreibung, so wie er gespeichert ist."""
    gesucht = wort.strip().casefold()
    return next((w for w in liste if w.casefold() == gesucht), None)


def fuege_hinzu(daten: dict, wort: str) -> bool:
    """Auf die aktive Liste; ein gleicher Vorschlag ist damit erledigt."""
    wort = wort.strip()
    if not wort or finde_eintrag(daten["verbotsworte"], wort):
        return False
    vorschlag = finde_eintrag(daten["vorschlaege"], wort)
    if vorschlag:
        daten["vorschlaege"].remove(vorschlag)
    daten["verbotsworte"].append(wort)
    return True


def schlage_vor(daten: dict, wort: str) -> bool:
    wort = wort.strip()
    if not wort or finde_eintrag(daten["verbotsworte"] + daten["vorschlaege"], wort):
        return False
    daten["vorschlaege"].append(wort)
    return True


def entferne(daten: dict, wort: str) -> bool:
    """Von der aktiven Liste oder aus den Vorschlägen."""
    for liste in (daten["verbotsworte"], daten["vorschlaege"]):
        eintrag = finde_eintrag(liste, wort)
        if eintrag:
            liste.remove(eintrag)
            return True
    return False
