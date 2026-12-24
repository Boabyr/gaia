"""Ziel von Dockers HEALTHCHECK: 0, solange der Bot jede Minute sein Lebenszeichen schreibt."""
import os
import sys
import time

MAX_ALTER_S = 300


def ist_gesund(pfad: str, max_alter_s: int = MAX_ALTER_S) -> bool:
    try:
        return time.time() - os.path.getmtime(pfad) < max_alter_s
    except OSError:
        return False


if __name__ == "__main__":
    sys.exit(0 if ist_gesund(os.path.join(os.getenv("DATEN_ORDNER") or ".", "heartbeat")) else 1)
