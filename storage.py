"""Atomares Lesen/Schreiben der JSON-Dateien.

data.json wird bei fast jeder Nachricht geschrieben. Ein Absturz oder
Container-Neustart mitten im Schreiben hat die Datei bisher zerstört.
"""
import json
import os
import tempfile


def json_laden(pfad: str, standard):
    try:
        with open(pfad, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return standard
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        print(f"⚠️ {pfad} ist beschädigt ({e}) – nutze Standardwerte.")
        return standard


def json_atomisch_speichern(pfad: str, daten) -> None:
    """Schreibt erst in eine Temp-Datei, dann os.replace (atomar)."""
    ordner = os.path.dirname(os.path.abspath(pfad))
    fd, temp = tempfile.mkstemp(dir=ordner, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, pfad)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise
