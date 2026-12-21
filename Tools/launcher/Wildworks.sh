#!/bin/sh
# Wildworks launcher: brings the game up to date, then starts it.
# The site publishes manifest.txt ("version X" then "sha256 mode path" per file) and each file under objects/<sha256>.
cd "$(dirname "$0")" || exit 1
BASE="${WW_UPDATE_URL:-https://playmint.tr/game/builds/linux}"

say() { echo "Wildworks: $*"; command -v notify-send >/dev/null 2>&1 && notify-send -a Wildworks "Wildworks" "$*" 2>/dev/null; return 0; }

update() {
	curl -fsS -m 15 -o .manifest.new "$BASE/manifest.txt?t=$(date +%s)" || return 0   # offline: play what is here
	cmp -s .manifest.new manifest.txt && return 0
	say "updating to $(sed -n 's/^version //p' .manifest.new)..."
	while read -r sum mode path; do
		[ "$sum" = version ] && continue
		case "$path" in /*|*..*|"") say "bad path in manifest, update skipped"; return 1 ;; esac
		[ "$(sha256sum "$path" 2>/dev/null | cut -d' ' -f1)" = "$sum" ] && continue
		mkdir -p "$(dirname "$path")"
		curl -fS --retry 3 -C - -o "$path.part" "$BASE/objects/$sum" || { say "download failed, playing the current version"; return 1; }
		[ "$(sha256sum "$path.part" | cut -d' ' -f1)" = "$sum" ] || { rm -f "$path.part"; say "a downloaded file was damaged, playing the current version"; return 1; }
		[ "$mode" = x ] && chmod +x "$path.part"
		mv -f "$path.part" "$path"   # a rename, so replacing this very script while it runs is safe
	done < .manifest.new
	# ponytail: files dropped from a newer version are left on disk; delete by diffing manifests if that ever matters
	mv -f .manifest.new manifest.txt
	say "updated to $(sed -n 's/^version //p' manifest.txt)"
}

update
[ -n "$WW_NO_RUN" ] && exit 0
exec ./Wildworks/Binaries/Linux/Wildworks-Linux-Shipping Wildworks "$@"
