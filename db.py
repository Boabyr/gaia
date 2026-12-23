"""SQLite-Speicher für den Bot-State.

Bisher wurde bei fast jeder Nachricht die komplette data.json neu geschrieben.
Hier landet jeder Top-Level-Bereich (user_xp, streaks, ...) in einer eigenen
Zeile; geschrieben wird nur, was sich seit dem letzten Speichern geändert hat.
WAL-Modus macht die Schreibvorgänge robust gegen Abstürze.
"""
import json
import os
import sqlite3

DB_DATEI = "gaia.db"


class Datenspeicher:
    def __init__(self, pfad: str = DB_DATEI):
        self.pfad = pfad
        self._stand: dict[str, str] = {}
        self._conn = sqlite3.connect(pfad)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS daten ("
            "  schluessel TEXT PRIMARY KEY,"
            "  wert       TEXT NOT NULL"
            ")"
        )
        self._conn.commit()

    # -- Lesen ---------------------------------------------------------------

    def ist_leer(self) -> bool:
        return self._conn.execute("SELECT COUNT(*) FROM daten").fetchone()[0] == 0

    def lade_alles(self) -> dict:
        daten = {}
        for schluessel, wert in self._conn.execute("SELECT schluessel, wert FROM daten"):
            try:
                daten[schluessel] = json.loads(wert)
            except json.JSONDecodeError:
                print(f"⚠️ Wert für '{schluessel}' ist beschädigt und wird übersprungen.")
                continue
            self._stand[schluessel] = wert
        return daten

    # -- Schreiben -----------------------------------------------------------

    def speichere(self, daten: dict) -> int:
        """Schreibt nur geänderte Bereiche. Gibt die Anzahl der Schreibvorgänge zurück."""
        zu_schreiben = []
        for schluessel, wert in daten.items():
            serialisiert = json.dumps(wert, ensure_ascii=False, sort_keys=True)
            if self._stand.get(schluessel) != serialisiert:
                zu_schreiben.append((schluessel, serialisiert))

        if not zu_schreiben:
            return 0

        self._conn.executemany(
            "INSERT INTO daten (schluessel, wert) VALUES (?, ?) "
            "ON CONFLICT(schluessel) DO UPDATE SET wert = excluded.wert",
            zu_schreiben,
        )
        self._conn.commit()
        self._stand.update(dict(zu_schreiben))
        return len(zu_schreiben)

    # -- Migration & Export --------------------------------------------------

    def importiere_json(self, json_pfad: str) -> bool:
        """Einmalige Übernahme einer bestehenden data.json. True, wenn importiert."""
        if not self.ist_leer() or not os.path.exists(json_pfad):
            return False
        try:
            with open(json_pfad, "r", encoding="utf-8") as f:
                daten = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            print(f"⚠️ data.json konnte nicht importiert werden: {e}")
            return False
        if not isinstance(daten, dict) or not daten:
            return False
        self.speichere(daten)
        print(f"📦 {len(daten)} Bereiche aus {json_pfad} nach {self.pfad} übernommen.")
        return True

    def exportiere_json(self, json_pfad: str) -> None:
        """Lesbarer Snapshot als Sicherheitsnetz (Shutdown, !export)."""
        from storage import json_atomisch_speichern
        json_atomisch_speichern(json_pfad, self.lade_alles())

    def schliessen(self) -> None:
        self._conn.commit()
        self._conn.close()
