import argparse
import socket
import threading
import webbrowser

import uvicorn

from . import NAME, secure
from .network import lan_addresses
from .server import create_app, default_data
from .translate import language, of_system, tr


def main():
    parser = argparse.ArgumentParser(prog="chordmaker", description=NAME)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--lan", action="store_true", help="also open the app to phones and tablets on the same network, by https on the next port as well")
    args = parser.parse_args()
    language.set(of_system())
    url = f"http://127.0.0.1:{args.port}"
    data, addresses = default_data(), lan_addresses() if args.lan else []
    door = None
    if addresses:
        try:
            keys = secure.certificate(data / "secure", addresses)
            door = socket.create_server(("0.0.0.0", args.port + 1))
        except Exception as reason:  # the rest of the app does not need it
            print("\n  " + tr("Sin conexión segura ({reason}). Lo demás funciona, menos el micrófono en otros dispositivos.", reason=reason))
    app = create_app(data, args.port, args.lan, door is not None)
    if door:
        both = uvicorn.Server(uvicorn.Config(app, log_level="warning", ssl_certfile=keys[0], ssl_keyfile=keys[1]))
        threading.Thread(target=both.run, kwargs={"sockets": [door]}, daemon=True).start()
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, [url]).start()
    print("\n  " + tr("{name} está abierto en {url}", name=NAME, url=url))
    if args.lan:
        print("\n  " + tr("En el iPad, con el mismo wifi, abre en Safari:"))
        for ip in addresses or [tr("(no se encontró ninguna red)")]:
            print(f"      http://{ip}:{args.port}")
        if door:
            print("\n  " + tr("Para cantar con el micrófono del iPad, usa esta otra. La primera vez Safari avisa que no la conoce:"))
            print("  " + tr("toca Mostrar detalles y luego visitar este sitio web."))
            for ip in addresses:
                print(f"      https://{ip}:{args.port + 1}")
        print("\n  " + tr("Si Windows pregunta por el firewall, elige Permitir en redes privadas."))
        print("  " + tr("Mientras esta ventana siga abierta, cualquiera en tu red puede ver y cambiar tus canciones."))
    print("\n  " + tr("Cierra esta ventana para apagarlo.") + "\n")
    uvicorn.run(app, host="0.0.0.0" if args.lan else "127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
