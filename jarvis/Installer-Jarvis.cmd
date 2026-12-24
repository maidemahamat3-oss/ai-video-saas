@echo off
title Installation de Jarvis
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer.ps1"
if errorlevel 1 echo. & echo L installation a echoue. Envoie une photo de cette fenetre a Claude.
pause
