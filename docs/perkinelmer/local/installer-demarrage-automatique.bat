@echo off
rem Demarre automatiquement le serveur (cache) a chaque ouverture de session Windows
set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\pm-signature-server.bat"
(
echo @echo off
echo start "" /min powershell -WindowStyle Hidden -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-signing-server.ps1" %*
) > "%S%"
echo Demarrage automatique installe : "%S%"
start "" /min powershell -WindowStyle Hidden -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-signing-server.ps1" %*
echo Serveur demarre. Vous pouvez fermer cette fenetre.
pause
