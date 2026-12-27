#!/bin/sh
# Harmoscope en Mac o Linux
set -e
cd "$(dirname "$0")"

# onnxruntime tarda en llegar a cada Python nuevo: hoy, hasta el 3.14, y hasta el 3.13 en Macs con Intel o con macOS 13.
fits='import platform, sys
old_mac = sys.platform == "darwin" and (platform.machine() == "x86_64" or int(platform.mac_ver()[0].split(".")[0]) < 14)
sys.exit(not (3, 10) <= sys.version_info[:2] <= ((3, 13) if old_mac else (3, 14)))'
find_python() {
  for name in python3 python3.13 python3.14 python3.12 python3.11 python3.10; do
    path=$(command -v "$name") || continue
    # Preguntarle al de Apple puede abrir una ventana para instalar otras cosas.
    if [ "$(uname)" = Darwin ] && [ "$path" = /usr/bin/python3 ]; then continue; fi
    if "$path" -c "$fits" 2>/dev/null; then echo "$path"; return; fi
  done
  return 1
}

needs=$(sed -n '/^dependencies = \[/,/^\]/p' pyproject.toml | cksum)
if [ ! -f .venv/listo ]; then
  if ! python=$(find_python); then
    echo "Falta Python 3.13. Instálalo desde https://www.python.org/downloads/ , abre otra terminal y vuelve a intentarlo."
    echo "Python 3.13 is missing. Install it from https://www.python.org/downloads/ , open a new terminal and try again."
    exit 1
  fi
  echo "Preparando Harmoscope. Solo pasa la primera vez y necesita internet..."
  echo "Getting Harmoscope ready. This only happens the first time and needs internet..."
  "$python" -m venv --clear .venv  # lo que dejó un intento a medias no sirve
  .venv/bin/python -m pip install --disable-pip-version-check -e .
  echo "$needs" > .venv/listo
elif [ "$(cat .venv/listo)" != "$needs" ]; then
  echo "Esta versión necesita revisar sus paquetes..."
  echo "This version needs to check its packages..."
  # Sin internet, lo que ya había puede bastar.
  if .venv/bin/python -m pip install --disable-pip-version-check -q -e .; then echo "$needs" > .venv/listo; fi
fi
exec .venv/bin/python -m chordmaker "$@"
