#!/bin/sh
# Harmoscope en Mac o Linux
set -e
cd "$(dirname "$0")"
needs=$(sed -n '/^dependencies = \[/,/^\]/p' pyproject.toml | cksum)
if [ ! -f .venv/listo ]; then
  echo "Preparando Harmoscope. Solo pasa la primera vez y necesita internet..."
  echo "Getting Harmoscope ready. This only happens the first time and needs internet..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --disable-pip-version-check -e .
  echo "$needs" > .venv/listo
elif [ "$(cat .venv/listo)" != "$needs" ]; then
  echo "Esta versión necesita revisar sus paquetes..."
  echo "This version needs to check its packages..."
  # Sin internet, lo que ya había puede bastar.
  if .venv/bin/python -m pip install --disable-pip-version-check -q -e .; then echo "$needs" > .venv/listo; fi
fi
exec .venv/bin/python -m chordmaker "$@"
