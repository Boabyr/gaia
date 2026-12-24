#!/bin/sh
# Prüft die Musik im Container:
#   docker exec gaia sh /app/scripts/musik-selbsttest.sh
# Eine Zeile ✓/✗ je Prüfung, Exit 1, sobald eine scheitert.
# Anderes Testvideo: als erstes Argument die Video-ID mitgeben.
set -eu

VID="${1:-dQw4w9WgXcQ}"   # Rick Astley, 3:33; "Me at the zoo" wurde am Server als Bot gesperrt
FEHLER=0
AUS=$(mktemp)
ERR=$(mktemp)
URL=$(mktemp)    # Tonadresse aus dem Abruf, für den FFmpeg-Test
trap 'rm -f "$AUS" "$ERR" "$URL"' EXIT

# pruefe <Name> <Befehl ...>: erste Ausgabezeile bei Erfolg, die letzten bei Fehler
pruefe() {
    name=$1
    shift
    if "$@" >"$AUS" 2>"$ERR"; then
        printf '✓ %s: %s\n' "$name" "$(head -n 1 "$AUS")"
    else
        printf '✗ %s\n' "$name"
        cat "$AUS" "$ERR" | tail -n 5 | sed 's/^/    /'
        FEHLER=1
    fi
}

# Wie im Bot (ytdlp.py), aber mit Warnungen: die sind hier gerade das Interessante.
# Erst der Standardzugang, bei Bot-Sperre der Ersatzzugang (ERSATZ_ZUGANG in ytdlp.py).
song_holen() {
    song_holen_mit "" || song_holen_mit visionos
}

song_holen_mit() {
    zugang=$1
    if [ -n "$zugang" ]; then
        set -- --extractor-args "youtube:player_client=$zugang"
    else
        set --
    fi
    if [ -n "${YTDLP_COOKIES:-}" ]; then
        set -- "$@" --cookies "$YTDLP_COOKIES"
    fi
    if [ -n "${JUKEBOX_PROXY:-}" ]; then
        set -- "$@" --proxy "$JUKEBOX_PROXY"
    fi
    json=$(mktemp)
    if timeout 60 yt-dlp -J -f bestaudio --no-playlist "$@" -- \
            "https://www.youtube.com/watch?v=$VID" >"$json" &&
        python -c '
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
url = d.get("url") or d["requested_formats"][0]["url"]
assert url, "keine Tonadresse"
open(sys.argv[2], "w", encoding="utf-8").write(url)
print("%s (%s s), Zugang %s" % (d.get("title"), d.get("duration"), sys.argv[3]))
' "$json" "$URL" "${zugang:-standard}"; then
        rm -f "$json"
    else
        rm -f "$json"
        return 1
    fi
}

# Wie im Bot (tonquelle in cogs/jukebox.py): 3 s Ton lesen. Hier scheitert es,
# wenn YouTube die Adresse zwar herausgibt, den Ton aber verweigert.
ton_lesen() {
    url=$(cat "$URL")
    [ -n "$url" ] || { echo "kein Abruf, keine Adresse"; return 1; }
    if [ -n "${JUKEBOX_PROXY:-}" ]; then
        set -- -http_proxy "$JUKEBOX_PROXY"
    else
        set --
    fi
    timeout 60 ffmpeg -nostdin -v error \
        -reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 "$@" \
        -t 3 -i "$url" -vn -f null - &&
        echo "3 s Ton gelesen"
}

# Mit Heimtunnel: von außen gesehene Adresse. Muss der Heimanschluss sein, nicht der Server.
heimtunnel() {
    python -c '
import os, urllib.request
p = os.environ["JUKEBOX_PROXY"]
op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": p, "https": p}))
print("raus über", op.open("https://api.ipify.org", timeout=15).read().decode())
'
}

sprachpakete() {
    python -c '
import nacl, davey, discord.opus
assert discord.opus._load_default(), "libopus fehlt"
print("PyNaCl %s, davey %s, libopus geladen" % (nacl.__version__, davey.__version__))
'
}

pruefe "FFmpeg" ffmpeg -version
pruefe "Deno" deno --version
pruefe "yt-dlp" yt-dlp --version
pruefe "Sprachpakete" sprachpakete
if [ -n "${JUKEBOX_PROXY:-}" ]; then
    pruefe "Heimtunnel" heimtunnel
else
    echo "– Heimtunnel: JUKEBOX_PROXY nicht gesetzt, YouTube direkt vom Server"
fi
pruefe "Song von YouTube" song_holen
pruefe "Ton über FFmpeg" ton_lesen

if [ "$FEHLER" -eq 0 ]; then
    echo "Alles in Ordnung, Gaia kann Musik spielen."
else
    echo "Etwas fehlt noch, siehe oben."
fi
exit "$FEHLER"
