import calendar
import re
from datetime import date, datetime, timezone, timedelta

from zeit import heute as heute_wien


# ---------------------------------------------------------------------------------------
# Level & Titel

# 40 Level in 8 Kapiteln. Kurve etwa 12,6 * (Level-1)^2,5, gerundet (wie beim Suffkoppbot).
titles = {
    # Schulanfang
    1: "Erstsemester", 2: "Schultütenträger:in", 3: "Bleistiftspitzer:in", 4: "Mitschreiber:in", 5: "Tafeldienst",
    # Studium
    6: "Skriptsammler:in", 7: "Bibliotheksgeist", 8: "Fragensteller:in", 9: "Referatsheld:in", 10: "Klassensprecher:in",
    # Praktikum
    11: "Hospitant:in", 12: "Kreidekünstler:in", 13: "Kopierer-Flüsterer:in", 14: "Stundenplaner:in",
    15: "Praktikumsprofi",
    # Klassenzimmer
    16: "Pausenaufsicht", 17: "Rotstift-Profi", 18: "Wandertag-Kapitän:in", 19: "Hüter:in des Klassenbuchs",
    20: "Klassenvorstand",
    # Konferenzzimmer
    21: "Kaffeeküchen-Diplomat:in", 22: "Konferenz-Überlebende:r", 23: "Projektwochen-Chef:in",
    24: "Schularbeiten-Stratege:in", 25: "Fachkoordinator:in",
    # Fachbereich
    26: "Laborleiter:in", 27: "Chorleiter:in", 28: "Formel-Virtuos:in", 29: "Didaktik-Ass", 30: "Lehrbuchautor:in",
    # Direktion
    31: "Schulbibliothekar:in", 32: "Schulqualitäts-Guru", 33: "Direktionsstellvertretung",
    34: "Herr:in der Schulglocke", 35: "Direktor:in",
    # Legenden
    36: "Professor:in h. c.", 37: "Nobelpreis-Kandidat:in", 38: "Lebendes Lexikon",
    39: "Schutzgeist der Schule", 40: "Gaia höchstpersönlich",
}


XP_SCHWELLEN = [0, 15, 70, 200, 400, 700, 1100, 1600, 2300, 3100,
                4000, 5100, 6300, 7700, 9300, 11000, 13000, 15000, 17500, 20000,
                22500, 25500, 28500, 32000, 35500, 39500, 43500, 48000, 52500, 57000,
                62500, 67500, 73000, 79000, 85000, 91500, 98000, 105000, 112500, 120000]

# Nach dem letzten Level gibt es alle STERN_XP einen Stern.
STERN_XP = 25000

# Höchstens so viele XP pro Tag und Quelle (Wiener Kalendertag). Quellen ohne Eintrag: ohne Deckel.
TAGESDECKEL = {"chat": 100, "quiz": 25, "lernen": 60}


def get_level(xp):
    level = 1
    for i, xp_req in enumerate(XP_SCHWELLEN, start=1):
        if xp >= xp_req:
            level = i
    return level


def get_title(level):
    return titles.get(level, "Unbekannt")


