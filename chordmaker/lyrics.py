"""The lyrics of a song, with the moment of every word. The app writes them down by itself, or lays the ones a person gives it over the voice."""
import json
import re
import unicodedata
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from contextvars import copy_context
from pathlib import Path
from threading import Lock

import numpy as np
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from . import melody, placer, weights
from .audio import decode
from .languages import NAMES, guess
from .placer import FRAME
from .store import Store, swap
from .translate import tr
from .work import Dropped
from .writer import LONGEST, RATE, Writer

LYRICS = "lyrics.json"
LETTERS = "letters.npz"  # what the voice sounds like, so that corrected lyrics find their place at once
WEIGHTS = "models"  # in the folder of the songs

SHORTEST = 12  # seconds of a piece to write down
CALM = 0.6  # seconds: a piece ends in the middle of the calmest stretch this long
SUNG = 0.7  # seconds with notes that make a piece worth hearing; in the rest the writer makes words up
REPEATS, KEPT = 6, 4  # an "oh" over and over: from how many times on it is cut, and how many stay

WIDE = 42  # letters in a line; the ones of Chinese, Japanese and Korean take two
ENOUGH = 16  # letters after which a comma ends the line
PAUSE, ALONE = 1.0, 2.5  # seconds without words that end it, and the ones it takes to leave a single word in a line
LINGERS, REACHES = 0.3, 0.6  # seconds a word stays lit after its last letter, and the pause it covers whole

# Languages that do not put spaces between words. There, each sign goes by itself, with the small ones that lean on it.
SIGN = (r"[\u3400-\u9fff\uf900-\ufaff々〆]|[\u3041-\u30fa\u31f0-\u31ff][ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮー]*"
        r"|[\u0e40-\u0e44]?[\u0e01-\u0e2e][\u0e2f-\u0e3a\u0e45-\u0e4e]*|[\u0e81-\u0eae\u1000-\u102a\u1780-\u17b3][\u0eb0-\u0ecd\u102b-\u103e\u17b4-\u17d3]*")
UNIT = re.compile(rf"(?:{SIGN})\s*|(?:(?!{SIGN})\S)+\s*")
STOPS, COMMAS = ".!?。！？…", ",;:，、；："


class Given(BaseModel):
    text: str = Field(max_length=20_000)


class Wish(BaseModel):
    language: str | None = None


def units(text: str) -> list[str]:
    """The text cut into what lights up at once: words, or signs where there are no spaces. Put together they are the text again."""
    out: list[str] = []
    before = ""
    for unit in UNIT.findall(text):
        if any(unicodedata.category(c)[0] in "LN" for c in unit):
            out.append(before + unit)
            before = ""
        elif out and unit.strip() and unicodedata.category(unit.strip()[0]) not in ("Ps", "Pi") and not before:
            out[-1] += unit
        else:
            before += unit
    if before and out:
        out[-1] += before
    return out


def given_lines(text: str) -> list[list[str]]:
    """The lines a person wrote, without the marks for parts of the song, like [Chorus]."""
    rows = (re.sub(r"\[[^\]]*\]", "", row).strip() for row in text.replace("\r", "").split("\n"))
    return [words for row in rows if (words := units(row))]


def bare(word: str) -> str:
    return "".join(c for c in word.lower() if unicodedata.category(c)[0] in "LMN")


def without_echo(words: list[str]) -> list[str]:
    """When nobody sings words but a long vowel, the writer can repeat it dozens of times."""
    out: list[str] = []
    at = 0
    while at < len(words):
        for size in (1, 2, 3):
            cycle = [bare(w) for w in words[at:at + size]]
            times = 1
            while [bare(w) for w in words[at + times * size:at + (times + 1) * size]] == cycle:
                times += 1
            if times > REPEATS:
                out += words[at:at + KEPT * size]
                at += times * size
                break
        else:
            out.append(words[at])
            at += 1
    return out


