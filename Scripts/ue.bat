@echo off
rem Launch Unreal Editor 5.8 on Windows with the MCP server the agents use (same flags as Scripts/ue.sh).
rem Usage: Scripts\ue.bat [extra editor args]
rem   set UE_ROOT=D:\Epic Games\UE_5.8   engine folder (default C:\Program Files\Epic Games\UE_5.8)
rem   set UE_MCP_PORT=8765               port of the editor's MCP server
setlocal
if "%UE_ROOT%"=="" set "UE_ROOT=C:\Program Files\Epic Games\UE_5.8"
if "%UE_MCP_PORT%"=="" set "UE_MCP_PORT=8765"
set "EDITOR=%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
set "PROJECT=%~dp0..\GriyaSunyata.uproject"
if not exist "%EDITOR%" (
  echo Unreal Editor not found at "%EDITOR%". Set UE_ROOT to your UE 5.8 folder.
  exit /b 1
)
set "PLUGINS=ModelContextProtocol,EditorToolset"
set "VIBEUE="
if exist "%UE_ROOT%\Engine\Plugins\Marketplace\VibeUE\VibeUE.uplugin" set "VIBEUE=1"
if exist "%~dp0..\Plugins\VibeUE\VibeUE.uplugin" set "VIBEUE=1"
if defined VIBEUE (set "PLUGINS=%PLUGINS%,VibeUE") else (echo VibeUE not installed: starting with Unreal's own MCP tools only.)
start "" "%EDITOR%" "%PROJECT%" -EnablePlugins=%PLUGINS% -ModelContextProtocolStartServer -ModelContextProtocolPort=%UE_MCP_PORT% %*
