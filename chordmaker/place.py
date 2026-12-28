"""Where the songs of the person are, and what the app keeps for them on this computer."""
import os
import sys
from contextlib import suppress
from functools import cache
from pathlib import Path

from . import BEFORE, NAME
from .weights import FOLDERS


CHOICE = "library.txt"  # in the own folder: the one the person chose for the songs. launcher/App.cs reads it too


def fixed() -> bool:
    """Whether who started the app already said where everything goes."""
    return bool(os.environ.get("CHORD_MAKER_DATA"))


def home() -> Path:
    """What belongs to this computer, as the models and what it last wrote of each song. The songs are here too, until the person chooses another folder."""
    if fixed():
        return Path(os.environ["CHORD_MAKER_DATA"])
    now = own_folder() / "library"
    now = brought(now.parent.with_name(named(BEFORE)) / "library", now)  # if an older copy of the app was opened after its folder changed its name
    return brought(Path.home() / "Chord Maker", now)


def library(home: Path) -> Path:
    if fixed():
        return home
    try:
        chosen = (own_folder() / CHOICE).read_text("utf-8").strip()
    except OSError:
        chosen = ""
    return Path(chosen) if chosen else home


def choose(folder: Path | None) -> None:
    """From now on the songs are there, or in the usual place again."""
    kept = own_folder() / CHOICE
    if not folder:
        kept.unlink(missing_ok=True)
        return
    kept.parent.mkdir(parents=True, exist_ok=True)
    draft = kept.with_suffix(".tmp")
    draft.write_text(str(folder), "utf-8")
    draft.replace(kept)


def reachable(folder: Path) -> bool:
    """Not while the disk is not connected or the program of the cloud service is closed. An empty library in its place would look as if the songs were lost."""
    try:
        next(folder.iterdir(), None)
        return True
    except OSError:
        return False


def own_folder() -> Path:
    """The one each system gives to a program, for what should not follow the person to other computers: the songs take too much room."""
    if sys.platform == "win32":
        shared = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        shared = Path.home() / "Library" / "Application Support"
    else:
        shared = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return renamed(shared / named(BEFORE), shared / named(NAME))


def named(app: str) -> str:
    return app if sys.platform in ("win32", "darwin") else app.lower()


@cache  # so that all the app uses the same one while it is open, even if later the other could be used
def renamed(old: Path, new: Path) -> Path:
    """The app had another name, and its folder too. It changes whole, or the old one is used until the next time. launcher/Settings.cs does the same."""
    if new.exists() or not old.is_dir():
        return new
    try:
        old.rename(new)
    except OSError:
        return old
    return new


def brought(old: Path, new: Path) -> Path:
    """Until version 0.41 the songs were in `old`. They move whole, in one step, or stay there until the next time:
    another program may have one open, or the two folders may be on different disks. A folder of the person with the same name is not touched."""
    songs = [path.parent for path in old.glob("*/song.json")]
    if not songs and not any((old / "models" / name).is_dir() for name in FOLDERS):
        return new
    if new.exists():  # an older copy of the app was opened after the move, and these were added there
        for song in songs:
            if not (new / song.name).exists():
                with suppress(OSError):
                    song.rename(new / song.name)
        return new
    try:
        new.parent.mkdir(parents=True, exist_ok=True)
        old.rename(new)
    except OSError:
        return old
    return new
