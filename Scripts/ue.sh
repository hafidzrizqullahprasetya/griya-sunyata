#!/usr/bin/env bash
# Launch Unreal Editor 5.8 (Linux) with the MCP stack the agents use, kept out of the .uproject so
# teammates on Windows open the project without these plugins.
# Usage: Scripts/ue.sh [/path/to/Project.uproject] [extra editor args]
#   UE_ROOT=/path/to/UE_5.8   engine folder (default ~/UnrealEngine/UE_5.8)
#   UE_MCP_PORT=8765          port of the editor's MCP server
#   UE_PROFILE=0              skip the low-end performance profile below
UE="${UE_ROOT:-$HOME/UnrealEngine/UE_5.8}"
PORT="${UE_MCP_PORT:-8765}"
PROJECT="${1:-$(cd "$(dirname "$0")/.." && pwd)/GriyaSunyata.uproject}"
[ $# -gt 0 ] && shift
# Keep the desktop input method (IBus) out of the editor: with it attached, key presses stopped reaching
# the viewport on the development PC while the mouse still worked.
export XMODIFIERS=@im=none SDL_IM_MODULE=fcitx
unset GTK_IM_MODULE QT_IM_MODULE CLUTTER_IM_MODULE
# Performance profile for an integrated GPU (Vega 7: about 33 FPS instead of 13). Console commands outrank the
# game's own "Grafis" levels, so test those levels with UE_PROFILE=0.
PROFILE=("-execcmds=r.AntiAliasingMethod 2, r.ScreenPercentage 70, sg.GlobalIlluminationQuality 2, sg.ShadowQuality 2, sg.EffectsQuality 2")
[ "${UE_PROFILE:-1}" = "0" ] && PROFILE=()
exec "$UE/Engine/Binaries/Linux/UnrealEditor" "$PROJECT" "$@" \
  -EnablePlugins=ModelContextProtocol,EditorToolset,VibeUE \
  -ModelContextProtocolStartServer -ModelContextProtocolPort="$PORT" \
  "-ini:Engine:[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=66" \
  "${PROFILE[@]}"
