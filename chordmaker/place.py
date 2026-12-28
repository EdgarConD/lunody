"""Where the songs of the person are, and what the app keeps for them on this computer."""
import os
import sys
from pathlib import Path

from . import NAME

CHOICE = "library.txt"  # in the own folder: the one the person chose for the songs. launcher/App.cs reads it too


def fixed() -> bool:
    """Whether who started the app already said where everything goes."""
    return bool(os.environ.get("CHORD_MAKER_DATA"))


def home() -> Path:
    """What belongs to this computer, as the models and what it last wrote of each song. The songs are here too, until the person chooses another folder."""
    if fixed():
        return Path(os.environ["CHORD_MAKER_DATA"])
    return own_folder() / "library"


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
    return shared / (NAME if sys.platform in ("win32", "darwin") else NAME.lower())
