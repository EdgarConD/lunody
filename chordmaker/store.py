"""The saved songs, one folder each."""
from __future__ import annotations  # inside Store, `list` is also the name of a method

import json
import os
import re
import shutil
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from pathlib import Path
from threading import RLock

from .harmony import detect_keys
from .memory import Memory, alike, knows
from .transpose import moved
from .translate import tr

SONG, LYRICS = "song.json", "lyrics.json"  # what a person can correct
HEARD = "heard.npz"  # how well every chord fits every beat, to offer other options
CROSSED = "crossed"  # in a version that was set aside because two computers corrected the song without knowing of each other
WORDS = "words"  # in a version of which only the lyrics count, because they were written again and the chords stayed
HALF = "half"  # in the folder of a song that is not whole: one that is being added or that was deleted. It counts only without a song.json
ADDING = "adding "  # inside that file while it is being added, before the name of the computer
STALE = 24 * 3600  # seconds after which nobody is working on it any more


class Gone(KeyError):
    """A song that is not here, or not any more. The page is told so, which any other KeyError would be a wrong reason for."""


class Away(Exception):
    """A cloud service has not brought this file, or the folder of the songs is not there now. Its message is for the person."""


def away(path: Path) -> bool:
    """Whether the cloud service left only the name of the file here. Reading it brings it."""
    try:
        found = path.stat()
    except OSError:
        return False
    # On Windows, any of offline, recall on open and recall on data access. On a Mac, dataless.
    return bool(found.st_file_attributes & 0x441000 if sys.platform == "win32" else getattr(found, "st_flags", 0) & 0x40000000)


def upgrade(song: dict) -> dict:
    """Some songs were saved with a single key."""
    if "key" in song:
        key = song.pop("key")
        found = detect_keys(song["chords"], len(song["beats"]))
        # A key the person chose themselves is worth more than the detected ones.
        same = (found[0]["tonic"], found[0]["mode"]) == (key["tonic"], key["mode"])
        song["keys"] = found if same else [{"beat": 0, **key}]
    return song


def swap(draft: Path, path: Path) -> None:
    """Replaced in one step, so a crash never leaves half a file. Windows refuses while another request reads the old one."""
    for wait in (0.05, 0.1, 0.2, 0.4, 0.8, None):
        try:
            draft.replace(path)
            return
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def write(draft: Path, song: dict) -> None:
    """All of it on the disk before it takes the place of another: a power cut could otherwise leave the new name with nothing inside."""
    with draft.open("w", encoding="utf-8") as out:
        out.write(json.dumps(song, ensure_ascii=False))
        out.flush()
        os.fsync(out.fileno())


def is_name(text: str) -> bool:
    """Whether a folder can be the one of a song. A cloud service can leave others beside, with a number or the name of a computer behind."""
    return bool(re.fullmatch(r"[0-9a-f]{12}", text))


def songs_in(folder: Path) -> list[Path]:
    return [path.parent for path in folder.glob(f"*/{SONG}") if is_name(path.parent.name)]


def corrected(song: dict) -> int | None:
    """How many chords a person wrote or took out. Not known if the song did not keep the detected ones."""
    if "detected" not in song:
        return None
    now, before = ({(c["beat"], c["root"], c["quality"], c["bass"]) for c in chart["chords"]} for chart in (song, song["detected"]))
    return len(now - before) or len(before - now)


def shape(song: dict, steps: int = 16) -> list[int | None]:
    """The harmony at a glance: semitones from the first key to the root of the chord, at regular steps through the song."""
    tonic, chords, total = song["keys"][0]["tonic"], song["chords"], len(song["beats"])
    out, here = [], 0
    for step in range(steps):
        while here + 1 < len(chords) and chords[here + 1]["beat"] <= step * total / steps:
            here += 1
        root = chords[here]["root"] if chords else None
        out.append(None if root is None else (root - tonic) % 12)
    return out


