Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
Name "Media Pocket"
OutFile "MediaPocket-Setup-2.3.exe"
InstallDir "$LOCALAPPDATA\Programs\MediaPocket"
RequestExecutionLevel user
SetCompressor zlib
VIProductVersion "2.3.0.0"
VIAddVersionKey "ProductName" "Media Pocket"
VIAddVersionKey "FileDescription" "Media Pocket Installer"
VIAddVersionKey "FileVersion" "2.3.0"
VIAddVersionKey "LegalCopyright" "Media Pocket and respective component authors"
!define MUI_ICON "runtime\MediaPocket.ico"
!define MUI_UNICON "runtime\MediaPocket.ico"
!define MUI_WELCOMEPAGE_TITLE "Install Media Pocket 2.3"
!define MUI_WELCOMEPAGE_TEXT "Save videos and photos on this PC.$\r$\n$\r$\nClose Media Pocket before continuing. Setup installs for your Windows account and adds a Start menu shortcut."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION Launch
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
Function .onInit
 ${IfNot} ${RunningX64}
 MessageBox MB_OK "Media Pocket needs 64-bit Windows."
 Abort
 ${EndIf}
FunctionEnd
Function Launch
 SetOutPath "$INSTDIR\app"
 Exec '"$INSTDIR\app\pythonw.exe" "$INSTDIR\app\app.py"'
FunctionEnd
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\MediaPocketDesktop"
Section "Media Pocket and required components" main
 SectionIn RO
 SetOutPath "$INSTDIR\app"
 File /r "runtime\*"
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 CreateShortcut "$SMPROGRAMS\Media Pocket.lnk" "$INSTDIR\app\pythonw.exe" '"$INSTDIR\app\app.py"' "$INSTDIR\app\MediaPocket.ico"
 WriteRegStr HKCU "${KEY}" "DisplayName" "Media Pocket"
 WriteRegStr HKCU "${KEY}" "DisplayVersion" "2.3.0"
 WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\app\MediaPocket.ico"
 WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
SectionEnd
Section "Desktop shortcut" desktop
 CreateShortcut "$DESKTOP\Media Pocket.lnk" "$INSTDIR\app\pythonw.exe" '"$INSTDIR\app\app.py"' "$INSTDIR\app\MediaPocket.ico"
SectionEnd
Section "Uninstall"
 Delete "$DESKTOP\Media Pocket.lnk"
 Delete "$SMPROGRAMS\Media Pocket.lnk"
 DeleteRegKey HKCU "${KEY}"
 RMDir /r "$INSTDIR\app"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
SectionEnd
