"""The way in for the other devices of the network. It can open and close while the app runs."""
import socket
import threading
from pathlib import Path

import uvicorn
from fastapi import FastAPI

from . import secure
from .network import lan_addresses


class Door:
    """Each device needs only one address, the http one. Browsers lend the microphone only by https, so the page goes there when someone wants to sing:
    the first time they warn that they do not know the certificate, and a phone that a company manages may not let its owner go on."""

    def __init__(self, app: FastAPI, data: Path, port: int):
        self.app, self.data, self.port = app, data, port
        self.addresses: list[str] = []  # the best one first. Empty while closed, and also without a network
        self.problem = ""  # why there is no https address
        self.running: list[tuple[uvicorn.Server, threading.Thread]] = []

    def open(self) -> None:
        self.close()
        found = lan_addresses()
        if not found:
            return
        plain, state = [], self.app.state
        for ip in found:
            try:
                plain.append((ip, socket.create_server((ip, self.port))))
            except OSError:  # a network that has just gone, for example
                pass
        try:
            cert, key = secure.certificate(self.data / "secure", found)
            safe = socket.create_server(("0.0.0.0", self.port + 1))
            state.secure = True
            self.serve([safe], ssl_certfile=cert, ssl_keyfile=key)
        except Exception as reason:  # the rest of the app does not need it
            state.secure, self.problem = False, str(reason)
        state.lan = True
        if plain:
            self.serve([one for _, one in plain])
            self.addresses = [f"http://{ip}:{self.port}" for ip, _ in plain]

    def serve(self, sockets: list[socket.socket], **how) -> None:
        server = uvicorn.Server(uvicorn.Config(self.app, log_level="warning", **how))
        thread = threading.Thread(target=server.run, kwargs={"sockets": sockets}, daemon=True)
        thread.start()
        self.running.append((server, thread))

    def close(self) -> None:
        self.app.state.lan = self.app.state.secure = False
        self.addresses, self.problem = [], ""
        for server, _ in self.running:
            server.should_exit = server.force_exit = True  # the other devices may be in the middle of a song
        for _, thread in self.running:
            thread.join(5)
        self.running.clear()
