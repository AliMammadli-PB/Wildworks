#!/bin/sh
# Wildworks launcher: brings the game up to date, then starts it.
# The site publishes manifest.txt ("version X" then "sha256 mode path" per file) and each file under objects/<sha256>.
cd "$(dirname "$0")" || exit 1
BASE="${WW_UPDATE_URL:-https://playmint.tr/game/builds/linux}"

say() { echo "23:16: $*"; command -v notify-send >/dev/null 2>&1 && notify-send -a 23:16 "23:16" "$*" 2>/dev/null; return 0; }

update() {
	curl -fsS -m 15 -o .manifest.new "$BASE/manifest.txt?t=$(date +%s)" || return 0   # offline: play what is here
	cmp -s .manifest.new manifest.txt && return 0
	# Everything is fetched first and changed at the end, so that a line that breaks leaves the old version whole.
	say "updating to $(sed -n 's/^version //p' .manifest.new)..."
	while read -r sum mode path; do
		[ "$sum" = version ] && continue
		case "$path" in /*|*..*|"") say "bad path in manifest, update skipped"; return 1 ;; esac
		[ "$(sha256sum "$path" 2>/dev/null | cut -d' ' -f1)" = "$sum" ] && continue
		mkdir -p "$(dirname "$path")"
		new="$path.$sum.part"
		for old in "$path".*part; do [ "$old" = "$new" ] || rm -f "$old"; done   # of another version
		[ "$(sha256sum "$new" 2>/dev/null | cut -d' ' -f1)" = "$sum" ] && continue
		curl -fS --retry 3 -C - -o "$new" "$BASE/objects/$sum" || { say "download failed, playing the current version"; return 1; }
		[ "$(sha256sum "$new" | cut -d' ' -f1)" = "$sum" ] || { rm -f "$new"; say "a downloaded file was damaged, playing the current version"; return 1; }
	done < .manifest.new
	while read -r sum mode path; do
		new="$path.$sum.part"
		[ "$sum" != version ] && [ -f "$new" ] || continue
		[ "$mode" = x ] && chmod +x "$new"
		mv -f "$new" "$path" || { say "a file could not be replaced"; return 1; }   # a rename, so replacing this very script while it runs is safe
	done < .manifest.new
	# ponytail: files dropped from a newer version are left on disk; delete by diffing manifests if that ever matters
	mv -f .manifest.new manifest.txt
	say "updated to $(sed -n 's/^version //p' manifest.txt)"
}

update
[ -n "$WW_NO_RUN" ] && exit 0
exec ./Wildworks/Binaries/Linux/Wildworks-Linux-Shipping Wildworks "$@"
