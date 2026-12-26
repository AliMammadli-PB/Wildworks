#!/bin/bash
# Builds the chess engine that the analysis asks: Content/Genesis/Chess/caissa.exe (docs/CHESS.md, docs/ASSET_LICENSES.md).
#   bash Tools/chess/caissa.sh <folder of Caissa's source> <its net, eval-ml-8-152B-spsa.pnn> [target, default x86_64-windows-gnu] [where to, default the game]
# Source: https://github.com/Witek902/caissa, 2.0, commit bb725799e9b19ebdaa0d584f5433fc1c3019e349. Net: https://github.com/Witek902/Caissa-Nets, commit 299da9e5ced61b720474f1bd02324b2e84bcb317.
# Nothing of it is changed. Needs a python with ziglang 0.17.1 (pip install ziglang), which builds for Windows from anywhere: PYTHON=<that python>.
set -e
Src=$(realpath "$1"); Net=$(realpath "$2"); Target=${3:-x86_64-windows-gnu}; Out=$(realpath -m "${4:-$(dirname "$0")/../../Content/Genesis/Chess/caissa.exe}")
Zig="${PYTHON:-python3} -m ziglang c++"; Tmp=$(mktemp -d); trap 'rm -rf "$Tmp"' EXIT
mkdir "$Tmp/inc"; for h in Windows WinBase; do echo "#include <${h,,}.h>" > "$Tmp/inc/$h.h"; done # its names are written small here
Flags=(-target "$Target" -mcpu=haswell -std=c++20 -O3 -funroll-loops -fno-rtti -fno-exceptions -fomit-frame-pointer -fno-math-errno -fno-trapping-math -fno-stack-protector -fno-sanitize=all -w
  -DCONFIGURATION_FINAL -DNDEBUG -DCAISSA_VERSION='"2.0"' -DCAISSA_EVALFILE="\"$Net\"" -DUSE_SSE -DUSE_SSE2 -DUSE_SSE4 -DUSE_POPCNT -DUSE_AVX2)
case "$Target" in *windows*) Flags+=(-I "$Tmp/inc");; esac
cd "$Src/src"
Running=()
for f in backend/*.cpp frontend/*.cpp backend/syzygy/tbprobe.cpp; do
  $Zig "${Flags[@]}" -c "$f" -o "$Tmp/$(basename "$f" .cpp).o" & Running+=($!)
  if [ ${#Running[@]} -ge 4 ]; then wait "${Running[0]}"; Running=("${Running[@]:1}"); fi
done
for p in "${Running[@]}"; do wait "$p"; done
mkdir -p "$(dirname "$Out")"
$Zig -target "$Target" -mcpu=haswell -O3 -s "$Tmp"/*.o -o "$Out"
ls -l "$Out"; sha256sum "$Out"
