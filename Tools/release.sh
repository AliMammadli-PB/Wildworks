#!/bin/bash
# Release a new version to playmint.tr/game for Linux and Windows:   Tools/release.sh 0.1.2
# Players get it the next time they start the game (the launchers download only the changed files).
# ONLY=linux or ONLY=windows does one platform. FULL=1 also re-uploads the Linux first-install archive and Windows setup.
set -euo pipefail
VERSION="${1:?usage: Tools/release.sh <version>}"
PROJECT="$(cd "$(dirname "$0")/.." && pwd)"; TOOLS="$PROJECT/Tools"
OUT="$(cd "$PROJECT/.." && pwd)/Build"; REMOTE=pos:/var/www/playmint-game
printf '// Written by Tools/release.sh.\n#define WW_VERSION TEXT("%s")\n' "$VERSION" > "$PROJECT/Source/Wildworks/WWVersion.h"
mkdir -p "$OUT"

if [ "${ONLY:-linux}" = linux ]; then
	ENGINE="${UE_ROOT:-$HOME/UnrealEngine/UE_5.9}"; GAME="$OUT/Wildworks-Linux"
	rm -rf "$OUT/Linux"
	"$ENGINE/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PROJECT/Wildworks.uproject" -platform=Linux -clientconfig=Shipping \
		-build -cook -stage -pak -archive -archivedirectory="$OUT" -nop4 -utf8output -unattended > "$OUT/linux.log" 2>&1 || { tail -30 "$OUT/linux.log"; exit 1; }
	rm -rf "$GAME.old"; [ ! -d "$GAME" ] || mv "$GAME" "$GAME.old"   # the last good one goes only when there is a new one
	mv "$OUT/Linux" "$GAME"
	cp "$TOOLS/launcher/Wildworks.sh" "$TOOLS/launcher/README.txt" "$GAME/"
	rm -f "$GAME"/Manifest_*.txt "$GAME"/Wildworks/Binaries/Linux/*.debug "$GAME"/Wildworks/Binaries/Linux/*.sym   # debug symbols: 220 MB players never need
	"$TOOLS/publish.sh" "$GAME" linux "$VERSION"
	if [ -n "${FULL:-}" ]; then
		tar -czf "$OUT/Wildworks-Linux.tar.gz" -C "$OUT" Wildworks-Linux
		rsync -a --partial --info=progress2 "$OUT/Wildworks-Linux.tar.gz" "$REMOTE/downloads/"
	fi
fi

if [ "${ONLY:-windows}" = windows ]; then
	# The Windows engine and Microsoft's compiler run under Wine. AutomationTool cannot find the project's targets
	# there, so the code is built with UnrealBuildTool directly and BuildCookRun only cooks and stages.
	WIN="$HOME/UnrealEngine/UE_5.9_Win"; GAME="$OUT/Wildworks-Windows"; Z='Z:'"${PROJECT//\//\\}"
	export WINEPREFIX="$HOME/UnrealEngine/wineprefix" WINEDEBUG=-all UE_SDKS_ROOT='Z:\home\panda\UnrealEngine\AutoSDK'
	DOTNET="$WIN/Engine/Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe"
	rm -rf "$OUT/Windows"
	( cd "$WIN/Engine/Source"
	  for target in "Wildworks Win64 Shipping" "WildworksEditor Win64 Development"; do
		wine "$DOTNET" ../Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll $target "-project=$Z\\Wildworks.uproject" -NoUBA > "$OUT/windows-build.log" 2>&1 || { tr -d '\r' < "$OUT/windows-build.log" | grep -E 'error|Result' | head -20; exit 1; }
	  done )
	( cd "$WIN" && wine "$DOTNET" Engine/Binaries/DotNET/AutomationTool/AutomationTool.dll BuildCookRun "-project=$Z\\Wildworks.uproject" -platform=Win64 -clientconfig=Shipping \
		-nocompileeditor -cook -stage -pak -archive "-archivedirectory=Z:${OUT//\//\\}" -nop4 -utf8output -unattended > "$OUT/windows.log" 2>&1 ) || { tr -d '\r' < "$OUT/windows.log" | tail -30; exit 1; }
	rm -rf "$GAME.old"; [ ! -d "$GAME" ] || mv "$GAME" "$GAME.old"
	mv "$OUT/Windows" "$GAME"
	rm -f "$GAME"/Manifest_*.txt; find "$GAME" -name '*.pdb' -delete
	"$TOOLS/publish.sh" "$GAME" windows "$VERSION"
	if [ -n "${FULL:-}" ]; then
		# WildworksLauncher.exe is built on Windows (Tools\launcher\build.bat) and lies in the repository
		rsync -a "$TOOLS/launcher/WildworksLauncher.exe" "$REMOTE/downloads/Wildworks-Setup.exe"
	fi
fi
echo "released $VERSION"
