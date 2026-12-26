import argparse
import socket
import sys
import threading
import webbrowser

import uvicorn

from . import NAME, window
from .door import Door
from .server import create_app, default_data
from .translate import language, of_system, tr


def main():
    parser = argparse.ArgumentParser(prog="chordmaker", description=NAME)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--lan", action="store_true", help="also open the app to phones and tablets on the same network, by https on the next port")
    parser.add_argument("--window", action="store_true", help="the program that opens the app on Windows uses this to talk to it")
    args = parser.parse_args()
    language.set(of_system())
    url = f"http://127.0.0.1:{args.port}"
    requests = window.own_input() if args.window else None
    if taken(args.port):
        if args.window:
            return window.say(taken=url)
        sys.exit("\n  " + tr("El puerto {port} está ocupado. Quizá {name} ya está abierto: {url}", port=args.port, name=NAME, url=url) + "\n")
    data = default_data()
    app = create_app(data, args.port)
    door = Door(app, data, args.port)
    here = socket.create_server(("127.0.0.1", args.port))
    if args.lan:
        door.open()
    if args.window:
        window.say(url=url)
        window.say_devices(door)
        threading.Thread(target=window.obey, args=(requests, door), daemon=True).start()
    else:
        greet(url, door if args.lan else None)
    if not args.no_browser:
        webbrowser.open(url)
    uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[here])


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
        elif door.addresses:
            print("\n  " + tr("La primera vez Safari avisa que no conoce la página: toca Mostrar detalles y luego visitar este sitio web."))
        print("\n  " + tr("Mientras esta ventana siga abierta, cualquiera en tu red puede ver y cambiar tus canciones."))
    print("\n  " + tr("Cierra esta ventana para apagarlo.") + "\n")


if __name__ == "__main__":
    main()
