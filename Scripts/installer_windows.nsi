; Griya Sunyata, Windows installer. Build on Windows with NSIS 3 (the zip edition needs no install):
;
;   makensis.exe /DSOURCE=C:\path\GriyaSunyata_Build\Windows /DOUT=C:\path\GriyaSunyata_Setup.exe installer_windows.nsi
;
; SOURCE is the folder Unreal packaged (GriyaSunyata.exe, Engine, GriyaSunyata). The game cannot be one .exe:
; that file is a small launcher for the two folders beside it. The installer is the single file to hand out.
; It installs for the current user only, so it asks for no administrator rights.

Unicode true
!include "MUI2.nsh"

!ifndef SOURCE
  !error "Pass /DSOURCE=<packaged Windows folder>"
!endif
!ifndef OUT
  !define OUT "GriyaSunyata_Setup.exe"
!endif

Name "Griya Sunyata"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\Griya Sunyata"
InstallDirRegKey HKCU "Software\GriyaSunyata" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 64

!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\GriyaSunyata"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\GriyaSunyata.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Mainkan Griya Sunyata sekarang"

!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Indonesian"

Section "Griya Sunyata"
  SetOutPath "$INSTDIR"
  File /r "${SOURCE}\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\Griya Sunyata.lnk" "$INSTDIR\GriyaSunyata.exe"
  CreateDirectory "$SMPROGRAMS\Griya Sunyata"
  CreateShortcut "$SMPROGRAMS\Griya Sunyata\Griya Sunyata.lnk" "$INSTDIR\GriyaSunyata.exe"
  CreateShortcut "$SMPROGRAMS\Griya Sunyata\Hapus Griya Sunyata.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\GriyaSunyata" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "Griya Sunyata"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "1.1.0"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "Kelompok 1 TRPL UGM"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
SectionEnd

; Only what the installer put there is removed, by name. The folder itself goes only if it ends up empty, so a
; player who installed into a folder with other things in it loses nothing. Saves live in
; %LOCALAPPDATA%\GriyaSunyata and are kept.
Section "Uninstall"
  Delete "$DESKTOP\Griya Sunyata.lnk"
  RMDir /r "$SMPROGRAMS\Griya Sunyata"
  RMDir /r "$INSTDIR\Engine"
  RMDir /r "$INSTDIR\GriyaSunyata"
  Delete "$INSTDIR\GriyaSunyata.exe"
  Delete "$INSTDIR\Manifest_DebugFiles_Win64.txt"
  Delete "$INSTDIR\Manifest_NonUFSFiles_Win64.txt"
  Delete "$INSTDIR\Manifest_UFSFiles_Win64.txt"
  Delete "$INSTDIR\NOTICES.txt"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${UNINSTALL_KEY}"
  DeleteRegKey HKCU "Software\GriyaSunyata"
SectionEnd
