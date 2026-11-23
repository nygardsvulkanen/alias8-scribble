#!/bin/bash
# Copies the remote script from this repo to the folder Ableton Live loads it from.
#   ./deploy.sh              deploy (stops if Live's settings.py differs from the repo's)
#   ./deploy.sh pull-settings  copy Live's settings.py into the repo first (your own edits)
#   ./deploy.sh force        deploy and overwrite Live's settings.py
set -e
cd "$(dirname "$0")"
DEST="${ALIAS8_DEST:-$HOME/Music/Ableton/User Library/Remote Scripts/Alias8_Live}"
mkdir -p "$DEST"
if [ "$1" = "pull-settings" ]; then
  cp "$DEST/settings.py" Alias8_Live/settings.py && echo "settings.py copied from Live into the repo."; exit 0
fi
if [ -f "$DEST/settings.py" ] && ! cmp -s "$DEST/settings.py" Alias8_Live/settings.py && [ "$1" != "force" ]; then
  echo "Live's settings.py differs from the repo's (edited by hand?):"
  diff -u Alias8_Live/settings.py "$DEST/settings.py" | head -40
  echo "Run ./deploy.sh pull-settings to keep Live's version, or ./deploy.sh force to overwrite it."; exit 1
fi
for f in Alias8Live.py logic.py settings.py __init__.py; do cp "Alias8_Live/$f" "$DEST/$f"; done
rm -rf "$DEST/__pycache__"
echo "Deployed to: $DEST"
echo "Reload in Live: Settings > Link, Tempo & MIDI > Control Surface None, then Alias8_Live."
