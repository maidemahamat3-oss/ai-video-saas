@echo off
title Installation de la voix de Jarvis
if not exist "%~dp0installer-vocal.ps1" (
  echo Ce fichier est encore dans le zip.
  echo Ferme cette fenetre, fais un clic droit sur le zip, puis "Extraire tout".
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer-vocal.ps1"
if errorlevel 1 echo. & echo L installation a echoue. Envoie une photo de cette fenetre a Claude.
pause
