import argparse
import socket
import threading
import webbrowser

import uvicorn

from . import NAME, secure
from .network import lan_addresses
from .server import create_app, default_data


def main():
    parser = argparse.ArgumentParser(prog="chordmaker", description=NAME)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--lan", action="store_true", help="also open the app to phones and tablets on the same network, by https on the next port as well")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    data, addresses = default_data(), lan_addresses() if args.lan else []
    door = None
    if addresses:
        try:
            keys = secure.certificate(data / "secure", addresses)
            door = socket.create_server(("0.0.0.0", args.port + 1))
        except Exception as reason:  # the rest of the app does not need it
            print(f"\n  Sin conexión segura ({reason}). Lo demás funciona, menos el micrófono en otros dispositivos.")
    app = create_app(data, args.port, args.lan, door is not None)
    if door:
        both = uvicorn.Server(uvicorn.Config(app, log_level="warning", ssl_certfile=keys[0], ssl_keyfile=keys[1]))
        threading.Thread(target=both.run, kwargs={"sockets": [door]}, daemon=True).start()
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, [url]).start()
    print(f"\n  {NAME} está abierto en {url}")
    if args.lan:
        print("\n  En el iPad, con el mismo wifi, abre en Safari:")
        for ip in addresses or ["(no se encontró ninguna red)"]:
            print(f"      http://{ip}:{args.port}")
        if door:
            print("\n  Para cantar con el micrófono del iPad, usa esta otra. La primera vez Safari avisa que no la conoce:"
                  "\n  toca Mostrar detalles y luego visitar este sitio web.")
            for ip in addresses:
                print(f"      https://{ip}:{args.port + 1}")
        print("\n  Si Windows pregunta por el firewall, elige Permitir en redes privadas."
              "\n  Mientras esta ventana siga abierta, cualquiera en tu red puede ver y cambiar tus canciones.")
    print("\n  Cierra esta ventana para apagarlo.\n")
    uvicorn.run(app, host="0.0.0.0" if args.lan else "127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
