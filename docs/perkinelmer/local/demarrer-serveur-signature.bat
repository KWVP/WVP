@echo off
rem Demarre le serveur de signature local (http://localhost:8765)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-signing-server.ps1" %*
