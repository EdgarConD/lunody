"""What the app tells the window that opens it on Windows (launcher/) or on a Mac (mac/), and what the window asks for.
Each message is a line of JSON, and each request a line of text. When the window goes, so does the app."""
import json
import os
from collections.abc import Callable
from pathlib import Path
from threading import Thread
from typing import TextIO

from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel

from . import place
from .door import Door
from .moving import Mover, destination, put_back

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


def find_songs(requests: TextIO, home: Path) -> Path | None:
    """The folder of the songs. If it is not there now, the window tells the person and may bring another one. Nothing if the window goes."""
    while not place.reachable(folder := place.library(home)) and folder != home:
        say(lost=str(folder), usual=str(home))
        asked = ""
        while not asked.startswith("songs use "):
            if not (asked := requests.readline()):
                return None
        chosen = Path(asked.strip().removeprefix("songs use "))
        if chosen == home:
            put_back(home)
            place.choose(None)
        elif place.reachable(chosen):
            found = destination(chosen)
            found.mkdir(exist_ok=True)
            place.choose(found)
    return folder


def say_songs(mover: Mover) -> None:
    say(**mover.state())


def take(mover: Mover, folder: Path) -> None:
    told = -1

    def tell(share: float) -> None:
        nonlocal told
        if (now := int(share * 100)) != told:
            told = now
            say(moving=now)
    try:
        mover.take(folder, tell)
        say_songs(mover)
    except Exception as problem:  # the songs are still where they were
        say(unmoved=str(problem) or repr(problem))


def obey(requests: TextIO, door: Door, mover: Mover) -> None:
    def clear() -> None:
        mover.clear()
        say_songs(mover)
    songs: dict[str, Callable[[str], None]] = {
        "songs look ": lambda folder: say(**mover.look(Path(folder))),
        "songs take ": lambda folder: take(mover, Path(folder)),
        "songs clear": lambda _: clear(),
    }
    for line in requests:
        line = line.rstrip("\r\n")
        if change := DEVICES.get(line):
            change(door)
            say_devices(door)
        for start, work in songs.items():
            if line.startswith(start):
                Thread(target=work, args=(line[len(start):],), daemon=True).start()  # so that the end of the window is noticed also in the middle of it
    os._exit(0)  # as when closing a terminal: a song being listened to does not hold it
