"""Takes the songs to another folder, which can be one that a cloud service shares with other computers.

The songs are copied, compared and only then used from the new place. Where they were they stay: apart, if it was the usual place, so that nobody mistakes them for
the good ones, or as they are, if it was a folder that other computers may still use."""
import filecmp
import json
import secrets
import shutil
import time
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from threading import Lock

from . import NAME, place
from .memory import knows
from .store import HALF, LYRICS, SONG, Gone, Store, deleted, songs_in, swap

BEFORE = "before"  # in the folder of this computer, the songs as they were when they were taken elsewhere
SPARE = 2 ** 28  # bytes that stay free on the disk
UNSEEN = {".DS_Store", "desktop.ini", "Icon\r", ".localized"}  # what systems leave in folders that look empty
PROGRAM = Path(__file__).resolve().parents[1]


def destination(chosen: Path) -> Path:
    """The person can choose the whole folder of their cloud, so the songs go to one of their own inside it. On another computer, the same choice finds them."""
    if songs_in(chosen) or not {path.name for path in chosen.iterdir()} - UNSEEN:
        return chosen
    return chosen / NAME


def files_of(song: Path) -> list[Path]:
    """What has to be copied of a song. The chart goes last, because without it nothing else counts."""
    out = [path for path in song.rglob("*") if path.is_file() and path.suffix != ".tmp" and path.name not in (HALF, "band.flac") and not path.name.startswith("draft-")]
    return sorted(out, key=lambda path: path == song / SONG)


def weight(folder: Path) -> int:
    return sum(path.stat().st_size for path in folder.rglob("*") if path.is_file()) if folder.is_dir() else 0


def moves(home: Path) -> list[Path]:
    """What was set apart each time that the songs were taken elsewhere, the last time first."""
    return sorted((path for path in (home / BEFORE).glob("*") if path.name.isdecimal()), key=lambda path: int(path.name), reverse=True)


def put_back(home: Path) -> None:
    """The person goes back to the usual place while the chosen folder cannot be reached, so what can be used is what stayed behind."""
    for apart in moves(home):
        for song in songs_in(apart):
            if not (home / song.name).exists():
                with suppress(OSError):
                    song.rename(home / song.name)


def same(one: Path, other: Path) -> bool:
    if not other.is_file() or (size := one.stat().st_size) != other.stat().st_size:
        return False
    # The big ones are recordings, which never change. Reading them all again would make the person wait.
    return size > 2 ** 20 and abs(one.stat().st_mtime - other.stat().st_mtime) < 2 or filecmp.cmp(one, other, shallow=False)


def read(path: Path) -> dict | None:
    """Nothing also if it is damaged."""
    try:
        return json.loads(path.read_text("utf-8")) if path.is_file() else None
    except ValueError:
        return None


