"""Was Mitglieder tun können, einmal für Befehle und Lehrerzimmer.

Jede Funktion bucht alles Nötige und gibt den Antworttext zurück. Geht etwas
nicht, wirft sie GehtNicht mit einem Text, den man anzeigen kann.
"""
import adventkalender
import katze
import lernzeit
import pinnwand
import quiz
import statistik
import treffen
import wochenziel
from fehler import GehtNicht
from moodlecoins import (COINS_QUIZ, COINS_TAGESBONUS, add_moodlecoins, get_moodlecoins,
                         spend_moodlecoins)
from spiele.tische import menschen
from utils import buche_quiz, finde_verbotswort
from zeit import heute, jetzt
from zustand import TAGESBONUS_XP, add_xp, darf_xp_bekommen, daten, speichern, tagesbonus

QUIZ_XP = 25
COINS_FOKUS = 3          # für jede volle Fokuszeit ab 25 Minuten
FOKUS_BONUS_AB = 25
FOKUS_BONUS_MAX = 4      # so oft am Tag
SPIEL_XP = 10            # für den ersten Sieg je Spiel und Tag
COINS_SPIEL = 3

KATZE_TEXT = {
    "fuettern": "hat gefressen und schnurrt zufrieden.",
    "kuscheln": "schnurrt glücklich.",
    "spielen": "spielt fröhlich mit dir.",
}


def pruefe_text(*texte) -> None:
    """Verbotswörter gelten auch für alles, was im Lehrerzimmer geschrieben wird."""
    for text in texte:
        if finde_verbotswort(str(text or ""), daten["verbotsworte"]):
            raise GehtNicht("🚫 Da ist ein Wort drin, das wir hier nicht verwenden.")


# ---- Katze -----------------------------------------------------------------------------

def meine_katze(uid: str) -> dict:
    k = katze.hole(daten["katzen"], uid)
    speichern()
    return k


def katze_pflegen(uid: str, aktion: str) -> str:
    k = meine_katze(uid)
    coins = katze.pflege(k, aktion)
    statistik.erfasse(uid, "pflege")
    stand = add_moodlecoins(uid, coins)
    return f"🐾 {k.get('name') or 'Deine Katze'} {KATZE_TEXT[aktion]} (+{coins} MoodleCoins, Stand: {stand})"


def katze_zum_arzt(uid: str) -> str:
    k = meine_katze(uid)
    if k["gesund"]:
        raise GehtNicht("🐱 Deine Katze ist gesund und braucht keinen Arzt.")
    if not spend_moodlecoins(uid, katze.ARZT_KOSTEN):
        raise GehtNicht(f"❌ Der Tierarzt kostet {katze.ARZT_KOSTEN} MoodleCoins, du hast {get_moodlecoins(uid)}.")
    katze.heile(k)
    speichern()
    return f"🩺 Deine Katze ist wieder gesund! (−{katze.ARZT_KOSTEN} MoodleCoins)"


def katze_anpassen(uid: str, name: str, fell: str) -> str:
    pruefe_text(name)
    katze.anpassen(meine_katze(uid), name, fell)
    speichern()
    return "🐱 Gespeichert."


# ---- Täglich ---------------------------------------------------------------------------

def tagesbonus_holen(uid: str) -> str:
    menge = tagesbonus(uid)
    if not menge:
        raise GehtNicht("⏳ Deinen Tagesbonus hast du heute schon. Morgen gibt es den nächsten.")
    add_moodlecoins(uid, COINS_TAGESBONUS)
    extra = f" ({menge - TAGESBONUS_XP} davon für deine Serie)" if menge > TAGESBONUS_XP else ""
    return f"🎁 **+{menge} XP**{extra} und **+{COINS_TAGESBONUS} MoodleCoins**!"


def tuerchen_oeffnen(uid: str) -> str:
    inhalt = adventkalender.tuerchen(heute())
    if inhalt is None:
        raise GehtNicht("🎄 Der Adventkalender ist vom 1. bis 24. Dezember offen.")
    text = f"🎁 **Türchen {heute().day}**\n{inhalt['text']}"
    coins = adventkalender.oeffne(daten, uid, heute())
    if coins:
        text += f"\n💰 **+{coins} MoodleCoins** (Stand: {add_moodlecoins(uid, coins)})"
    speichern()
    return text


def advent_antworten(uid: str, antwort: str) -> str:
    ergebnis, coins = adventkalender.beantworte(daten, uid, heute(), antwort)
    if ergebnis == "kein_quiz":
        raise GehtNicht("⚠️ Hier ist gerade keine passende Frage offen. `!quiz` stellt eine neue.")
    if ergebnis == "falsch":
        raise GehtNicht("❌ Leider falsch. Versuch es noch einmal!")
    if ergebnis == "schon":
        raise GehtNicht("✅ Stimmt, aber dieses Türchen hast du heute schon gelöst.")
    return f"✅ Richtig! **+{coins} MoodleCoins** (Stand: {add_moodlecoins(uid, coins)})"


# ---- Quiz ------------------------------------------------------------------------------

