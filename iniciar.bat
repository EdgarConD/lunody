@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Chord Maker
if exist ".venv\listo" goto abrir

set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Falta Python. Instala la version 3.12 desde https://www.python.org/downloads/
  echo y marca "Add python.exe to PATH" durante la instalacion. Luego abre este archivo otra vez.
  pause
  exit /b 1
)
echo Preparando Chord Maker. Solo pasa la primera vez y necesita internet...
%PY% -m venv .venv || goto error
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -e . || goto error
echo listo> ".venv\listo"

:abrir
".venv\Scripts\python.exe" -m chordmaker
pause
exit /b 0

:error
echo.
echo No se pudo completar la instalacion. Copia el mensaje de arriba para revisarlo.
pause
exit /b 1
