"""Songs saved on this computer, one folder each."""
import json
import re
import shutil
from pathlib import Path

from .harmony import detect_keys


def upgrade(song: dict) -> dict:
    """Songs saved before version 0.4 had a single key."""
    if "key" in song:
        key = song.pop("key")
        found = detect_keys(song["chords"], len(song["beats"]))
        # A key the person chose themselves is worth more than the detected ones.
        same = (found[0]["tonic"], found[0]["mode"]) == (key["tonic"], key["mode"])
        song["keys"] = found if same else [{"beat": 0, **key}]
    return song


class Store:
    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)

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
        draft = path.with_suffix(".tmp")  # replaced in one step, so a crash never leaves half a file
        draft.write_text(json.dumps(song, ensure_ascii=False), "utf-8")
        draft.replace(path)

    def list(self) -> list[dict]:
        songs = [upgrade(json.loads(p.read_text("utf-8"))) for p in self.root.glob("*/song.json")]
        songs.sort(key=lambda s: s["created"], reverse=True)
        return [{**{k: s[k] for k in ("id", "title", "duration", "tempo")}, "key": s["keys"][0]} for s in songs]

    def delete(self, song_id: str) -> None:
        folder = self.folder(song_id)
        if not folder.is_dir():
            raise KeyError(song_id)
        shutil.rmtree(folder)
