; the installer keeps a copy of itself for automatic updates; there are none here, so it is only 150 MB of waste
!macro dropCopy
  Delete "$LOCALAPPDATA\parallel-lives-updater\installer.exe"
  RMDir "$LOCALAPPDATA\parallel-lives-updater"
!macroend
!macro customInstall
  !insertmacro dropCopy
!macroend
; the graphics setting belongs to the program: it goes when the program goes
!macro customUnInstall
  !insertmacro dropCopy
  ${ifNot} ${isUpdated}
    DeleteRegValue HKCU "Software\Microsoft\DirectX\UserGpuPreferences" "$INSTDIR\${APP_EXECUTABLE_FILENAME}"
  ${endIf}
!macroend