def pieces(voice: np.ndarray) -> list[tuple[int, int]]:
    """The voice cut where it is calmest, in samples."""
    hop, window = RATE // 100, int(CALM * RATE)
    power = np.concatenate([[0], np.cumsum(voice.astype(np.float64) ** 2)])
    middles = np.arange(0, len(voice), hop)
    loud = np.sqrt((power[np.minimum(middles + window // 2, len(voice))] - power[np.maximum(middles - window // 2, 0)]) / window)
    silence = loud.max(initial=0) * 0.02
    cuts = [0]
    while len(voice) - cuts[-1] > LONGEST * RATE:
        first, last = ((cuts[-1] + seconds * RATE) // hop for seconds in (SHORTEST, LONGEST))
        near = np.maximum(loud[first:last], silence)
        cuts.append(int(first + np.flatnonzero(near <= near.min() * 1.05)[-1]) * hop)
    return list(zip(cuts, [*cuts[1:], len(voice)]))


def timed(words: list[str], heard: dict[str, np.ndarray], letters: dict[str, int], start: int = 0, end: int | None = None) -> list[tuple[float, float, str]]:
    """The words with the second when each one starts and ends, looking for them only between two frames."""
    found = placer.place(heard["scores"][start:end], heard["letters"], [placer.known(word, letters) for word in words])
    return [((start + first) * FRAME, (start + last) * FRAME, word) for (first, last), word in zip(found, words)]


def lit(lines: list[list[tuple[float, float, str]]]) -> list[list[list]]:
    """The model hears a letter for an instant, so each word lasts here until the next one, or a little if a pause follows."""
    starts = [word[0] for line in lines for word in line] + [float("inf")]
    out, at = [], 0
    for line in lines:
        row = []
        for start, end, text in line:
            at += 1
            following = starts[at]
            row.append([round(start, 2), round(following if following - end < REACHES else end + LINGERS, 2), text])
        out.append(row)
    return out


def width(words: list[tuple[float, float, str]]) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for *_, text in words for c in text)


def verses(words: list[tuple[float, float, str]]) -> list[list[tuple[float, float, str]]]:
    """Cuts what was heard into lines, by its punctuation and its pauses."""
    lines, line = [], []
    for i, word in enumerate(words):
        line.append(word)
        last = word[2].rstrip()[-1:]
        gap = words[i + 1][0] - word[1] if i + 1 < len(words) else ALONE
        if gap >= (PAUSE if len(line) > 1 else ALONE) or last in STOPS or (last in COMMAS and width(line) >= ENOUGH):
            lines += narrow(line)
            line = []
    return [tidy(line) for line in lines]


def narrow(line: list[tuple[float, float, str]]) -> list[list[tuple[float, float, str]]]:
    """A line that is too long is cut at its longest pause, better near the middle."""
    if width(line) <= WIDE or len(line) < 4:
        return [line]
    whole = width(line)

    def worth(i: int) -> float:
        balance = min(share := width(line[:i]) / whole, 1 - share)
        return (line[i][0] - line[i - 1][1] + 0.1 + (line[i - 1][2].rstrip()[-1:] in COMMAS)) * balance
    cut = max(range(2, len(line) - 1), key=worth)
    return narrow(line[:cut]) + narrow(line[cut:])


def tidy(line: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """As lyrics are written: with a capital, and without a full stop or a comma at the end."""
    (start, end, first), last = line[0], line[-1]
    spot = next(i for i, c in enumerate(first) if unicodedata.category(c)[0] in "LN")
    line = [(start, end, first[:spot] + first[spot].upper() + first[spot + 1:]), *line[1:]]
    text = line[-1][2].rstrip()
    if not text.endswith(("...", "…")):
        text = text.rstrip(".。" + COMMAS)
    return [*line[:-1], (last[0], last[1], text)]


def kept(folder: Path) -> dict:
    """The lyrics of the song in that folder, or nothing if nobody asked for them yet."""
    path = folder / LYRICS
    return json.loads(path.read_text("utf-8")) if path.is_file() else {}


class Stopped(Exception):
    """The person does not want it any more."""


class Desk:
    """Listens to one song at a time, because each takes all the processor and over two gigabytes of memory. A correction needs neither, so it does not wait."""

    def __init__(self, store: Store, sung: Callable[[dict], list[dict]]):
        self.store, self.sung = store, sung
        self.weights = store.root / WEIGHTS
        self.jobs: dict[str, dict] = {}
        self.turns: dict[str, Future] = {}
        self.lock = Lock()
        self.listening, self.placing = ThreadPoolExecutor(1, "lyrics"), ThreadPoolExecutor(1, "placing")

    def begin(self, song_id: str, work: Callable[[str], dict], light: bool = False) -> None:
        with self.lock:
            if self.jobs.get(song_id, {}).get("status") == "working":
                raise HTTPException(409, tr("Ya se está escribiendo la letra de esta canción."))
            self.jobs[song_id] = {"status": "working", "step": "queue", "part": 0}
            self.turns[song_id] = (self.placing if light else self.listening).submit(copy_context().run, self.run, song_id, work)  # what goes wrong is told in the language of whoever asked

    def run(self, song_id: str, work: Callable[[str], dict]) -> None:
        try:
            found = work(song_id)
            draft = self.store.folder(song_id) / f"{LYRICS}.tmp"
            draft.write_text(json.dumps(found, ensure_ascii=False), "utf-8")
            swap(draft, draft.with_name(LYRICS))
            self.jobs.pop(song_id, None)
        except (Stopped, Dropped):
            self.jobs.pop(song_id, None)
        except Exception as problem:
            reason = str(problem) if isinstance(problem, weights.NoWeights) else tr("No se pudo escribir la letra de esta canción. Cierra otros programas y vuelve a intentarlo.")
            if isinstance(problem, MemoryError) or "alloc" in str(problem).lower():
                reason = tr("No hay memoria suficiente para escribir la letra. Cierra otros programas y vuelve a intentarlo.")
            self.jobs[song_id] = {"status": "failed", "error": reason}

    def tell(self, song_id: str, step: str, part: float = 0, **more) -> None:
        with self.lock:
            if self.jobs[song_id].get("step") == "stopping":
                raise Stopped
            self.jobs[song_id] = {"status": "working", "step": step, "part": round(part, 3), **more}

    def stop(self, song_id: str) -> None:
        """The work ends the next time it tells how it goes. What was downloaded stays. A failure is just forgotten."""
        with self.lock:
            if self.jobs.get(song_id, {}).get("status") == "working" and not self.turns[song_id].cancel():
                self.jobs[song_id] = {"status": "working", "step": "stopping"}
            else:
                self.jobs.pop(song_id, None)

    def fetch(self, song_id: str, *names: str) -> None:
        size = weights.missing(self.weights, *names)
        weights.fetch(self.weights, names, lambda part: self.tell(song_id, "download", part, size=size))

    def voice(self, song_id: str) -> np.ndarray:
        import librosa  # slow to import

        self.tell(song_id, "voice")
        media = self.store.folder(song_id) / self.store.load(song_id)["media"]
        alone = melody.separate(decode(media, melody.STEREO_RATE, 2))
        return librosa.resample(alone, orig_sr=melody.STEREO_RATE, target_sr=RATE).astype(np.float32)

    def letters(self, song_id: str, voice: np.ndarray | None = None) -> dict[str, np.ndarray]:
        kept = self.store.folder(song_id) / LETTERS
        if not kept.is_file():
            voice = self.voice(song_id) if voice is None else voice
            self.tell(song_id, "letters")
            heard = placer.listen(self.weights / "placer", voice, lambda part: self.tell(song_id, "letters", part))
            draft = kept.with_suffix(".tmp")
            with draft.open("wb") as file:
                np.savez_compressed(file, **heard)
            swap(draft, kept)
        with np.load(kept) as file:
            return {name: file[name] for name in ("letters", "scores")}

    def hear(self, song_id: str, language: str | None) -> dict:
        """Writes the lyrics down from the voice."""
        self.fetch(song_id, "placer", "writer")
        voice = self.voice(song_id)
        heard = self.letters(song_id, voice)
        letters = placer.alphabet(self.weights / "placer")
        code = language or guess(placer.spelled(heard, letters)) or "en"
        notes = self.sung(self.store.load(song_id))
        parts = [(start, end) for start, end in pieces(voice)
                 if sum(max(0, min(n["end"], end / RATE) - max(n["start"], start / RATE)) for n in notes) >= SUNG]
        self.tell(song_id, "words")
        writer = Writer(self.weights / "writer") if parts else None
        words = []
        for i, (start, end) in enumerate(parts):
            said = without_echo(units(writer.write(voice[start:end], NAMES[code][0])))
            words += timed(said, heard, letters, start // placer.HOP, end // placer.HOP)
            self.tell(song_id, "words", (i + 1) / len(parts))
        return {"source": "heard", "language": code, "lines": lit(verses(words))}

    def lay(self, song_id: str, text: str) -> dict:
        """Finds the moment of each word of the lyrics a person gave."""
        lines = given_lines(text)
        if not lines:
            return {"source": "written", "language": self.saved(song_id).get("language"), "lines": []}
        self.fetch(song_id, "placer")
        heard = self.letters(song_id)
        self.tell(song_id, "placing")
        letters = placer.alphabet(self.weights / "placer")
        words = timed([word for line in lines for word in line], heard, letters)
        out = []
        for line in lines:
            out.append(words[:len(line)])
            words = words[len(line):]
        return {"source": "written", "language": self.saved(song_id).get("language"), "lines": lit(out)}

    def saved(self, song_id: str) -> dict:
        return kept(self.store.folder(song_id))

    def state(self, song_id: str) -> dict:
        self.store.load(song_id)
        job = self.jobs.get(song_id, {})
        saved = self.saved(song_id)
        return {"status": "ready" if saved else "none", "lines": [], "language": None, "source": None, **saved, **job,
                "models": {name: {"size": sum(size for size, _ in files.values()), "missing": weights.missing(self.weights, name)}
                           for name, (_, _, files) in weights.FOLDERS.items()}}


def routes(desk: Desk) -> APIRouter:
    router = APIRouter(prefix="/api/songs")
    store = desk.store

    @router.get("/{song_id}/lyrics")
    def read(song_id: str):
        return desk.state(song_id)

    @router.post("/{song_id}/lyrics")
    def hear(song_id: str, wish: Wish):
        store.load(song_id)
        if wish.language is not None and wish.language not in NAMES:
            raise HTTPException(422, tr("Ese idioma no está en la lista."))
        desk.begin(song_id, lambda song: desk.hear(song, wish.language))
        return desk.state(song_id)

    @router.put("/{song_id}/lyrics")
    def give(song_id: str, given: Given):
        store.load(song_id)
        desk.begin(song_id, lambda song: desk.lay(song, given.text), light=(store.folder(song_id) / LETTERS).is_file())
        return desk.state(song_id)

    @router.delete("/{song_id}/lyrics/work")
    def stop(song_id: str):
        store.load(song_id)
        desk.stop(song_id)
        return desk.state(song_id)

    return router
