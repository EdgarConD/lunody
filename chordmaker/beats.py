"""Beats and bars, with the small "Beat This!" model."""
import numpy as np

from . import nets
from .work import side_by_side

FPS = 50
CHUNK = 1500
BORDER = 6
HOP, NEAR = 441, 3  # samples between two frames, and the frames around one that share its sound
STIFFNESS = 20.0


class BeatTracker:
    def __init__(self):
        self.mel = nets.load("mel_spectrogram")
        self.net = nets.Net(nets.MODELS / "beat_this_pieces.onnx", nets.MODELS)  # made by tools/faster.py, only for whole pieces

    def logits(self, samples: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        mel = self.spectrum(samples)
        size = len(mel)
        starts = list(range(-BORDER, size - BORDER, CHUNK - 2 * BORDER))
        if size > CHUNK - 2 * BORDER:
            starts[-1] = size - (CHUNK - BORDER)
        net = self.net if size + 2 * BORDER >= CHUNK else nets.load("beat_this_small")

        def listen(start: int) -> tuple[np.ndarray, np.ndarray]:
            piece = mel[max(start, 0): min(start + CHUNK, size)]
            pad = (max(0, -start), max(0, min(BORDER, start + CHUNK - size)))
            piece = np.pad(piece, (pad, (0, 0)))
            return tuple(found[0][BORDER:-BORDER] for found in net.hear(spectrogram=piece[None]))

        beat, down = np.full(size, -1000.0), np.full(size, -1000.0)
        starts.reverse()  # earlier chunks win where two overlap
        for start, (b, d) in zip(starts, side_by_side(listen, starts)):
            at = start + BORDER
            n = min(len(b), size - at)
            beat[at: at + n], down[at: at + n] = b[:n], d[:n]
        return beat, down

    def spectrum(self, samples: np.ndarray) -> np.ndarray:
        def listen(start: int) -> np.ndarray:
            first, end = max(0, start - NEAR), start + CHUNK + NEAR
            last = end * HOP >= len(samples)
            found = self.mel.hear(audio_pcm=samples[None, first * HOP: None if last else end * HOP])[0][0]
            return found[start - first: None if last else start - first + CHUNK]

        frames = len(samples) // HOP + 1
        return np.concatenate(list(side_by_side(listen, range(0, max(1, frames - 2 * NEAR), CHUNK))))

    def track(self, samples: np.ndarray) -> tuple[list[float], list[int], int]:
        """Return beat times, the index of the beat that opens each bar, and beats per bar."""
        beat, down = self.logits(samples)
        frames = steady_beats(beat)
        near = np.array([down[max(0, f - 3): f + 4].max() for f in frames])
        bars, per_bar = group_bars(near)
        return [round(f / FPS, 3) for f in frames], bars, per_bar


def steady_beats(logits: np.ndarray) -> list[int]:
    """Follow one pulse through the whole song.

    Taking every peak of the model can jump between, say, quarter notes and triplets
    halfway through. Here each candidate tempo proposes its best steady pulse, and the
    one that explains the model's peaks best wins.
    """
    strength = 1 / (1 + np.exp(-np.clip(logits, -10, 10)))
    peaks = [i for i in range(len(logits)) if logits[i] > 0 and logits[i] == logits[max(0, i - 3): i + 4].max()]
    gaps = np.diff(peaks)
    gaps = gaps[(gaps >= 12) & (gaps <= 75)]
    if len(gaps) < 4:
        return list(range(0, len(logits), FPS // 2))
    common = np.bincount(gaps).astype(float)
    common = np.convolve(common, [1, 1, 1], "same")
    first = int(np.argmax(common))
    periods = {round(first * r) for r in (1, 0.5, 2, 1.5, 2 / 3, 3, 1 / 3)}
    best = None
    for period in sorted(p for p in periods if 14 <= p <= 75):  # 40 to 214 beats per minute
        path = follow(strength, period)
        hits = sum(strength[max(0, f - 2): f + 3].max() for f in path)
        fit = 2 * hits / (len(path) + strength[peaks].sum())
        if best is None or fit > best[0]:
            best = fit, path
    return best[1]


def follow(strength: np.ndarray, period: int, stiffness: float = STIFFNESS) -> list[int]:
    size = len(strength)
    near, far = max(1, round(period * 0.7)), round(period * 1.4)
    steps = np.arange(near, far + 1)
    cost = stiffness * np.log(steps / period) ** 2
    total = np.concatenate([np.full(far, -np.inf), strength])  # nothing comes from before the song
    back = np.full(size, -1)
    for first in range(near, size, near):  # these do not depend on each other
        frames = np.arange(first, min(first + near, size))
        options = total[far + frames[:, None] - steps] - cost
        chosen = options.argmax(1)
        gain = options[np.arange(len(frames)), chosen]
        worth = (frames >= far) | (gain > 0)
        total[far + frames[worth]] += gain[worth]
        back[frames[worth]] = (frames - steps[chosen])[worth]
    total = total[far:]
    i = size - far + int(np.argmax(total[-far:]))
    path = [i]
    while back[i] >= 0:
        i = int(back[i])
        path.append(i)
    return path[::-1]


def group_bars(down: np.ndarray) -> tuple[list[int], int]:
    """Find the steady bar length and phase that best explain the downbeat scores."""
    score = 1 / (1 + np.exp(-np.clip(down, -10, 10)))
    gain, loss = np.log(score + 1e-3), np.log(1 - score + 1e-3)
    best = None
    for per_bar in (4, 3):
        cost = np.full((len(down), per_bar), -np.inf)
        back = np.zeros((len(down), per_bar), int)
        emit = lambda i, p: gain[i] if p == 0 else loss[i]
        cost[0] = [emit(0, p) for p in range(per_bar)]
        for i in range(1, len(down)):
            for p in range(per_bar):
                steady = (p - 1) % per_bar
                options = cost[i - 1].copy()
                options[[q for q in range(per_bar) if q != steady]] -= 8  # an irregular bar needs strong evidence
                back[i, p] = int(np.argmax(options))
                cost[i, p] = options[back[i, p]] + emit(i, p)
        p = int(np.argmax(cost[-1]))
        total = cost[-1, p]
        path = [p]
        for i in range(len(down) - 1, 0, -1):
            p = back[i, p]
            path.append(p)
        if best is None or total > best[0]:
            best = (total, per_bar, path[::-1])
    _, per_bar, path = best
    return [i for i, p in enumerate(path) if p == 0], per_bar
