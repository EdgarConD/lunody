"""What the app tells the window that opens it on Windows (launcher/) or on a Mac (mac/), and what the window asks for.
Each message is a line of JSON, and each request a line of text. When the window goes, so does the app."""
import json
import os
from typing import TextIO

from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel

from .door import Door

DEVICES = {"devices on": Door.open, "devices off": Door.close}


def own_input() -> TextIO:
    """The requests of the window, taken away from the programs the app starts: on Windows ffmpeg would stay waiting for the same line."""
    requests = os.dup(0)
    nothing = os.open(os.devnull, os.O_RDONLY)
    os.dup2(nothing, 0)
    os.close(nothing)
    return open(requests, encoding="utf-8")


def say(**message) -> None:
    print(json.dumps(message), flush=True)


def say_devices(door: Door) -> None:
    """The address for the other devices and its QR code, one text for each row of squares."""
    address = door.addresses[0] if door.addresses else None
    say(devices=door.app.state.lan, address=address, others=door.addresses[1:], qr=squares(address) if address else [], problem=door.problem)


def squares(text: str) -> list[str]:
    code = QRCode(None, QRErrorCorrectLevel.M)
    code.addData(text)
    code.make()
    size = code.getModuleCount()
    return ["".join("1" if code.isDark(row, column) else "0" for column in range(size)) for row in range(size)]


def obey(requests: TextIO, door: Door) -> None:
    for line in requests:
        if change := DEVICES.get(line.strip()):
            change(door)
            say_devices(door)
    os._exit(0)  # as when closing a terminal: a song being listened to does not hold it
