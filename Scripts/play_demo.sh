#!/usr/bin/env bash
# Launch Griya Sunyata in standalone -game mode (1920x1080 HD, ~35% faster than Editor PIE).
# Usage: Scripts/play_demo.sh [extra UE args]
set -euo pipefail

UE="${UE_ROOT:-$HOME/UnrealEngine/UE_5.8}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT="$ROOT/GriyaSunyata.uproject"
EDITOR="$UE/Engine/Binaries/Linux/UnrealEditor"

if [ ! -x "$EDITOR" ]; then
  echo "Unreal Editor not found at $EDITOR. Set UE_ROOT to your UE 5.8 folder." >&2
  exit 1
fi

export XMODIFIERS=@im=none SDL_IM_MODULE=fcitx
unset GTK_IM_MODULE QT_IM_MODULE CLUTTER_IM_MODULE

exec "$EDITOR" "$PROJECT" -game -ResX=1920 -ResY=1080 -ForceRes -WINDOWED "$@"