def sweep(folder: Path) -> None:
    """Deletes what it can of a song that is no more. The mark goes last, so that what stays is found the next time."""
    for path in folder.iterdir():
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        elif path.name != HALF:
            with suppress(OSError):
                path.unlink()
    if [path.name for path in folder.iterdir()] == [HALF]:
        shutil.rmtree(folder, ignore_errors=True)


def deleted(folder: Path) -> bool:
    """Whether somebody deleted this song: its chart is then inside the mark."""
    try:
        with (folder / HALF).open("rb") as file:
            return file.read(1) == b"{"
    except FileNotFoundError:
        return False


def usable(path: Path) -> bool:
    """Whether a file is there and is whole. A power cut can leave one empty."""
    try:
        json.loads(path.read_text("utf-8"))
        return True
    except (FileNotFoundError, ValueError):
        return False


def strays(folder: Path, name: str) -> list[Path]:
    """The copies of a file that a cloud service leaves beside it, as "song 2.json" or "song(1).json"."""
    return list(folder.glob(f"{Path(name).stem}?*.json"))


class Store:
    """`root` has the songs and can be a folder that other computers share. `home` is only of this one."""

    def __init__(self, root: Path, home: Path | None = None):
        self.root, self.home = root, home or root
        for folder in (self.root, self.home):
            folder.mkdir(parents=True, exist_ok=True)
        self.memory = Memory(self.home)
        self.lock = RLock()
        self.seen: dict[tuple[str, str], tuple[tuple, int]] = {}  # the version of each file that was last read or written, and its number for the open pages
        for mark in root.glob(f"*/{HALF}"):  # the app was closed while it added a song, or another program had a file of a deleted one
            with suppress(OSError):
                if not (mark.parent / SONG).exists() and time.time() - mark.stat().st_mtime > STALE and self._ours(mark) and not self._was_whole(mark):
                    sweep(mark.parent)

    def _ours(self, mark: Path) -> bool:
        """Another computer may have finished adding that song, and the news be on their way. Deleting it here would delete it there."""
        with mark.open("rb") as file:
            said = file.read(100).decode("utf-8", "replace")
        return not said.startswith(ADDING) or said == ADDING + self.memory.hand

    def _was_whole(self, mark: Path) -> bool:
        """The cloud service can bring the mark back after the song was added, and take the chart away. Only if somebody deleted the song is there nothing to mend."""
        folder = mark.parent
        return not deleted(folder) and bool(self.memory.last(folder.name, SONG) or strays(folder, SONG))

    def folder(self, song_id: str) -> Path:
        if not is_name(song_id):
            raise Gone(song_id)
        return self.root / song_id

    def check(self) -> None:
        if not self.root.is_dir():
            raise Away(tr("No se encuentra la carpeta de tus canciones: {folder}. Comprueba que el disco esté conectado o que el programa de tu nube esté abierto.", folder=self.root))

    def begin(self, song_id: str) -> Path:
        """The folder of a song that is being added."""
        self.check()
        folder = self.folder(song_id)
        folder.mkdir(exist_ok=True)
        try:
            (folder / HALF).write_text(ADDING + self.memory.hand, "utf-8")
        except OSError:  # the disk is full, for example
            shutil.rmtree(folder, ignore_errors=True)
            raise
        return folder

    def recording(self, song: dict) -> Path:
        """The recording of a song, on this computer. The rest of the app can then read it at any time."""
        path = self.folder(song["id"]) / song["media"]
        if not path.is_file():
            self.check()
            raise Away(tr("La grabación de esta canción todavía no llega a esta computadora. Espera a que tu nube termine de sincronizar."))
        if away(path):
            try:
                with path.open("rb") as file:
                    while file.read(1 << 20):
                        pass
            except OSError as problem:
                raise Away(tr("Esta canción está en la nube y no se pudo descargar. Comprueba tu conexión a internet.")) from problem
        return path

    def beside(self, song_id: str, name: str) -> Path:
        """For what can be made again and takes a lot of room: it stays on this computer when the songs are in a shared folder."""
        if self.root == self.home:
            return self.folder(song_id) / name
        folder = self.home / "bands" / song_id
        folder.mkdir(parents=True, exist_ok=True)
        return folder / name

    # What a person can correct is read and written here, to notice what other computers do with it.

    def _met(self, song_id: str, name: str, read: Callable[[], dict]) -> dict:
        """A file as it is now. The pages go by `revision` to know if what they have is old. The number in the file is not enough for that: two computers can reach the same one."""
        found = read()
        with self.lock:
            last = self.seen.get((song_id, name))
            if last and last[0] == (found.get("hands"), found.get("saved")):
                return {**found, "revision": last[1]}
            found = read()  # the first time it may have come from the network, and another request saved meanwhile
            number, mine = found.get("revision", 0), self.memory.last(song_id, name)
            newest = last[0] == (mine["hands"], mine["saved"]) if last and mine else self.root != self.home  # in the usual folder, an older one is a copy that the person went back to
            if mine and newest and found.get("hands") and found["hands"] != mine["hands"] and knows(mine, found):
                self._put(song_id, name, mine)  # the cloud service went back to an older one that this computer had already corrected
                found, number = mine, mine.get("revision", 0)
            mark = (found.get("hands"), found.get("saved"))
            if last:
                if last[0] != mark:
                    number = max(number, last[1]) + 1
                else:
                    number = last[1]
            elif mine and (mine["hands"], mine["saved"]) != mark:
                number = max(number, mine.get("revision", 0)) + 1
            self.seen[song_id, name] = mark, number
            try:
                self._look_for_lost(song_id, name, found, mine)
            except OSError as problem:  # it is tried again the next time the app opens
                print(f"{song_id}: {problem!r}", file=sys.stderr)
            return {**found, "revision": number}

    def _look_for_lost(self, song_id: str, name: str, found: dict, mine: dict | None) -> None:
        """Sets aside the versions that the one in the folder did not count with: the last of this computer, and the ones that the cloud service left beside with another name."""
        if mine and not knows(found, mine):
            self.cross(song_id, name, found, mine)
            self.memory.let_go(song_id, name)
        for stray in strays(self.folder(song_id), name):
            try:
                other = json.loads(stray.read_text("utf-8"))
            except ValueError:
                continue
            if name == SONG and other.get("id") != song_id:
                continue
            if not knows(found, other):
                self.cross(song_id, name, found, other)
            stray.unlink()

    def _put(self, song_id: str, name: str, document: dict) -> None:
        path = self.folder(song_id) / name
        draft = path.with_suffix(".tmp")
        write(draft, document)
        swap(draft, path)

    def _open(self, song_id: str, name: str) -> dict:
        path = self.folder(song_id) / name

        def read() -> dict:
            return json.loads(path.read_text("utf-8"))
        try:
            return self._met(song_id, name, read)
        except (FileNotFoundError, ValueError):  # gone at that very moment, or damaged
            if not self._mend(song_id, name, usable):
                raise
            return self._met(song_id, name, read)

    def _mend(self, song_id: str, name: str, fine: Callable[[Path], bool] = Path.is_file) -> bool:
        """Whether the file is there, once it was put back if it could be. When a file is saved often, iCloud for Windows can leave it only with other names, as "song 2.json", or with none.
        The last version is in one of those or in what this computer remembers."""
        folder = self.folder(song_id)
        if fine(folder / name):
            return True
        with self.lock:
            if fine(folder / name):
                return True
            if not folder.is_dir() or deleted(folder):
                return False
            mine = self.memory.last(song_id, name)
            found = [mine] if mine else []
            for stray in strays(folder, name):
                with suppress(OSError, ValueError):
                    other = json.loads(stray.read_text("utf-8"))
                    if name != SONG or other.get("id") == song_id:
                        found.append(other)
            if not found:
                return False
            last = max(found, key=lambda one: one.get("saved") or 0)
            if name == SONG and not (folder / last.get("media", "")).is_file():  # another computer is deleting it, or it has not come whole
                return False
            self._put(song_id, name, last)
            try:
                self._look_for_lost(song_id, name, last, mine)
            except OSError as problem:
                print(f"{song_id}: {problem!r}", file=sys.stderr)
            return True

    def cross(self, song_id: str, name: str, found: dict, other: dict) -> None:
        """Keeps among the earlier versions one that somebody corrected without having seen the one that stays."""
        if alike(found, other):
            return
        folder = self.folder(song_id)
        # By the moment when it was written, so that two computers that find it do not keep it twice.
        place = self._aside(song_id) / str(other.get("saved") or round(time.time() * 1000))
        if (place / SONG).is_file():
            return
        place.mkdir(parents=True, exist_ok=True)
        song = other
        if name == LYRICS:
            song = json.loads((folder / SONG).read_text("utf-8"))
            write(place / LYRICS, other)
        if song.get("detected") == found.get("detected", song.get("detected")) and (folder / HEARD).is_file():
            shutil.copyfile(folder / HEARD, place / HEARD)
        (place / CROSSED).touch()
        draft = place / "song.tmp"
        write(draft, song)
        swap(draft, place / SONG)

    def _keep(self, song_id: str, name: str, document: dict) -> None:
        with self.lock:
            path = self.folder(song_id) / name
            if (song_id, name) not in self.seen and path.is_file():
                with suppress(ValueError):  # damaged, and with no other copy
                    self._open(song_id, name)
            (hands, _), _ = self.seen.get((song_id, name), ((None, None), 0))
            document = self.memory.signed(song_id, document, hands or {})
            self._put(song_id, name, document)
            self.seen[song_id, name] = (document["hands"], document["saved"]), document.get("revision", 0)
            self.memory.keep(song_id, name, document)

    def load(self, song_id: str) -> dict:
        if not self._mend(song_id, SONG):
            self.check()
            raise Gone(song_id)
        try:
            return upgrade(self._open(song_id, SONG))
        except FileNotFoundError:
            raise Gone(song_id) from None  # deleted meanwhile
        except OSError as problem:
            raise Away(tr("Esta canción está en la nube y no se pudo descargar. Comprueba tu conexión a internet.")) from problem

    def save(self, song: dict) -> None:
        self._keep(song["id"], SONG, song)

    def lyrics(self, song_id: str) -> dict:
        """Nothing if nobody asked for them yet."""
        try:
            self._mend(song_id, LYRICS)
            return self._open(song_id, LYRICS)
        except (OSError, ValueError):
            return {}

    def save_lyrics(self, song_id: str, lyrics: dict) -> None:
        self._keep(song_id, LYRICS, lyrics)

    def folders(self) -> list[Path]:
        """The ones of the songs, once the charts that a cloud service took away are back."""
        return [folder for folder in self.root.iterdir() if is_name(folder.name) and self._mend(folder.name, SONG)] if self.root.is_dir() else []

    def list(self) -> list[dict]:
        self.check()

        def one(folder: Path) -> dict | None:
            try:
                return self._told(self.load(folder.name))
            except Gone:
                return None  # deleted meanwhile, or not a whole song
            except (OSError, LookupError, TypeError, ValueError, Away) as problem:  # one damaged song does not hide the others
                print(f"{folder}: {problem!r}", file=sys.stderr)
        with ThreadPoolExecutor(8) as readers:  # some may have to come from the cloud
            songs = [song for song in readers.map(one, [path for path in self.root.iterdir() if is_name(path.name)]) if song]
        songs.sort(key=lambda s: s.pop("created"), reverse=True)
        return songs

    def _told(self, s: dict) -> dict:
        """What the list says of a song."""
        return {**{k: s[k] for k in ("id", "title", "duration", "tempo", "created")}, "key": moved(s)["keys"][0],
                 "artist": s.get("artist", ""), "cover": s.get("cover"), "file": s.get("file", s["title"]), "size": s.get("size"), "shape": shape(s), "corrected": corrected(s),
                 "earlier": len(self.earlier(s["id"])), "reworded": len(self.reworded(s["id"])), "crossed": len(self.crossed(s["id"])), "away": away(self.folder(s["id"]) / s.get("media", "")), "voiceLater": s.get("voiceLater", False), "lacks": s.get("lacks", 0)}

    def delete(self, song_id: str) -> None:
        """In one step for everybody else. Windows does not delete a file that is open, as when another device plays the song, so some can stay until the app opens another day."""
        folder = self.folder(song_id)
        if not self._mend(song_id, SONG):
            raise Gone(song_id)
        with self.lock:
            swap(folder / SONG, folder / HALF)
            self.memory.forget(song_id)
            for name in (SONG, LYRICS):
                self.seen.pop((song_id, name), None)
        shutil.rmtree(self.home / "bands" / song_id, ignore_errors=True)
        sweep(folder)

    # Hearing a song again would lose the corrections, so the version it replaces is set aside, whole, in a folder of its own.

    def _aside(self, song_id: str) -> Path:
        return self.folder(song_id) / "earlier"

    def _moments(self, song_id: str, name: str) -> list[int]:
        return sorted((int(p.parent.name) for p in self._aside(song_id).glob(f"*/{name}") if p.parent.name.isdecimal()), reverse=True)

    def earlier(self, song_id: str) -> list[int]:
        """The moments when a version was set aside, in milliseconds, the newest first. Each one names its version."""
        return self._moments(song_id, SONG)

    def crossed(self, song_id: str) -> list[int]:
        """The ones that another computer did not know of, until someone looks at them."""
        return self._moments(song_id, CROSSED)

    def reworded(self, song_id: str) -> list[int]:
        """The ones that keep only the lyrics."""
        return self._moments(song_id, WORDS)

    def looked(self, song_id: str) -> None:
        for moment in self.crossed(song_id):
            (self._aside(song_id) / str(moment) / CROSSED).unlink(missing_ok=True)

    def load_earlier(self, song_id: str, moment: int) -> dict:
        path = self._aside(song_id) / str(moment) / SONG
        if not path.is_file():
            raise Gone(song_id)
        return upgrade(json.loads(path.read_text("utf-8")))

    def set_aside(self, song: dict, *companions: str, mark: str | None = None) -> None:
        """Keeps the song as it is now, with the files that go with its chords."""
        folder = self.folder(song["id"])
        with self.lock:  # the chords and the lyrics can be ready at the same moment
            moment = max([round(time.time() * 1000), *(m + 1 for m in self.earlier(song["id"]))])
            place = self._aside(song["id"]) / str(moment)
            place.mkdir(parents=True)
        if mark:
            (place / mark).touch()
        for name in companions:
            if (folder / name).is_file():
                shutil.copyfile(folder / name, place / name)
        draft = place / "song.tmp"
        write(draft, song)
        swap(draft, place / SONG)  # last, because a version without it does not count

    def set_lyrics_aside(self, song_id: str) -> None:
        """Keeps the lyrics as they are now, if there are any."""
        if self.lyrics(song_id).get("lines"):
            self.set_aside(self.load(song_id), LYRICS, mark=WORDS)

    def bring_back(self, song_id: str, moment: int, *companions: str) -> None:
        """Puts a version set aside in place of the current one, which is set aside in turn. The song keeps its name and its cover, and its lyrics unless that version has its own."""
        now, then = self.load(song_id), self.load_earlier(song_id, moment)
        folder, place = self.folder(song_id), self._aside(song_id) / str(moment)
        lyrics = place / LYRICS
        if (place / WORDS).is_file():
            self.set_lyrics_aside(song_id)
            self.save_lyrics(song_id, json.loads(lyrics.read_text("utf-8")))
            shutil.rmtree(place)
            return
        self.set_aside(now, *companions, *([LYRICS] if lyrics.is_file() else []))
        for name in companions:
            if (place / name).is_file():
                shutil.copyfile(place / name, folder / f"{name}.tmp")
                swap(folder / f"{name}.tmp", folder / name)
            else:
                (folder / name).unlink(missing_ok=True)  # it belongs to the other chords
        if lyrics.is_file():
            self.save_lyrics(song_id, json.loads(lyrics.read_text("utf-8")))
        same = {k: now[k] for k in ("id", "title", "artist", "cover", "created", "media", "video") if k in now}
        self.save({**then, **same, "revision": now.get("revision", 0) + 1})
        shutil.rmtree(place)
