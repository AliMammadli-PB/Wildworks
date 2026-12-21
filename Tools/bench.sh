#!/usr/bin/env bash
# One measured run: Tools/bench.sh <label> <preset 0-4> <width> <height> [extra flags]. Nothing is saved to the settings or the save.
# Prints average FPS, frame split, draw calls and the peak video memory seen while it ran.
cd "$(dirname "$0")/.."; L=$1 P=$2 W=$3 H=$4; shift 4
log="$PWD/Saved/Logs/bench-$L.log"; peak=0
timeout 240 ~/UnrealEngine/UE_5.9/Engine/Binaries/Linux/UnrealEditor "$PWD/Wildworks.uproject" /Game/Maps/${MAP:-Genesis} -genesis -gxtest -gxkit -wwpreset=$P -wwshot=${SHOT:-40} -game -NoSplash -windowed -ResX=$W -ResY=$H -wwlang=1 -abslog="$log" "$@" >/dev/null 2>&1 &
pid=$!
while kill -0 $pid 2>/dev/null; do v=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits); ((v>peak)) && peak=$v; sleep 1; done
echo "== $L (preset $P, ${W}x$H $*)  peak VRAM $peak MiB"
grep -a "WW average\|WW frame ms\|WW draws\|PSO creation hitches" "$log" | sed 's/.*LogTemp: Display: //;s/.*LogPSOHitching: //' | tail -4
[[ " $* " == *" -wwgpu "* ]] && python3 Tools/gpu_profile.py "$log"
