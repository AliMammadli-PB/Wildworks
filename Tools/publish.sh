#!/bin/bash
# Publishes a packaged game folder to playmint.tr/game:   publish.sh <folder> <linux|windows> <version>
# Writes manifest.txt ("version X", then "sha256 mode path" per file), uploads each file as objects/<sha256>
# (only the ones the server lacks), and puts the manifest up last: that is the moment the version goes live.
set -euo pipefail
GAME="$(cd "$1" && pwd)"; PLATFORM="$2"; VERSION="$3"
WORK="$(dirname "$GAME")"; OBJ="$WORK/objects-$PLATFORM"; REMOTE=pos:/var/www/playmint-game

cd "$GAME"; rm -rf "$OBJ"; mkdir -p "$OBJ"; rm -f manifest.txt
{ echo "version $VERSION"
  find . -type f -printf '%P\n' | sort | while read -r f; do
	sum=$(sha256sum "$f" | cut -d' ' -f1); ln -f "$f" "$OBJ/$sum"   # hard links: no extra disk
	echo "$sum $([ -x "$f" ] && echo x || echo -) $f"
  done; } > "$WORK/manifest-$PLATFORM.txt"
[ "$PLATFORM" = linux ] && grep -q ' ' <(tail -n +2 "$WORK/manifest-$PLATFORM.txt" | cut -d' ' -f3-) && { echo "a file name has a space; Wildworks.sh cannot handle that"; exit 1; }
cp "$WORK/manifest-$PLATFORM.txt" manifest.txt

ssh pos "mkdir -p /var/www/playmint-game/builds/$PLATFORM/objects"
# ponytail: old objects are never deleted on the server; prune ones no manifest names when disk matters
rsync -a --ignore-existing --info=progress2 "$OBJ/" "$REMOTE/builds/$PLATFORM/objects/"
# the live list stays beside the new one, for publish.py --back
ssh pos "cd /var/www/playmint-game/builds/$PLATFORM && if test -s manifest.txt; then was=\$(head -1 manifest.txt | cut -d' ' -f2); test \"\$was\" = '$VERSION' || cp -p manifest.txt \"manifest-\$was.txt\"; fi"
rsync -a "$WORK/manifest-$PLATFORM.txt" "$REMOTE/builds/$PLATFORM/manifest.txt"
ssh pos 'chmod -R a+rX /var/www/playmint-game'
echo "published $PLATFORM $VERSION"
