#!/usr/bin/env bash
# Launch Unreal Editor 5.8 (Linux or macOS) with the MCP stack the agents use, kept out of the .uproject so
# teammates open the project without these plugins.
# Usage: Scripts/ue.sh [/path/to/Project.uproject] [extra editor args]
#   UE_ROOT=/path/to/UE_5.8   engine folder (default ~/UnrealEngine/UE_5.8 on Linux,
#                             "/Users/Shared/Epic Games/UE_5.8" on macOS)
#   UE_MCP_PORT=8765          port of the editor's MCP server
#   UE_PROFILE=0|1            low-end performance profile below (default on for Linux, off for macOS)
if [ "$(uname)" = "Darwin" ]; then
  UE="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.8}"
  EDITOR="$UE/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
  DEFAULT_PROFILE=0
else
  UE="${UE_ROOT:-$HOME/UnrealEngine/UE_5.8}"
  EDITOR="$UE/Engine/Binaries/Linux/UnrealEditor"
  DEFAULT_PROFILE=1
  # Keep the desktop input method (IBus) out of the editor: with it attached, key presses stopped reaching
  # the viewport on the development PC while the mouse still worked.
  export XMODIFIERS=@im=none SDL_IM_MODULE=fcitx
  unset GTK_IM_MODULE QT_IM_MODULE CLUTTER_IM_MODULE
fi
if [ ! -x "$EDITOR" ]; then
  echo "Unreal Editor not found at $EDITOR. Set UE_ROOT to your UE 5.8 folder." >&2
  exit 1
fi
PORT="${UE_MCP_PORT:-8765}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT="$ROOT/GriyaSunyata.uproject"
case "${1:-}" in *.uproject) PROJECT="$1"; shift ;; esac
PLUGINS="ModelContextProtocol,EditorToolset"
if [ -f "$UE/Engine/Plugins/Marketplace/VibeUE/VibeUE.uplugin" ] || [ -f "$ROOT/Plugins/VibeUE/VibeUE.uplugin" ]; then
  PLUGINS="$PLUGINS,VibeUE"
else
  echo "VibeUE not installed: starting with Unreal's own MCP tools only." >&2
fi
# Performance profile for an integrated GPU (Vega 7: disables Lumen GI/SSR while keeping sharp textures and torch shadows
# from DefaultScalability.ini @0). Console commands outrank the game's own "Grafis" levels, so test those with UE_PROFILE=0.
PROFILE=("-execcmds=r.AntiAliasingMethod 2, r.ScreenPercentage 75, sg.GlobalIlluminationQuality 0, sg.ReflectionQuality 0, sg.ShadowQuality 0, sg.EffectsQuality 0, sg.ViewDistanceQuality 0, sg.TextureQuality 0")
[ "${UE_PROFILE:-$DEFAULT_PROFILE}" = "0" ] && PROFILE=()
exec "$EDITOR" "$PROJECT" "$@" \
  -EnablePlugins="$PLUGINS" \
  -ModelContextProtocolStartServer -ModelContextProtocolPort="$PORT" \
  "-ini:Engine:[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=66" \
  "${PROFILE[@]}"
