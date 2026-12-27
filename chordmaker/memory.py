"""What this computer last wrote of each song.

The folder of the songs can be one that iCloud, Google Drive or OneDrive share with other computers. If two of them change a song before they hear of each other,
those services keep the version that arrives last and can drop the other without a word. So every version says how many times each computer had written it, and each
computer remembers its own last one outside that folder. When it finds a version that did not count with it, it still has what was lost."""
import json
import secrets
import time
from contextlib import suppress
from pathlib import Path
from threading import Lock

HAND = "computer"  # the file with the name of this computer
WRITTEN = "written"
CHART = ("keys", "beatsPerBar", "bars", "chords", "detected", "jazzKept", "jazzPicks", "jazzEdits", "jazzLevel", "transpose", "lines")  # what someone would miss


def alike(one: dict, other: dict) -> bool:
    return all(one.get(part) == other.get(part) for part in CHART)


def knows(one: dict, other: dict) -> bool:
    """Whether who wrote `one` had seen `other`. Two computers can have the same name, if one was set up from a copy of the other."""
    seen, asked = one.get("hands") or {}, other.get("hands") or {}
    return all(seen.get(hand, 0) >= times for hand, times in asked.items()) and (seen != asked or alike(one, other))


class Memory:
    def __init__(self, folder: Path):
        self.folder = folder / WRITTEN
        self.lock = Lock()
        named = folder / HAND
        try:
            self.hand = named.read_text("utf-8").strip()
        except OSError:
            self.hand = ""
        if not self.hand:
            self.hand = secrets.token_hex(4)
            named.write_text(self.hand, "utf-8")

    def _read(self, song_id: str) -> dict:
        try:
            return json.loads((self.folder / f"{song_id}.json").read_text("utf-8"))
        except (OSError, ValueError):
            return {}

    def _write(self, song_id: str, kept: dict) -> None:
        with suppress(OSError):  # a song is saved also without this
            self.folder.mkdir(exist_ok=True)
            draft = self.folder / f"{song_id}.tmp"
            draft.write_text(json.dumps(kept, ensure_ascii=False), "utf-8")
            draft.replace(self.folder / f"{song_id}.json")

    def last(self, song_id: str, name: str) -> dict | None:
        """The last version that this computer wrote of a file of the song, unless it was already set aside."""
        return self._read(song_id).get(name)

    def signed(self, song_id: str, document: dict, seen: dict) -> dict:
        """What is about to be written, by someone who has seen the version of those `seen` hands."""
        times = max(self._read(song_id).get("times", 0), seen.get(self.hand, 0)) + 1
        return {**document, "hands": {**seen, self.hand: times}, "saved": round(time.time() * 1000)}

    def keep(self, song_id: str, name: str, document: dict) -> None:
        with self.lock:
            self._write(song_id, {**self._read(song_id), name: document, "times": document["hands"][self.hand]})

    def let_go(self, song_id: str, name: str) -> None:
        """It is safe somewhere else. How many times it wrote stays, so that no two versions have the same number."""
        with self.lock:
            kept = self._read(song_id)
            if kept.pop(name, None):
                self._write(song_id, kept)

    def forget(self, song_id: str) -> None:
        with suppress(OSError):
            (self.folder / f"{song_id}.json").unlink(missing_ok=True)
