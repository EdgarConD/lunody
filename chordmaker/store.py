"""Songs saved on this computer, one folder each."""
from __future__ import annotations  # inside Store, `list` is also the name of a method

import json
import os
import re
import shutil
import sys
import time
from contextlib import suppress
from pathlib import Path

from .harmony import detect_keys
from .transpose import moved

HALF = "half"  # in the folder of a song that is not whole: one that is being added or that was deleted. It counts only without a song.json
STALE = 24 * 3600  # seconds after which nobody is working on it any more


def upgrade(song: dict) -> dict:
    """Songs saved before version 0.4 had a single key."""
    if "key" in song:
        key = song.pop("key")
        found = detect_keys(song["chords"], len(song["beats"]))
        # A key the person chose themselves is worth more than the detected ones.
        same = (found[0]["tonic"], found[0]["mode"]) == (key["tonic"], key["mode"])
        song["keys"] = found if same else [{"beat": 0, **key}]
    return song


def swap(draft: Path, path: Path) -> None:
    """Replaced in one step, so a crash never leaves half a file. Windows refuses while another request reads the old one."""
    for wait in (0.05, 0.1, 0.2, 0.4, None):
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


def corrected(song: dict) -> int | None:
    """How many chords a person wrote or took out. Not known for songs from before version 0.2."""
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


class Store:
    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        for mark in root.glob(f"*/{HALF}"):  # the app was closed while it added a song, or another program had a file of a deleted one
            if not (mark.parent / "song.json").exists() and time.time() - mark.stat().st_mtime > STALE:
                sweep(mark.parent)

    def folder(self, song_id: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{12}", song_id):
            raise KeyError(song_id)
        return self.root / song_id

    def load(self, song_id: str) -> dict:
        path = self.folder(song_id) / "song.json"
        if not path.is_file():
            raise KeyError(song_id)
        return upgrade(json.loads(path.read_text("utf-8")))

    def save(self, song: dict) -> None:
        path = self.folder(song["id"]) / "song.json"
        draft = path.with_suffix(".tmp")
        write(draft, song)
        swap(draft, path)

    def list(self) -> list[dict]:
        songs = []
        for path in self.root.glob("*/song.json"):
            try:
                songs.append(upgrade(json.loads(path.read_text("utf-8"))))
            except FileNotFoundError:
                continue  # deleted meanwhile
            except (ValueError, KeyError) as problem:  # one damaged song does not hide the others
                print(f"{path}: {problem!r}", file=sys.stderr)
        songs.sort(key=lambda s: s["created"], reverse=True)
        return [{**{k: s[k] for k in ("id", "title", "duration", "tempo")}, "key": moved(s)["keys"][0],
                 "artist": s.get("artist", ""), "cover": s.get("cover"), "file": s.get("file", s["title"]), "size": s.get("size"), "shape": shape(s), "corrected": corrected(s),
                 "earlier": len(self.earlier(s["id"])), "voiceLater": s.get("voiceLater", False)} for s in songs]

    def delete(self, song_id: str) -> None:
        """In one step for everybody else. Windows does not delete a file that is open, as when another device plays the song, so some can stay until the app opens another day."""
        folder = self.folder(song_id)
        if not (folder / "song.json").is_file():
            raise KeyError(song_id)
        swap(folder / "song.json", folder / HALF)
        sweep(folder)

    # Hearing a song again would lose the corrections, so the version it replaces is set aside, whole, in a folder of its own.

    def _aside(self, song_id: str) -> Path:
        return self.folder(song_id) / "earlier"

    def earlier(self, song_id: str) -> list[int]:
        """The moments when a version was set aside, in milliseconds, the newest first. Each one names its version."""
        return sorted((int(p.parent.name) for p in self._aside(song_id).glob("*/song.json")), reverse=True)

    def load_earlier(self, song_id: str, moment: int) -> dict:
        path = self._aside(song_id) / str(moment) / "song.json"
        if not path.is_file():
            raise KeyError(song_id)
        return upgrade(json.loads(path.read_text("utf-8")))

    def set_aside(self, song: dict, *companions: str) -> None:
        """Keeps the song as it is now, with the files that go with its chords."""
        folder = self.folder(song["id"])
        moment = max([round(time.time() * 1000), *(m + 1 for m in self.earlier(song["id"]))])
        place = self._aside(song["id"]) / str(moment)
        place.mkdir(parents=True)
        for name in companions:
            if (folder / name).is_file():
                shutil.copyfile(folder / name, place / name)
        draft = place / "song.tmp"
        write(draft, song)
        swap(draft, place / "song.json")  # last, because a version without it does not count

    def bring_back(self, song_id: str, moment: int, *companions: str) -> None:
        """Puts a version set aside in place of the current one, which is set aside in turn. The song keeps its name and its cover."""
        now, then = self.load(song_id), self.load_earlier(song_id, moment)
        folder, place = self.folder(song_id), self._aside(song_id) / str(moment)
        self.set_aside(now, *companions)
        for name in companions:
            if (place / name).is_file():
                shutil.copyfile(place / name, folder / f"{name}.tmp")
                swap(folder / f"{name}.tmp", folder / name)
            else:
                (folder / name).unlink(missing_ok=True)  # it belongs to the other chords
        same = {k: now[k] for k in ("id", "title", "artist", "cover", "created", "media", "video") if k in now}
        self.save({**then, **same, "revision": now.get("revision", 0) + 1})
        shutil.rmtree(place)