def sterne(xp: int) -> int:
    """Sterne über dem letzten Level."""
    return max(0, (xp - XP_SCHWELLEN[-1]) // STERN_XP)


def titel_text(xp: int) -> str:
    """Titel zum XP-Stand, ab dem letzten Level mit Sternen."""
    titel = get_title(get_level(xp))
    anzahl = sterne(xp)
    if not anzahl:
        return titel
    return f"{titel} {'★' * anzahl}" if anzahl <= 5 else f"{titel} ★×{anzahl}"


def xp_bis_naechstes_level(xp: int) -> tuple[int, int]:
    """Gibt (xp_für_nächstes_level, verbleibende_xp) zurück."""
    for schwelle in XP_SCHWELLEN:
        if xp < schwelle:
            return schwelle, schwelle - xp
    return XP_SCHWELLEN[-1], 0


def neue_level_belohnungen(alt_xp: int, neu_xp: int, belohnungen: dict) -> list[tuple[int, str]]:
    """Rollen, die durch den XP-Zuwachs neu freigeschaltet wurden.

    Gibt [(level, rollenname), ...] für jedes übersprungene Level zurück.
    """
    alt_level, neu_level = get_level(alt_xp), get_level(neu_xp)
    if neu_level <= alt_level:
        return []
    return [(lvl, belohnungen[lvl])
            for lvl in range(alt_level + 1, neu_level + 1)
            if lvl in belohnungen]


# ---------------------------------------------------------------------------------------
# Streak-System

def aktualisiere_streak(uid: str, global_data: dict, speichere_daten) -> int:
    heute = heute_wien().isoformat()

    if "streaks" not in global_data:
        global_data["streaks"] = {}

    eintrag = global_data["streaks"].get(uid, {
        "aktuell": 0,
        "max": 0,
        "letzter_tag": None
    })

    letzter = eintrag.get("letzter_tag")

    if letzter == heute:
        return eintrag["aktuell"]

    gestern = (heute_wien() - timedelta(days=1)).isoformat()

    if letzter == gestern:
        eintrag["aktuell"] += 1
    else:
        eintrag["aktuell"] = 1

    eintrag["letzter_tag"] = heute
    eintrag["max"] = max(eintrag["aktuell"], eintrag.get("max", 0))

    global_data["streaks"][uid] = eintrag
    speichere_daten()
    return eintrag["aktuell"]


def get_streak(uid: str, global_data: dict) -> dict:
    return global_data.get("streaks", {}).get(uid, {
        "aktuell": 0,
        "max": 0,
        "letzter_tag": None
    })


def streak_zuschlag(streak: int) -> int:
    """Extra-XP auf den Tagesbonus für Tage am Stück (früher ein Faktor auf jede Nachricht)."""
    if streak >= 30:
        return 20
    if streak >= 14:
        return 15
    if streak >= 7:
        return 10
    if streak >= 3:
        return 5
    return 0


# ---------------------------------------------------------------------------------------
# Profil-Statistiken

def get_profil_stats(uid: str, global_data: dict) -> dict:
    xp = global_data["user_xp"].get(uid, 0)
    level = get_level(xp)
    title = titel_text(xp)
    naechstes_level_xp, verbleibend = xp_bis_naechstes_level(xp)

    activity = global_data.get("user_activity", {}).get(uid, {})
    messages = activity.get("messages", 0)
    commands_used = activity.get("commands", 0)

    streak_data = get_streak(uid, global_data)

    last_seen_raw = global_data.get("last_seen", {}).get(uid)
    if isinstance(last_seen_raw, str):
        try:
            last_seen = datetime.fromisoformat(last_seen_raw)
        except ValueError:
            last_seen = None
    else:
        last_seen = last_seen_raw

    return {
        "xp": xp,
        "level": level,
        "title": title,
        "naechstes_level_xp": naechstes_level_xp,
        "verbleibend": verbleibend,
        "messages": messages,
        "commands": commands_used,
        "streak_aktuell": streak_data["aktuell"],
        "streak_max": streak_data["max"],
        "last_seen": last_seen
    }


# ---------------------------------------------------------------------------------------
# Verbotsworte

def finde_verbotswort(text: str, worte) -> str | None:
    """Erstes Verbotswort, das als ganzes Wort vorkommt – sonst None.

    Ohne Wortgrenzen würde "test" auch in "Protest" anschlagen.
    """
    for wort in worte:
        if not wort:
            continue
        if re.search(rf"(?<!\w){re.escape(wort)}(?!\w)", text, re.IGNORECASE):
            return wort
    return None


# ---------------------------------------------------------------------------------------
# XP-Cooldown (übersteht Neustarts, weil er als ISO-String in der DB landet)

BASIS_XP_SPERRE_SEKUNDEN = 60


def darf_basis_xp(cooldowns: dict, uid: str, jetzt_utc: datetime,
                  sekunden: int = BASIS_XP_SPERRE_SEKUNDEN) -> bool:
    letzter = cooldowns.get(uid)
    if not letzter:
        return True
    try:
        zeitpunkt = datetime.fromisoformat(letzter) if isinstance(letzter, str) else letzter
    except (TypeError, ValueError):
        return True
    if zeitpunkt.tzinfo is None:
        zeitpunkt = zeitpunkt.replace(tzinfo=timezone.utc)
    return (jetzt_utc - zeitpunkt) > timedelta(seconds=sekunden)


def setze_cooldown(cooldowns: dict, uid: str, jetzt_utc: datetime) -> None:
    cooldowns[uid] = jetzt_utc.isoformat()


# ---------------------------------------------------------------------------------------
# XP-Verlauf pro Tag – Basis für Wochen- und Monatswertung

VERLAUF_AUFBEWAHRUNG_TAGE = 62


def buche_xp(verlauf: dict, uid: str, tag_iso: str, menge: int) -> None:
    if menge <= 0:
        return
    tage = verlauf.setdefault(uid, {})
    tage[tag_iso] = tage.get(tag_iso, 0) + menge


def xp_summe(verlauf: dict, von_iso: str | None, bis_iso: str | None) -> dict:
    """XP je User im Zeitraum (beide Grenzen inklusive). None = unbegrenzt."""
    ergebnis = {}
    for uid, tage in verlauf.items():
        summe = sum(menge for tag, menge in tage.items()
                    if (von_iso is None or tag >= von_iso) and (bis_iso is None or tag <= bis_iso))
        if summe:
            ergebnis[uid] = summe
    return ergebnis


def verlauf_aufraeumen(verlauf: dict, aelter_als_iso: str) -> int:
    """Löscht Tage vor aelter_als_iso. Gibt die Anzahl entfernter Einträge zurück."""
    entfernt = 0
    for uid in list(verlauf):
        tage = verlauf[uid]
        for tag in list(tage):
            if tag < aelter_als_iso:
                del tage[tag]
                entfernt += 1
        if not tage:
            del verlauf[uid]
    return entfernt


def zeitraum_grenzen(zeitraum: str, bezug: datetime):
    """(von_iso, bis_iso) für 'woche' (Mo-So), 'monat' oder 'alltime'."""
    tag = bezug.date() if isinstance(bezug, datetime) else bezug
    if zeitraum == "woche":
        montag = tag - timedelta(days=tag.weekday())
        return montag.isoformat(), (montag + timedelta(days=6)).isoformat()
    if zeitraum == "monat":
        letzter = calendar.monthrange(tag.year, tag.month)[1]
        return date(tag.year, tag.month, 1).isoformat(), date(tag.year, tag.month, letzter).isoformat()
    return None, None


# ---------------------------------------------------------------------------------------
# Quiz-Statistik

def buche_quiz(stats: dict, uid: str, richtig: bool) -> None:
    eintrag = stats.setdefault(uid, {"richtig": 0, "versuche": 0})
    eintrag["versuche"] += 1
    if richtig:
        eintrag["richtig"] += 1


def quiz_rangliste(stats: dict, grenze: int = 10) -> list:
    """[(uid, richtig, versuche, quote_prozent)] – beste zuerst."""
    zeilen = []
    for uid, eintrag in stats.items():
        richtig = eintrag.get("richtig", 0)
        versuche = eintrag.get("versuche", 0)
        quote = (richtig / versuche * 100) if versuche else 0.0
        zeilen.append((uid, richtig, versuche, quote))
    zeilen.sort(key=lambda z: (z[1], z[3]), reverse=True)
    return zeilen[:grenze]


def deckel_anwenden(tage: dict, uid: str, quelle: str, menge: int, heute_iso: str) -> int:
    """Kürzt menge auf den Rest des Tagesdeckels dieser Quelle und bucht ihn. Ohne Deckel: unverändert."""
    deckel = TAGESDECKEL.get(quelle)
    if deckel is None or menge <= 0:
        return menge
    tag = tage.get(uid)
    if not tag or tag.get("tag") != heute_iso:
        tag = tage[uid] = {"tag": heute_iso}
    menge = max(0, min(menge, deckel - tag.get(quelle, 0)))
    if menge:
        tag[quelle] = tag.get(quelle, 0) + menge
    return menge
