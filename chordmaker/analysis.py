"""From a media file to an editable chord chart."""
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from zipfile import BadZipFile

import numpy as np

from . import notes, rhythm
from .audio import SAMPLE_RATE, decode, tuning_of
from .beats import BeatTracker
from .chords import (ChordRecognizer, clearly_minor, decode as decode_chords, favour_inversions, favour_key, favour_suspended,
                     label, likeliest, per_beat)
from .harmony import detect_keys
from .refine import Refiner, blend
from .work import breathe, side_by_side

# What reading a file of numbers that is empty or cut can raise.
DAMAGED = (OSError, EOFError, ValueError, KeyError, BadZipFile, zlib.error)
# On annotated recordings, chords under this confidence were right about 40% of the time.
DOUBTFUL = 0.5
# The bass mostly plays the root. When it seems not to, the low notes were misread.
TRUSTED_BASS = 0.4

_models = None
_lock = Lock()


def models():
    global _models
    if _models is None:
        _models = BeatTracker(), ChordRecognizer(), Refiner()
    return _models


def analyse(path: Path, heard: Path | None = None, longest: float | None = None) -> dict:
    """The chart of a song. `heard` is a file to keep what was heard, for `options`. One of more than `longest` seconds is refused."""
    samples = decode(path, longest=longest)
    breathe()
    with _lock:  # one song at a time keeps memory and processor use low
        tracker, recognizer, _ = models()
        with ThreadPoolExecutor(1) as other:  # the beats take longer than all the rest, which they do not need
            tuning = other.submit(tuning_of, samples)
            (beats, bars, per_bar), opinion, levels = side_by_side(lambda listen: listen(), (
                lambda: tracker.track(samples), lambda: recognizer.log_probs(samples, tuning.result()), lambda: notes.levels(samples, tuning.result())))
    breathe()
    scores, low, loud = hear(opinion, levels, beats, bars, per_bar, len(samples) / SAMPLE_RATE)
    if heard:
        keep(heard, scores, low)
    chords = notes.alter_dominants(notes.name_slash_chords(chart(scores, low), loud), loud)
    return {
        "duration": round(len(samples) / SAMPLE_RATE, 3),
        "tempo": round(60 / float(np.median(np.diff(beats)))),
        "keys": detect_keys(chords, len(beats)),
        "beatsPerBar": per_bar,
        "beats": beats,
        "bars": bars,
        "chords": chords,
    }


def get_ready() -> None:
    """Opens the models and what they need, so that the first song does not wait for it: a few seconds, and many more just after installing."""
    tone = np.sin(np.arange(10 * SAMPLE_RATE) * 2 * np.pi * 440 / SAMPLE_RATE).astype(np.float32)
    with _lock:
        _, recognizer, _ = models()
        recognizer.log_probs(tone, tuning_of(tone))
        notes.levels(tone)


def hear(opinion: np.ndarray, levels: np.ndarray, beats: list[float], bars: list[int], per_bar: int, duration: float) -> tuple[np.ndarray, np.ndarray | None, np.ndarray]:
    """How well each chord and each bass note fits every beat, and how loud each note is."""
    loud = notes.on_beats(levels, beats)
    scores, low = weigh(per_beat(opinion, beats), loud)
    keys = detect_keys(chart(scores, low), len(beats))
    scores = favour_key(scores, keys)
    halves = rhythm.in_halves(beats, duration)
    first, second = (favour_key(weigh(per_beat(opinion, halves)[half::2], notes.on_beats(levels, halves)[half::2])[0], keys) for half in (0, 1))
    return rhythm.without_what_comes_early(scores, first, second, bars, per_bar), low, loud


def weigh(opinion: np.ndarray, loud: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
    """The chords as BTC hears them, corrected with the notes that sound. And the bass."""
    refiner = models()[2]
    low = notes.favour_walking_bass(notes.bass_log_probs(loud))
    scores = blend(refiner(opinion, loud), favour_suspended(opinion, notes.suspended(loud)))
    return favour_inversions(scores, notes.on_the_third(loud, low), clearly_minor(opinion, notes.heard_notes(loud))), low


def hear_again(path: Path, song: dict, heard: Path) -> None:
    """For songs that kept only the chart."""
    samples = decode(path)
    tuning = tuning_of(samples)
    with _lock:
        opinion = models()[1].log_probs(samples, tuning)
    breathe()
    scores, low, _ = hear(opinion, notes.levels(samples, tuning), song["beats"], song["bars"], song["beatsPerBar"], len(samples) / SAMPLE_RATE)
    keep(heard, scores, low)


def keep(heard: Path, scores: np.ndarray, low: np.ndarray | None) -> None:
    if low is None or not follows_roots(decode_chords(scores), low):
        low = np.zeros((len(scores), 12))
    draft = heard.with_suffix(".tmp")
    with draft.open("wb") as file:
        np.savez_compressed(file, scores=scores.astype(np.float16), bass=low.astype(np.float16))
    draft.replace(heard)


def fits(heard: Path, beats: list[float]) -> bool:
    """Whether it was heard with these beats. In a folder that a cloud service shares, the chart of one computer can end beside what another heard."""
    try:
        with np.load(heard) as file:
            return len(file["scores"]) == len(beats)
    except DAMAGED:
        return False


def options(heard: Path, first: int, last: int, count: int = 12) -> list[dict]:
    """The likeliest chords from one beat up to another."""
    with np.load(heard) as file:
        return likeliest(file["scores"][first:last].astype(float), file["bass"][first:last].astype(float), count)


def follows_roots(path: list[tuple[int, int]], low: np.ndarray) -> bool:
    roots = [(label(index)[0], int(lowest)) for (index, _), lowest in zip(path, low.argmax(1))]
    on_root = [root == lowest for root, lowest in roots if root is not None]
    return bool(on_root) and np.mean(on_root) >= TRUSTED_BASS


def chart(scores: np.ndarray, bass_scores: np.ndarray | None = None) -> list[dict]:
    path = decode_chords(scores)
    if bass_scores is not None and follows_roots(path, bass_scores):
        path = decode_chords(scores, bass_scores)
    starts = [i for i in range(len(path)) if i == 0 or path[i] != path[i - 1]]
    out = []
    for start, end in zip(starts, starts[1:] + [len(path)]):
        index, low = path[start]
        root, quality = label(index)
        confidence = float(np.exp(scores[start:end, index].mean()))
        out.append({"beat": start, "root": root, "quality": quality, "bass": None if root in (None, low) else low,
                    "doubtful": root is not None and confidence < DOUBTFUL})
    return out
