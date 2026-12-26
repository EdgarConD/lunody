@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Harmoscope
if exist ".venv\listo" goto abrir

set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Falta Python. Instala la version 3.12 desde https://www.python.org/downloads/
  echo y marca "Add python.exe to PATH" durante la instalacion. Luego abre este archivo otra vez.
  echo.
  echo Python is missing. Install version 3.12 from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" while installing. Then open this file again.
  pause
  exit /b 1
)
echo Preparando Harmoscope. Solo pasa la primera vez y necesita internet...
echo Getting Harmoscope ready. This only happens the first time and needs internet...
%PY% -m venv .venv || goto error
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -e . || goto error
echo listo> ".venv\listo"

:abrir
".venv\Scripts\python.exe" -m chordmaker %*
pause
exit /b 0

:error
echo.
echo No se pudo completar la instalacion. Copia el mensaje de arriba para revisarlo.
echo The installation could not be completed. Copy the message above to look into it.
pause
exit /b 1
