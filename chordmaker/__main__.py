import argparse
import threading
import webbrowser

import uvicorn

from .server import create_app, default_data


def main():
    parser = argparse.ArgumentParser(prog="chordmaker", description="Chord Maker")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, [url]).start()
    print(f"\n  Chord Maker está abierto en {url}\n  Cierra esta ventana para apagarlo.\n")
    uvicorn.run(create_app(default_data()), host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
