"""Where the songs of the person are on this computer, with everything the app keeps for them."""
import os
import sys
from pathlib import Path

from . import NAME


def library() -> Path:
    if chosen := os.environ.get("CHORD_MAKER_DATA"):
        return Path(chosen)
    return brought(Path.home() / "Chord Maker", own_folder() / "library")


def own_folder() -> Path:
    """The one each system gives to a program, for what should not follow the person to other computers: the songs take too much room."""
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / NAME
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / NAME.lower()


def brought(old: Path, new: Path) -> Path:
    """Until version 0.41 the songs were in `old`. They move whole, in one step, or stay there until the next time:
    another program may have one open, or the two folders may be on different disks."""
    if new.exists() or not old.is_dir():
        return new
    try:
        new.parent.mkdir(parents=True, exist_ok=True)
        old.rename(new)
    except OSError:
        return old
    return new
