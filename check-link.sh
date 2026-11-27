#!/bin/bash
# Shows where Live's Remote Scripts/Alias8_Scribble points, and creates the link to this repo if it's missing.
# A real folder in its place is moved to the Desktop as a backup (never deleted).
set -e
cd "$(dirname "$0")"
SRC="$(pwd)/Alias8_Scribble"
LINK="${ALIAS8_DEST:-$HOME/Music/Ableton/User Library/Remote Scripts/Alias8_Scribble}"
if [ -L "$LINK" ]; then
  TARGET="$(readlink "$LINK")"
  echo "Remote Scripts/Alias8_Scribble -> $TARGET"
  if [ "$TARGET" = "$SRC" ]; then echo "OK: Live loads the script from this repo."; exit 0; fi
  echo "The link points somewhere else. Fix it with: ln -sfn \"$SRC\" \"$LINK\""; exit 1
fi
if [ -e "$LINK" ]; then
  BACKUP="$HOME/Desktop/Alias8_Scribble-backup-$(date +%Y-%m-%d-%H%M%S)"
  mv "$LINK" "$BACKUP"
  echo "Moved the old folder to: $BACKUP"
fi
mkdir -p "$(dirname "$LINK")"
ln -s "$SRC" "$LINK"
echo "Created: Remote Scripts/Alias8_Scribble -> $SRC"
echo "Reload in Live: Settings > Link, Tempo & MIDI > Control Surface None, then Alias8_Scribble."
