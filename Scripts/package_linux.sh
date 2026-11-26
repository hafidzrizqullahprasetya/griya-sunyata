#!/usr/bin/env bash
# Package the Linux build: Scripts/package_linux.sh [output dir]
#
# Compiles every Blueprint from a fresh process first. The editor keeps compiled classes in memory, so an
# asset saved with a stale function signature looks fine there and only fails in the cook, 25 minutes in.
set -euo pipefail

UE="${UE_ROOT:-$HOME/UnrealEngine/UE_5.8}"
PROJECT="$(cd "$(dirname "$0")/.." && pwd)/GriyaSunyata.uproject"
OUT="${1:-$HOME/UnrealProjects/GriyaSunyata_Build}"

if pgrep -x UnrealEditor >/dev/null; then
    echo "Close the Unreal editor first: the cook needs about 6 GB of free memory." >&2
    exit 1
fi
mkdir -p "$OUT"

echo "[1/2] Compiling all Blueprints..."
"$UE/Engine/Binaries/Linux/UnrealEditor-Cmd" "$PROJECT" -run=CompileAllBlueprints -unattended -nullrhi -nosplash \
    > "$OUT/blueprints.log" 2>&1 || true
summary="$(grep -o 'Compiling Completed with.*' "$OUT/blueprints.log" | tail -1)"
echo "      ${summary:-no summary, see $OUT/blueprints.log}"
if [[ "$summary" != "Compiling Completed with 0 errors and 0 warnings and 0 blueprints that failed to load." ]]; then
    grep -E 'Error: \[AssetLog\]|Warning: \[AssetLog\]' "$OUT/blueprints.log" | grep -v 'LogInit: Display' | sort -u >&2 || true
    echo "Blueprints are not clean, not packaging." >&2
    exit 1
fi

echo "[2/2] Cooking and packaging (log: $OUT/build.log)..."
"$UE/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PROJECT" -noP4 -platform=Linux \
    -clientconfig=Shipping -cook -stage -pak -iostore -compressed -prereqs -nodebuginfo \
    -archive -archivedirectory="$OUT" -unattended -utf8output > "$OUT/build.log" 2>&1 || {
        grep -E 'Error:|ExitCode' "$OUT/build.log" | grep -v 'LogInit: Display' | sort -u | tail -10 >&2
        exit 1
    }
echo "Done: $OUT/Linux/GriyaSunyata.sh ($(du -sh "$OUT/Linux" | cut -f1))"
