🎓 MoodleCoin Discord Bot
Ein modularer Discord‑Bot für Lehramtsstudierende (Chemie, Physik, Mathematik, Musik), der Gamification mit Interaktivität verbindet. Features: Adventkalender, Shop‑System, Tamagotchi‑Katze, MoodleCoins als Währung.

🚀 Features
💰 MoodleCoins
Coins werden für Nachrichten, Interaktionen und Events vergeben.

Coins können im Shop ausgegeben werden.

Befehle:

!coins → zeigt aktuellen Stand

Coins werden automatisch bei Aktionen verbucht

🛒 Shop
Zentrales Modul shop.py mit Items und Preisen.

Befehle:

!shop → zeigt alle Items

!buy <item_key> → kauft ein Item (z. B. Rolle, Feature)

🎄 Adventkalender
Automatischer Adventkalender vom 1.–24. Dezember.

Inhalte: Fun‑Facts, Quizfragen, Aktionen, Belohnungen.

Befehle:

!tuerchen → öffnet das heutige Türchen

!antwort <Text> → beantwortet Quizfragen

🐱 Tamagotchi (Katze)
Pflegeaktionen mit Coins:

!fuettern → füttert die Katze (max. 3× pro Tag)

!streicheln → kuschelt mit der Katze (Cooldown 2h)

!spielen → spielt mit der Katze (Cooldown 1h)

!arzt → heilt die Katze, wenn sie krank ist (Kosten: 10 Coins)

!status → zeigt Alter, Gesundheit und Eventstatus

Lebenszyklus: Kitten → Jungkatze → Erwachsene → Senior

Zufalls‑Events:

Bonus‑Coins beim Spielen oder Kuscheln

Mürrisch → keine Coins beim Streicheln

Frühschlaf → Nachtruhe ab 20 Uhr

Krankheit (5 % Chance pro Tag) → Arztbesuch nötig

Selbstheilung (selten)

📂 Projektstruktur
Code
main.py              # Bot-Start, automatisches Laden aller Cogs
moodlecoins.py       # Coin-Logik (add, spend, get)
shop.py              # Shop-Modul
adventkalender.py    # Adventkalender-Cog
tamagotchi.py        # Tamagotchi-Cog (Katze)
data_tamagotchi.json # Speichert Zustände der Katze
adventkalender.json  # Inhalte für den Adventkalender
⚙️ Setup
Repository klonen oder Dateien in ein Projekt legen.

Abhängigkeiten installieren:

bash
pip install discord.py
Discord‑Bot‑Token als Umgebungsvariable setzen:

bash
export DISCORD_TOKEN="DEIN_TOKEN"
Bot starten:

bash
python main.py
📜 Befehlsübersicht
!coins → zeigt deinen MoodleCoin‑Stand

!shop → zeigt alle Shop‑Items

!buy <item> → kauft ein Item

!tuerchen → öffnet das heutige Adventkalender‑Türchen

!antwort <Text> → beantwortet Quizfragen

!fuettern → füttert deine Katze

!streicheln → streichelt deine Katze

!spielen → spielt mit deiner Katze

!arzt → bringt deine Katze zum Tierarzt

!status → zeigt den Status deiner Katze

!hilfe → zeigt alle Befehle

🎯 Ziel
Der Bot soll die Studierenden-Community spielerisch motivieren, Wissen zu teilen, aktiv zu sein und Spaß zu haben – mit Coins, Events und einer virtuellen Katze als Begleiter.
