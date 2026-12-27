import argparse
import socket
import sys
import threading
import webbrowser
from pathlib import Path
from typing import TextIO

import uvicorn

from . import NAME, analysis, place, trouble, window
from .door import Door
from .moving import Mover
from .server import create_app
from .translate import language, of_system, tr


def main():
    parser = argparse.ArgumentParser(prog="chordmaker", description=NAME)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--lan", action="store_true", help="also open the app to phones and tablets on the same network, and by https on the next port, for their microphone")
    parser.add_argument("--window", action="store_true", help="the program that opens the app on Windows or on a Mac uses this to talk to it")
    parser.add_argument("--songs", type=Path, metavar="FOLDER", help="from now on keep the songs in this folder, which can be one of iCloud, Google Drive or OneDrive. The ones there are now are copied to it")
    args = parser.parse_args()
    language.set(of_system())
    url = f"http://127.0.0.1:{args.port}"
    requests = window.own_input() if args.window else None
    if taken(args.port):
        if args.window:
            return window.say(taken=url)
        sys.exit("\n  " + tr("El puerto {port} está ocupado. Quizá {name} ya está abierto: {url}", port=args.port, name=NAME, url=url) + "\n")
    try:
        run(args, url, requests)
    except OSError as problem:
        if not (why := trouble.reason(problem)):
            raise
        if args.window:
            window.say(failed=why)
        sys.exit(f"\n  {why}\n  {problem}\n")


def run(args: argparse.Namespace, url: str, requests: TextIO | None) -> None:
    home = place.home()
    data = window.find_songs(requests, home) if args.window else place.library(home)
    if not data:
        return
    if data != home and not place.reachable(data):
        sys.exit("\n  " + tr("No se encuentra la carpeta de tus canciones: {folder}. Comprueba que el disco esté conectado o que el programa de tu nube esté abierto.", folder=data) + "\n")
    app = create_app(data, args.port, home=home)
    mover = app.state.mover
    if args.songs:
        move(mover, args.songs.expanduser().absolute())
    mover.set_apart()
    door = Door(app, home, args.port)
    here = socket.create_server(("127.0.0.1", args.port))
    if args.lan:
        door.open()
    if args.window:
        window.say(url=url)
        window.say_devices(door)
        window.say_songs(mover)
        threading.Thread(target=window.obey, args=(requests, door, mover), daemon=True).start()
    else:
        greet(url, door if args.lan else None)
    if not args.no_browser:
        webbrowser.open(url)
    threading.Thread(target=analysis.get_ready, daemon=True).start()
    uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[here])


def move(mover: Mover, folder: Path) -> None:
    """Without a window, whoever writes the folder has already decided."""
    found = mover.look(folder)
    if found["problem"] and found["problem"] != "same":
        sys.exit("\n  " + tr({
            "inside": "Esa carpeta es de Harmoscope o está dentro de la de tus canciones. Elige otra: {folder}",
            "space": "No hay espacio para copiar tus canciones en {folder}",
        }.get(found["problem"], "No se puede escribir en esa carpeta: {folder}"), folder=found["look"]) + "\n")
    if not found["problem"]:
        mover.take(Path(found["look"]), lambda share: None)
    print("\n  " + tr("Tus canciones están en {folder}", folder=found["look"]))


def taken(port: int) -> bool:
    """Whether something answers there. Windows can lend the same port twice, so asking for it is not enough."""
    with socket.socket() as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def greet(url: str, door: Door | None) -> None:
    print("\n  " + tr("{name} está abierto en {url}", name=NAME, url=url))
    if door:
        if door.addresses:
            print("\n  " + tr("En el iPad u otro dispositivo, con el mismo wifi, abre:"))
            print(f"      {door.addresses[0]}")
        else:
            print("\n  " + tr("No se encontró ninguna red para abrirlo en otros dispositivos."))
        if door.addresses[1:]:
            print("  " + tr("Si no abre, prueba con:") + " " + "  ".join(door.addresses[1:]))
        if door.problem:
            print("\n  " + tr("Sin conexión segura ({reason}). Lo demás funciona, menos el micrófono en otros dispositivos.", reason=door.problem))
        print("\n  " + tr("Mientras esta ventana siga abierta, cualquiera en tu red puede ver y cambiar tus canciones."))
    print("\n  " + tr("Cierra esta ventana para apagarlo.") + "\n")


if __name__ == "__main__":
    main()
