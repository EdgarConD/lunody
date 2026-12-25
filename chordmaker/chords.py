"""Chord recognition with BTC, decided beat by beat."""
from pathlib import Path

import numpy as np
import onnxruntime as ort

from .audio import SAMPLE_RATE

QUALITIES = ["min", "maj", "dim", "aug", "min6", "maj6", "min7", "minmaj7", "maj7", "7", "dim7", "hdim7", "sus2", "sus4"]
NO_CHORD = 169
UNKNOWN = 168
WINDOW = 108  # frames the network sees at once: ten seconds
FRAME = 10 / WINDOW
CHANGE_COST = 1.0


class ChordRecognizer:
    def __init__(self):
        model = Path(__file__).parent / "models" / "btc_large.onnx"
        self.net = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])

    def log_probs(self, samples: np.ndarray, hop: int = WINDOW // 2) -> np.ndarray:
        features = log_cqt(samples)
        size = len(features)
        total, weight = np.zeros((size, 170)), np.zeros((size, 1))
        fade = np.hanning(WINDOW + 2)[1:-1, None] + 1e-3 if hop < WINDOW else np.ones((WINDOW, 1))
        for start in range(0, max(1, size - WINDOW + hop), hop):
            piece = features[start: start + WINDOW]
            n = len(piece)
            piece = np.pad(piece, ((0, WINDOW - n), (0, 0)), constant_values=float(np.log(1e-6)))
            out = self.net.run(None, {"log_cqt": piece[None].astype(np.float32)})[0][0]
            total[start: start + n] += out[:n] * fade[:n]
            weight[start: start + n] += fade[:n]
        return total / weight


def log_cqt(samples: np.ndarray) -> np.ndarray:
    import librosa  # slow to import, so only when a song is analysed

    block = SAMPLE_RATE * 10
    parts = [samples[i: i + block] for i in range(0, len(samples), block)]
    if len(parts) > 1 and len(parts[-1]) < SAMPLE_RATE // 2:
        parts.pop()
    cqt = [librosa.cqt(p, sr=SAMPLE_RATE, n_bins=144, bins_per_octave=24, hop_length=2048) for p in parts]
    return np.log(np.abs(np.concatenate(cqt, axis=1)) + 1e-6).T


def per_beat(log_probs: np.ndarray, beats: list[float]) -> np.ndarray:
    edges = [int(round(t / FRAME)) for t in beats] + [len(log_probs)]
    last = len(log_probs) - 1
    return np.array([log_probs[min(a, last): max(min(a, last) + 1, b)].mean(0) for a, b in zip(edges, edges[1:])])


def decode(scores: np.ndarray, change_cost: float = CHANGE_COST) -> np.ndarray:
    """Most likely chord per beat (Viterbi), where every change must earn its place."""
    scores = scores.copy()
    scores[:, UNKNOWN] = -1e9
    best, back = scores[0], np.zeros(scores.shape, int)
    for i in range(1, len(scores)):
        source = int(np.argmax(best))
        change = best[source] - change_cost
        back[i] = np.where(best >= change, np.arange(170), source)
        best = np.maximum(best, change) + scores[i]
    path = [int(np.argmax(best))]
    for i in range(len(scores) - 1, 0, -1):
        path.append(int(back[i, path[-1]]))
    return np.array(path[::-1])


def label(index: int) -> tuple[int | None, str]:
    return (None, "N") if index >= UNKNOWN else (index // 14, QUALITIES[index % 14])
