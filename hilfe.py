"""Hilfemenü. BEREICHE ist die einzige Liste der Befehle; ein Test gleicht sie mit dem Bot ab."""
import discord

BEREICHE = {
    "🏫 Lehrerzimmer": [
        "`!lehrerzimmer`: fast alles von hier mit Oberfläche, dazu Spiele. Am besten mit `/` aufrufen.",
        "Spiele: Letzte Stunde, Galgenmännchen, Stadt Land Fluss, Käsekästchen, Kopfrechnen",
    ],
    "⭐ XP und Profil": [
        "`!xp`: deine XP und dein Level",
        "`!profil [@Mitglied]`: Profil mit XP, Coins und Serie",
        "`!leaderboard [woche|monat|alltime]`: Rangliste",
        "`!daily`: einmal am Tag XP und MoodleCoins abholen",
    ],
    "💰 MoodleCoins und Shop": [
        "`!coins`: dein Kontostand",
        "`!shop`: Angebot ansehen",
        "`!buy <Artikel>`: etwas kaufen",
    ],
    "🧠 Quiz": [
        "`!quiz [Fach]`: eine Frage stellen",
        "`!antwort <Nummer>`: Frage beantworten",
        "`!quizkategorien`: alle Fächer",
        "`!quizrang`: Rangliste",
    ],
    "🐱 Deine Katze": [
        "`!fuettern`, `!streicheln`, `!spielen`: Pflege bringt MoodleCoins",
        "`!arzt`: kranke Katze heilen (10 Coins)",
        "`!status`: wie es ihr geht",
    ],
    "📚 Gemeinsam lernen": [
        "`!treffen`: die nächsten Lerntreffen",
        "`!treffen neu <Zeit> <Thema> | <Ort>`: eines ansetzen, zum Beispiel `15.01. 18:00`",
        "`!treffen absagen <Nr>`: dein Treffen absagen",
        "`!lernen [Minuten] [Fach]`, `!lernen stopp`: Fokuszeit, bringt XP und Coins",
        "`!lernen rang [woche|monat|alltime]`: wer lernt am meisten?",
        "`!wochenziel`: unser gemeinsames Ziel",
        "Zu zweit im Sprachkanal zählt die Zeit automatisch.",
    ],
    "🎵 Musik im Sprachkanal": [
        "`!musik`: was gerade läuft und was wartet",
        "`!musik dazu <YouTube-Link>`: ein Stück in die Warteschlange stellen",
        "`!musik pause`, `!musik weiter`: anhalten und fortsetzen",
        "`!musik naechstes`: das nächste Stück, bei fremden wird abgestimmt",
        "`!musik stopp`: Gaia aus dem Sprachkanal schicken",
    ],
    "📌 Pinnwand": [
        "`!spruch [@Mitglied]`: ein zufälliger Spruch",
        "`!spruch neu @Mitglied <Text>`: einen aufhängen",
        "`!spruch loeschen <Nr>`: einen abnehmen",
        "⭐ unter eine Nachricht: Die besten kommen an die Pinnwand",
    ],
    "🎄 Adventkalender": [
        "`!tuerchen`: das heutige Türchen öffnen (1. bis 24. Dezember)",
        "`!antwort <Text>`: Quiz-Türchen lösen",
    ],
    "⏰ Erinnerungen": [
        "`!erinnerung <Zeit> <Text>`: zum Beispiel `30m`, `17:00`, `morgen 09:00` oder `24.12. 18:00`",
        "`!erinnerung liste`: offene Erinnerungen",
        "`!erinnerung loeschen <Nr>`: eine löschen",
    ],
    "📅 Termine": [
        "`!geburtstag TT.MM`: deinen Geburtstag eintragen",
        "`!geburtstag meiner`, `!geburtstag loeschen`: ansehen oder entfernen",
        "`!naechste_ereignisse [Tage]`: Geburtstage und Feiertage",
        "`!feiertage`: österreichische Feiertage",
        "`!abwesend <Tage> <Grund>`, `!zurück`, `!abwesenheiten`: wer ist weg?",
    ],
    "📊 Umfragen": [
        "`!umfrage \"Frage\" \"Option 1\" \"Option 2\"`: Abstimmung mit bis zu 10 Optionen",
        "`!jaein <Frage>`: Ja oder Nein",
    ],
    "🎲 Für zwischendurch": [
        "`!orakel`, `!würfeln`, `!kompliment`, `!keks`, `!film`",
        "`!verbot_vorschlagen <Wort>`: ein Verbotswort vorschlagen",
    ],
}
ADMIN = [
    "`!warn @Mitglied <Grund>`, `!verwarnungen @Mitglied`, `!verwarnungen_loeschen @Mitglied`",
    "`!mute @Mitglied <Dauer> [Grund]`, `!unmute @Mitglied`",
    "`!verbot_liste`, `!verbot_hinzufuegen <Wort>`, `!verbot_loeschen <Wort>`",
    "`!addxp @Mitglied <Menge>`, `!removexp @Mitglied <Menge>`",
    "`!geburtstag_admin @Mitglied TT.MM`, `!geburtstag_admin_loeschen @Mitglied`",
    "`!einrichten`: fehlende Rollen und den Protokoll-Kanal anlegen",
    "`!rollenscan`: alle Rollen am Server auslesen und mit denen von Gaia abgleichen",
    "`!rollenmenue`: Nachricht für die Fach-Rollen posten",
    "`!rollenmessage [ID]`: bestehende Nachricht dafür verwenden",
    "`!export`: lesbare Kopie aller Daten schreiben",
]


def start_embed() -> discord.Embed:
    return discord.Embed(
        title="🌍 Was kann Gaia?", color=discord.Color.green(),
        description="Wähle unten einen Bereich. Fast alles geht mit `/` und mit `!`.")


def bereich_embed(wert: str, ist_admin: bool) -> discord.Embed:
    if wert == "admin":
        if not ist_admin:
            return discord.Embed(description="⛔ Das ist nur für die Moderation.", color=discord.Color.red())
        return discord.Embed(title="🔐 Moderation", description="\n".join(ADMIN), color=discord.Color.red())
    titel = next((t for t in BEREICHE if t == wert), None)
    if titel is None:
        return discord.Embed(description="Diesen Bereich gibt es nicht mehr. Bitte ruf `/hilfe` neu auf.")
    return discord.Embed(title=titel, description="\n".join(BEREICHE[titel]), color=discord.Color.green())


class HilfeAuswahl(discord.ui.Select):
    def __init__(self):
        optionen = []
        for titel in BEREICHE:
            emoji, _, name = titel.partition(" ")
            optionen.append(discord.SelectOption(label=name, value=titel, emoji=emoji))
        optionen.append(discord.SelectOption(label="Moderation", value="admin", emoji="🔐"))
        super().__init__(placeholder="Bereich wählen …", options=optionen, custom_id="hilfe:bereich")

    async def callback(self, interaction: discord.Interaction):
        rechte = getattr(interaction.user, "guild_permissions", None)
        darf = bool(rechte and (rechte.administrator or rechte.kick_members or rechte.moderate_members))
        await interaction.response.send_message(embed=bereich_embed(self.values[0], darf), ephemeral=True)


class HilfeMenue(discord.ui.View):
    """Ohne Zeitlimit, damit das Menü auch nach einem Neustart funktioniert."""

    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(HilfeAuswahl())
