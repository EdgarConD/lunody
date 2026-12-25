"""From a media file to an editable chord chart."""
from pathlib import Path
from threading import Lock

import numpy as np

from . import notes
from .audio import SAMPLE_RATE, decode, tuning_of
from .beats import BeatTracker
from .chords import ChordRecognizer, decode as decode_chords, favour_inversions, favour_key, favour_suspended, label, per_beat
from .harmony import detect_keys
from .refine import Refiner, blend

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


def analyse(path: Path) -> dict:
    samples = decode(path)
    tuning = tuning_of(samples)
    with _lock:  # one song at a time keeps memory and processor use low
        tracker, recognizer, refiner = models()
        beats, bars, per_bar = tracker.track(samples)
        scores = per_beat(recognizer.log_probs(samples, tuning), beats)
    loud = notes.loudness(samples, beats, tuning)
    low = notes.favour_walking_bass(notes.bass_log_probs(loud))
    scores = blend(refiner(scores, loud), favour_suspended(scores, notes.suspended(loud)))
    scores = favour_inversions(scores, notes.on_the_third(loud, low))
    keys = detect_keys(chart(scores, low), len(beats))
    chords = chart(favour_key(scores, keys), low)
    chords = notes.alter_dominants(notes.name_slash_chords(chords, loud), loud)
    return {
        "duration": round(len(samples) / SAMPLE_RATE, 3),
        "tempo": round(60 / float(np.median(np.diff(beats)))),
        "keys": detect_keys(chords, len(beats)),
        "beatsPerBar": per_bar,
        "beats": beats,
        "bars": bars,
        "chords": chords,
    }


def chart(scores: np.ndarray, bass_scores: np.ndarray | None = None) -> list[dict]:
    path = decode_chords(scores)
    if bass_scores is not None:
        roots = [(label(index)[0], int(low)) for (index, _), low in zip(path, bass_scores.argmax(1))]
        on_root = [root == low for root, low in roots if root is not None]
        if on_root and np.mean(on_root) >= TRUSTED_BASS:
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
