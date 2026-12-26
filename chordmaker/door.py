"""The way in for the other devices of the network. It can open and close while the app runs."""
import socket
import threading
from pathlib import Path

import uvicorn
from fastapi import FastAPI

from . import secure
from .network import lan_addresses


class Door:
    """Each device needs only one address, the https one, because without it browsers do not lend the microphone.
    The http one stays for the links people already have, and the app sends them to the other."""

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
                plain.append(socket.create_server((ip, self.port)))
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
            self.serve(plain)
        if state.secure or plain:
            scheme, port = ("https", self.port + 1) if state.secure else ("http", self.port)
            self.addresses = [f"{scheme}://{ip}:{port}" for ip in found]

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
