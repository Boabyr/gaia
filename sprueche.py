"""Texte für die Spaßbefehle."""
import random

ORAKEL = [
    "Die nächste Prüfung enthält genau das Kapitel, das du überblättert hast.",
    "Jemand wird heute sagen: „Kommt das zur Prüfung?“",
    "Der Kopierer wird funktionieren. Aber erst, wenn du ihn nicht mehr brauchst.",
    "Ein Skript, das du heute teilst, rettet morgen jemandem den Tag.",
    "Deine beste Idee kommt dir unter der Dusche. Leg einen Stift bereit.",
    "Die Antwort steht im Anhang. Sie steht immer im Anhang.",
    "Heute verstehst du etwas, das gestern noch unmöglich war.",
    "Das WLAN hält genau bis zur Videovorführung.",
    "Eine Pause bringt dich heute weiter als das nächste Kapitel.",
    "Frag nach. Drei andere haben es auch nicht verstanden.",
    "Der Versuch gelingt. Allerdings erst nach der Stunde.",
    "Dein Zukunfts-Ich dankt dir für ordentliche Mitschriften.",
]
KOMPLIMENTE = [
    "Du erklärst Dinge so, dass man sie danach wirklich kann.",
    "Deine Mitschriften gehören ins Museum. In die Schatzkammer.",
    "Mit dir wird sogar Gruppenarbeit zur Gruppenarbeit.",
    "Du bist der Katalysator in jeder Lernrunde.",
    "Deine Fragen sind besser als viele Antworten.",
    "Du bist wie ein gut gestimmtes Klavier: Bei dir klingt alles richtig.",
    "Wer dich als Lehrer:in bekommt, hat Glück.",
    "Du hast mehr Energie als eine frische Neun-Volt-Batterie.",
    "Du bist der Beweis, der keine Lücke hat.",
    "Deine Geduld ist messbar größer als null. Viel größer.",
]
KEKSE = [
    "🍪 Hier, ein Keks. Gut fürs Lernen, sagt der Keks.",
    "🍪 Ein Keks für dich. Du hast ihn dir verdient.",
    "🍪 Letzter Keks aus dem Konferenzzimmer. Schnell, bevor es jemand merkt.",
]
FILME = [
    "Der Club der toten Dichter", "Die Kinder des Monsieur Mathieu", "Hidden Figures",
    "A Beautiful Mind", "Die Entdeckung der Unendlichkeit", "School of Rock",
    "Amadeus", "Good Will Hunting", "Die Feuerzangenbowle", "Whiplash",
]


def orakel() -> str:
    return f"🔮 {random.choice(ORAKEL)}"


def kompliment() -> str:
    return f"💐 {random.choice(KOMPLIMENTE)}"


def keks() -> str:
    return random.choice(KEKSE)


def film() -> str:
    return f"🎬 Filmtipp: *{random.choice(FILME)}*"


def wuerfel() -> str:
    return f"🎲 Du hast eine **{random.randint(1, 6)}** gewürfelt!"