def quiz_antworten(uid: str, kanal, nummer: int) -> tuple[bool, str]:
    """(richtig, Text) für die offene Frage in diesem Kanal."""
    ergebnis = quiz.antworte(kanal, uid, nummer)
    if ergebnis == "schon":
        raise GehtNicht("⏳ Du hattest bei dieser Frage schon einen Versuch.")
    richtig = ergebnis == "richtig"
    buche_quiz(daten["quiz_stats"], uid, richtig)
    if richtig:
        statistik.erfasse(uid, "quiz")
    speichern()
    if not richtig:
        return False, "❌ Leider falsch."
    if not darf_xp_bekommen(uid, "quiz"):
        return True, "✅ Richtig!"
    add_moodlecoins(uid, COINS_QUIZ)
    add_xp(uid, QUIZ_XP, "quiz")
    return True, (f"✅ Richtig! **+{QUIZ_XP} XP** und **+{COINS_QUIZ} MoodleCoins** "
                  "für die erste richtige Antwort heute.")


# ---- Lernzeit --------------------------------------------------------------------------

def buche_lernzeit(uid: str, minuten: int) -> int:
    """Lernminuten samt XP; gibt die XP zurück."""
    if minuten <= 0:
        return 0
    lernzeit.buche(daten["lernzeit"], uid, minuten, heute())
    statistik.erfasse(uid, "lernminuten", minuten)
    xp = add_xp(uid, lernzeit.xp_fuer(minuten), "lernen")
    speichern()
    return xp


def fokus_starten(uid: str, minuten: int, fach: str = "") -> str:
    lernzeit.starte(daten["fokus"], uid, minuten, fach, jetzt())
    speichern()
    zu = f" für {daten['fokus'][uid]['fach']}" if daten["fokus"][uid]["fach"] else ""
    return f"📖 Fokuszeit läuft: **{minuten} Minuten**{zu}. Viel Erfolg!"


def fokus_beenden(uid: str) -> str:
    """Vorzeitig oder nach Ablauf. Angefangene Minuten zählen nicht."""
    minuten, voll = lernzeit.beende(daten["fokus"], uid, jetzt())
    xp = buche_lernzeit(uid, minuten)
    text = f"📖 **{minuten} Minuten** gelernt" + (f", **+{xp} XP**" if xp else "")
    if voll and minuten >= FOKUS_BONUS_AB:
        heute_schon = daten["fokus_bonus"].get(uid, {})
        anzahl = heute_schon.get("anzahl", 0) if heute_schon.get("tag") == heute().isoformat() else 0
        if anzahl < FOKUS_BONUS_MAX:
            daten["fokus_bonus"][uid] = {"tag": heute().isoformat(), "anzahl": anzahl + 1}
            add_moodlecoins(uid, COINS_FOKUS)
            text += f", **+{COINS_FOKUS} MoodleCoins**"
    speichern()
    return text + "."


# ---- Lerntreffen -----------------------------------------------------------------------

def treffen_ansetzen(uid: str, titel: str, wann, ort: str) -> dict:
    pruefe_text(titel, ort)
    t = treffen.setze_an(daten["treffen"], uid, titel, wann, ort, jetzt())
    statistik.erfasse(uid, "treffen")
    speichern()
    return t


def treffen_zusagen(uid: str, nr: int, antwort: str) -> str:
    treffen.antworte(daten["treffen"], nr, uid, antwort, jetzt())
    gezaehlt = treffen.finde(daten["treffen"], nr)["gezaehlt"]
    if antwort == "ja" and uid not in gezaehlt:
        gezaehlt.append(uid)
        statistik.erfasse(uid, "treffen")
    speichern()
    return {"ja": "✅ Du bist dabei.", "vielleicht": "🤔 Notiert: vielleicht.",
            "nein": "👋 Schade, beim nächsten Mal."}[antwort]


# ---- Pinnwand und Wochenziel -----------------------------------------------------------

def spruch_neu(von: str, wer: str, text: str) -> str:
    pruefe_text(text)
    nr = pinnwand.spruch_neu(daten["sprueche"], wer, text, von, f"{heute():%d.%m.%Y}")
    statistik.erfasse(von, "sprueche")
    speichern()
    return f"📌 Spruch Nr. {nr} hängt an der Pinnwand."


def wochenziel_belohnen() -> tuple[str, list[str]]:
    """Zahlt die Belohnung aus: (geschafftes Ziel, wer sie bekommen hat)."""
    text, leute = wochenziel.zu_belohnen(daten)
    for uid in leute:
        add_xp(uid, wochenziel.XP, "wochenziel")
        add_moodlecoins(uid, wochenziel.COINS)
    if leute:
        speichern()
    return text, leute


# ---- Spiele ----------------------------------------------------------------------------

def spiel_zu_ende(tisch) -> None:
    """Runde mitzählen; der erste Sieg je Spiel und Tag bringt XP und Coins."""
    spiel = tisch.spiel
    for uid in menschen(spiel.leute):
        statistik.erfasse(uid, "spiele")
    if tisch.art == "kopfrechnen":
        rekorde = daten["bestwerte"].setdefault("kopfrechnen", {})
        for uid in menschen(spiel.leute):
            rekorde[uid] = max(rekorde.get(uid, 0), spiel.punkte[uid])
    for uid in menschen(spiel.sieger):
        if darf_xp_bekommen(uid, f"spiel:{tisch.art}"):
            add_xp(uid, SPIEL_XP, "spiel")
            add_moodlecoins(uid, COINS_SPIEL)
    speichern()
