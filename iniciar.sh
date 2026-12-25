#!/bin/sh
# Chord Maker en Mac o Linux
set -e
cd "$(dirname "$0")"
if [ ! -f .venv/listo ]; then
  echo "Preparando Chord Maker. Solo pasa la primera vez y necesita internet..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --disable-pip-version-check -e .
  touch .venv/listo
fi
exec .venv/bin/python -m chordmaker "$@"