class Mover:
    def __init__(self, store: Store, writing: Lock, busy: Callable[[], bool]):
        self.store, self.writing, self.busy = store, writing, busy
        self.moving = Lock()

    def state(self) -> dict:
        """Where the songs are and where they usually would be, how many there are, and the bytes of the copy that stayed behind."""
        store = self.store
        return {"folder": str(store.root), "usual": str(store.home), "fixed": place.fixed(), "songs": len(songs_in(store.root)), "before": sum(map(weight, self.spare()))}

    def look(self, chosen: Path) -> dict:
        """What would happen with that folder. `problem` is one word for the window, which has the texts."""
        out = {"look": str(chosen), "songs": 0, "bytes": 0, "there": 0, "problem": ""}
        store = self.store
        try:
            if chosen != store.home:
                chosen = destination(chosen)
            out["look"] = str(chosen)
            whole, home, root = chosen.resolve(), store.home.resolve(), store.root.resolve()
            if whole == root:
                return {**out, "problem": "same"}
            if whole != home and any(place in (whole, *whole.parents) for place in (home, root, PROGRAM)):
                return {**out, "problem": "inside"}
            parent = chosen if chosen.is_dir() else chosen.parent
            probe = parent / f"lunody-{secrets.token_hex(4)}.tmp"
            probe.touch()
            probe.unlink()
            songs = store.folders()
            size = sum(path.stat().st_size for song in songs for path in files_of(song))
            out.update(songs=len(songs), bytes=size, there=len(songs_in(chosen)))
            if shutil.disk_usage(parent).free < size + SPARE:
                out["problem"] = "space"
        except OSError:
            out["problem"] = "closed"
        return out

    def take(self, folder: Path, tell: Callable[[float], None]) -> None:
        """Copies the songs there while the app goes on, and at the end uses them from there. If it is cut halfway, nothing has changed and the next time it goes on."""
        with self.moving:
            store = self.store
            there = Store(folder, store.home)
            songs = store.folders()
            known = {song.name for song in songs_in(folder)}
            total = sum(path.stat().st_size for song in songs for path in files_of(song))
            done = 0

            def copied(size: int) -> None:
                nonlocal done
                done += size
                tell(min(done / total, 1) if total else 1)
            for song in songs:
                self.bring(song, there, copied)
            while True:
                with self.writing, store.lock:  # what was corrected or added meanwhile, while nobody can change anything else
                    if not self.busy():
                        for song in store.folders():
                            self.bring(song, there, lambda size: None)
                        for song in songs:
                            if song.name not in known and (not song.exists() or deleted(song)):  # a chart that is only missing may be in the copy alone
                                with suppress(Gone):
                                    there.delete(song.name)
                        before = store.root
                        place.choose(None if folder == store.home else folder)
                        store.root = folder
                        store.seen.clear()
                        break
                time.sleep(0.5)  # a song is being listened to. It is saved in the folder where it began
            if before == store.home:
                self.set_apart()

    def bring(self, song: Path, there: Store, copied: Callable[[int], None]) -> None:
        """Copies a song, unless the other folder already has it with later corrections. If each has its own, both are kept."""
        target = there.folder(song.name)
        skip = set()
        for name in (SONG, LYRICS):
            mine, theirs = read(song / name), read(target / name)
            if theirs is None or mine and knows(mine, theirs):
                continue
            if mine and not knows(theirs, mine):
                there.cross(song.name, name, theirs, mine)
            skip.add(name)
        if SONG not in skip and not (target / SONG).is_file():
            there.begin(song.name)
        for path in files_of(song):
            size, copy = path.stat().st_size, target / path.relative_to(song)
            # With the chart of the other folder stays everything that goes with it. The versions set aside are of both.
            wanted = path.parent != song or path.name not in skip and (SONG not in skip or path.name == LYRICS)
            if wanted and not same(path, copy):
                copy.parent.mkdir(parents=True, exist_ok=True)
                draft = copy.with_name(copy.name + ".tmp")
                shutil.copy2(path, draft)
                if not filecmp.cmp(path, draft, shallow=False):
                    raise OSError(f"{copy}: the copy is not like the original")
                swap(draft, copy)
            copied(size)
        (target / HALF).unlink(missing_ok=True)

    def set_apart(self) -> None:
        """The songs that stayed in the usual place and are already in the chosen one. Windows does not let go of a folder with a file that is open, so this is done again when the app opens."""
        store = self.store
        if store.root == store.home:
            return
        apart = store.home / BEFORE / str(round(time.time()))
        for song in songs_in(store.home):
            if (store.root / song.name / SONG).is_file():
                with suppress(OSError):
                    apart.mkdir(parents=True, exist_ok=True)
                    song.rename(apart / song.name)

    def spare(self) -> list[Path]:
        """The copies that stayed behind of songs that are where they should. Of any other, that copy may be the only one that can be opened now."""
        return [song for apart in moves(self.store.home) for song in songs_in(apart) if (self.store.root / song.name / SONG).is_file()]

    def clear(self) -> None:
        """Deletes the copy that stayed behind, when the person says so."""
        for song in self.spare():
            shutil.rmtree(song, ignore_errors=True)
        for apart in moves(self.store.home):
            with suppress(OSError):  # it still has something
                apart.rmdir()
