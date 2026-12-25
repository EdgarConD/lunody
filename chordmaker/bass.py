"""Which note the bass plays on each beat, to tell F# from F#/A#."""
import numpy as np

from .audio import C1, SAMPLE_RATE

HOP = 512
BASS_NOTES = 28  # up to D#3
FULL_RANGE = 84
BASS_BELOW = 15  # notes under D#2, which a guitar cannot reach
PRESENT = 0.5
SHARPNESS = 4
FLOOR = 0.1


def log_probs(samples: np.ndarray, beats: list[float], tuning: float = 0.0) -> np.ndarray | None:
    """Log-probability of each bass note per beat, or None when no bass instrument is heard."""
    import librosa  # slow to import, so only when a song is analysed

    thirds = np.abs(librosa.cqt(samples, sr=SAMPLE_RATE, hop_length=HOP, fmin=C1 * 2 ** (tuning / 12),
                                n_bins=FULL_RANGE * 3, bins_per_octave=36)).T
    # Each note takes the strongest of its three bins, so slightly mistuned recordings still count.
    notes = np.sqrt(np.maximum.reduce([thirds[:, 1::3], 0.9 * thirds[:, 0::3], 0.9 * thirds[:, 2::3]]))
    edges = [int(t * SAMPLE_RATE / HOP) for t in beats] + [len(notes)]
    last = len(notes) - 1
    loud = np.array([notes[min(a, last): max(min(a, last) + 1, b)].mean(0) for a, b in zip(edges, edges[1:])])
    if not has_bass(loud):
        return None
    low = np.zeros((len(loud), 12))
    for note in range(BASS_NOTES):
        low[:, note % 12] = np.maximum(low[:, note % 12], loud[:, note])
    likely = (low / (low.max(1, keepdims=True) + 1e-9)) ** SHARPNESS + FLOOR
    return np.log(likely / likely.sum(1, keepdims=True))


def has_bass(loud: np.ndarray) -> bool:
    """Without a bass, the lowest strings of a guitar mislead more than they help."""
    deep = loud[:, :BASS_BELOW]
    peak = (deep >= np.pad(deep, ((0, 0), (1, 0)))[:, :-1]) & (deep >= loud[:, 1: BASS_BELOW + 1])
    share = (deep * peak).max(1) / (loud.max(1) + 1e-9)
    return bool(np.percentile(share, 90) >= PRESENT)
