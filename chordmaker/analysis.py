"""From a media file to an editable chord chart."""
from pathlib import Path
from threading import Lock

import numpy as np

from . import notes
from .audio import SAMPLE_RATE, decode, tuning_of
from .beats import BeatTracker
from .chords import (ChordRecognizer, decode as decode_chords, favour_inversions, favour_key, favour_suspended, label, likeliest,
                     per_beat)
from .harmony import detect_keys
from .refine import Refiner, blend
from .work import breathe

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


def analyse(path: Path, heard: Path | None = None) -> dict:
    """The chart of a song. `heard` is a file to keep what was heard, for `options`."""
    samples = decode(path)
    breathe()
    tuning = tuning_of(samples)
    breathe()
    with _lock:  # one song at a time keeps memory and processor use low
        tracker, _, _ = models()
        beats, bars, per_bar = tracker.track(samples)
    scores, low, loud = hear(samples, beats, tuning)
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


def hear(samples: np.ndarray, beats: list[float], tuning: float) -> tuple[np.ndarray, np.ndarray | None, np.ndarray]:
    """How well each chord and each bass note fits every beat, and how loud each note is."""
    with _lock:
        _, recognizer, refiner = models()
        scores = per_beat(recognizer.log_probs(samples, tuning), beats)
    breathe()
    loud = notes.loudness(samples, beats, tuning)
    breathe()
    low = notes.favour_walking_bass(notes.bass_log_probs(loud))
    scores = blend(refiner(scores, loud), favour_suspended(scores, notes.suspended(loud)))
    scores = favour_inversions(scores, notes.on_the_third(loud, low))
    keys = detect_keys(chart(scores, low), len(beats))
    return favour_key(scores, keys), low, loud


def hear_again(path: Path, beats: list[float], heard: Path) -> None:
    """For songs analysed before version 0.9, which kept only the chart."""
    samples = decode(path)
    scores, low, _ = hear(samples, beats, tuning_of(samples))
    keep(heard, scores, low)


def keep(heard: Path, scores: np.ndarray, low: np.ndarray | None) -> None:
    if low is None or not follows_roots(decode_chords(scores), low):
        low = np.zeros((len(scores), 12))
    draft = heard.with_suffix(".tmp")
    with draft.open("wb") as file:
        np.savez_compressed(file, scores=scores.astype(np.float16), bass=low.astype(np.float16))
    draft.replace(heard)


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
