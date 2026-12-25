"""Which notes sound on each beat: the bass, to tell F# from F#/A#, and the fourth, to tell Asus4 from A."""
import numpy as np

from .audio import C1, SAMPLE_RATE

HOP = 512
NOTES = 84  # seven octaves from C1
BASS_NOTES = 28  # up to D#3
BASS_BELOW = 15  # notes under D#2, which a guitar cannot reach
PRESENT = 0.5
SHARPNESS = 4
FLOOR = 0.1
SPILL = 0.2  # part of a loud low note that also shows up in the notes beside it
CHORD_RANGE = slice(24, 60)  # from C3 to B5
LOUDER_FOURTH = 0.05  # base ten logarithm of fourth / third


def loudness(samples: np.ndarray, beats: list[float], tuning: float = 0.0) -> np.ndarray:
    """How loud each note is on each beat."""
    import librosa  # slow to import, so only when a song is analysed

    thirds = np.abs(librosa.cqt(samples, sr=SAMPLE_RATE, hop_length=HOP, fmin=C1 * 2 ** (tuning / 12),
                                n_bins=NOTES * 3, bins_per_octave=36)).T
    # Each note takes the strongest of its three bins, so slightly mistuned recordings still count.
    notes = np.sqrt(np.maximum.reduce([thirds[:, 1::3], 0.9 * thirds[:, 0::3], 0.9 * thirds[:, 2::3]]))
    edges = [int(t * SAMPLE_RATE / HOP) for t in beats] + [len(notes)]
    last = len(notes) - 1
    return np.array([notes[min(a, last): max(min(a, last) + 1, b)].mean(0) for a, b in zip(edges, edges[1:])])


def bass_log_probs(loud: np.ndarray) -> np.ndarray | None:
    """Log-probability of each bass note per beat, or None when no bass instrument is heard."""
    if not has_bass(loud):
        return None
    deep = loud[:, :BASS_NOTES]
    beside = np.maximum(np.pad(deep, ((0, 0), (1, 0)))[:, :-1], loud[:, 1: BASS_NOTES + 1])
    deep = np.where(beside > deep, np.maximum(deep - SPILL * beside, 0), deep)
    low = np.zeros((len(loud), 12))
    for note in range(BASS_NOTES):
        low[:, note % 12] = np.maximum(low[:, note % 12], deep[:, note])
    likely = (low / (low.max(1, keepdims=True) + 1e-9)) ** SHARPNESS + FLOOR
    return np.log(likely / likely.sum(1, keepdims=True))


def has_bass(loud: np.ndarray) -> bool:
    """Without a bass, the lowest strings of a guitar mislead more than they help."""
    deep = loud[:, :BASS_BELOW]
    peak = (deep >= np.pad(deep, ((0, 0), (1, 0)))[:, :-1]) & (deep >= loud[:, 1: BASS_BELOW + 1])
    share = (deep * peak).max(1) / (loud.max(1) + 1e-9)
    return bool(np.percentile(share, 90) >= PRESENT)


def suspended(loud: np.ndarray) -> np.ndarray:
    """From 0 to 1 for each beat and root: how clearly its fourth sounds louder than its major third."""
    energy = loud[:, CHORD_RANGE] ** 2
    heard = energy.reshape(len(energy), -1, 12).sum(1)
    heard = heard / (heard.max(1, keepdims=True) + 1e-9) + 0.02
    roots = np.arange(12)
    fourth_over_third = np.log10(heard[:, (roots + 5) % 12] / heard[:, (roots + 4) % 12])
    return np.clip((fourth_over_third - LOUDER_FOURTH) * 10, 0, 1)
