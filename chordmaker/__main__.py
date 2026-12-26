import argparse
import threading
import webbrowser

import uvicorn

from . import NAME
from .network import lan_addresses
from .server import create_app, default_data


def main():
    parser = argparse.ArgumentParser(prog="chordmaker", description=NAME)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--lan", action="store_true", help="also open the app to phones and tablets on the same network")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, [url]).start()
    print(f"\n  {NAME} está abierto en {url}")
    if args.lan:
        print("\n  En el iPad, con el mismo wifi, abre en Safari:")
        for ip in lan_addresses() or ["(no se encontró ninguna red)"]:
            print(f"      http://{ip}:{args.port}")
        print("\n  Si Windows pregunta por el firewall, elige Permitir en redes privadas."
              "\n  Mientras esta ventana siga abierta, cualquiera en tu red puede ver y cambiar tus canciones.")
    print("\n  Cierra esta ventana para apagarlo.\n")
    uvicorn.run(create_app(default_data(), args.port, args.lan), host="0.0.0.0" if args.lan else "127.0.0.1",
                port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
