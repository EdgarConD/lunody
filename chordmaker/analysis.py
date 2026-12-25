"""From a media file to an editable chord chart."""
from pathlib import Path
from threading import Lock

import numpy as np

from .audio import SAMPLE_RATE, decode
from .beats import BeatTracker
from .chords import ChordRecognizer, decode as decode_chords, label, per_beat
from .harmony import detect_key

# On annotated recordings, chords under this confidence were right about 40% of the time.
DOUBTFUL = 0.5

_models = None
_lock = Lock()


def models():
    global _models
    if _models is None:
        _models = BeatTracker(), ChordRecognizer()
    return _models


def analyse(path: Path) -> dict:
    samples = decode(path)
    with _lock:  # one song at a time keeps memory and processor use low
        tracker, recognizer = models()
        beats, bars, per_bar = tracker.track(samples)
        scores = per_beat(recognizer.log_probs(samples), beats)
    chords = chart(scores)
    tonic, mode = detect_key(chords, len(beats))
    return {
        "duration": round(len(samples) / SAMPLE_RATE, 3),
        "tempo": round(60 / float(np.median(np.diff(beats)))),
        "key": {"tonic": tonic, "mode": mode},
        "beatsPerBar": per_bar,
        "beats": beats,
        "bars": bars,
        "chords": chords,
    }


def chart(scores: np.ndarray) -> list[dict]:
    path = decode_chords(scores)
    starts = [i for i in range(len(path)) if i == 0 or path[i] != path[i - 1]]
    out = []
    for start, end in zip(starts, starts[1:] + [len(path)]):
        root, quality = label(int(path[start]))
        confidence = float(np.exp(scores[start:end, path[start]].mean()))
        out.append({"beat": start, "root": root, "quality": quality, "bass": None,
                    "doubtful": root is not None and confidence < DOUBTFUL})
    return out
