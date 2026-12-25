"""Second opinion on the chord type: a small network compares the notes that sound with what BTC heard.

BTC finds the root well but often writes G for Gmaj7 or Bm7 for Bm7b5. tools/train_refiner.py trains this network.
"""
from pathlib import Path

import numpy as np

from .chords import QUALITIES, UNKNOWN

KINDS = len(QUALITIES)
SHARE = 0.5  # weight of this network against BTC
STYLE_PRIOR = 1.0  # evidence, in songs of equal length, that every chord type is as common
# Chord types that a song uses together: finding many Cm7 makes a Gmaj7 more likely, and a Gdim no less.
FAMILIES = [["maj", "min"], ["7", "maj7", "min7", "hdim7"]]
FAMILIES = [[QUALITIES.index(q) for q in family] for family in FAMILIES]
# BTC already finds most dominant sevenths. Without this, melody notes turned many plain major chords into them.
FEWER_DOMINANTS = 0.8
DOMINANTS = [root * KINDS + QUALITIES.index("7") for root in range(12)]
# Both networks heard several suspended chords and still wrote the dominant they resolve to.
MORE_SUSPENDED = 0.3
SUSPENDED = [root * KINDS + QUALITIES.index("sus4") for root in range(12)]
RANGES = [(0, 28), (24, 48), (36, 60), (48, 72), (60, 84)]  # overlapping registers, in semitones above C1


class Refiner:
    def __init__(self):
        with np.load(Path(__file__).parent / "models" / "refiner.npz") as file:
            self.weights = {name: file[name] for name in file.files}

    def __call__(self, log_probs: np.ndarray, loud: np.ndarray) -> np.ndarray:
        """Chord log-probabilities per beat, once the notes on that beat and its neighbours are heard."""
        known = np.logaddexp.reduce(log_probs[:, :UNKNOWN], axis=1, keepdims=True)
        out = log_probs.copy()
        out[:, :UNKNOWN] = known + in_style(self.fits(log_probs, loud), np.exp(known))
        out[:, DOMINANTS] -= FEWER_DOMINANTS
        return normalised(out)

    def fits(self, log_probs: np.ndarray, loud: np.ndarray) -> np.ndarray:
        x = features(log_probs, loud)
        w = self.weights
        hidden = np.maximum(np.einsum("brf,nfh->nbrh", x, w["w0"]) + w["b0"][:, None, None], 0)
        hidden = np.maximum(np.einsum("nbrh,nhk->nbrk", hidden, w["w1"]) + w["b1"][:, None, None], 0)
        fits = np.einsum("nbrh,nhk->nbrk", hidden, w["w2"]) + w["b2"][:, None, None]
        fits = (fits + w["trust"][:, None, None, None] * x[..., :KINDS]).reshape(len(fits), len(x), UNKNOWN)
        return (fits - np.logaddexp.reduce(fits, axis=2, keepdims=True)).mean(0)


def features(log_probs: np.ndarray, loud: np.ndarray) -> np.ndarray:
    """Beats x roots x features, always counted from the root, so that a chord looks the same in every key."""
    beats = len(log_probs)
    btc = log_probs[:, :UNKNOWN].reshape(beats, 12, KINDS)
    loud = loud / (loud.max(1, keepdims=True) + 1e-9)
    heard = np.zeros((beats, len(RANGES), 12))
    for i, (low, high) in enumerate(RANGES):
        for note in range(low, high):
            heard[:, i, note % 12] = np.maximum(heard[:, i, note % 12], loud[:, note])
    roots = np.log(np.exp(btc).sum(2) + 1e-6) / 4
    notes = np.stack([np.roll(heard, -root, 2).reshape(beats, -1) for root in range(12)], 1)
    other_roots = np.stack([np.roll(roots, -root, 1) for root in range(12)], 1)
    before = np.concatenate([notes[:1], notes[:-1]])
    after = np.concatenate([notes[1:], notes[-1:]])
    return np.concatenate([np.maximum(btc, -12) / 4, notes, other_roots, before, after], 2)


def in_style(fits: np.ndarray, known: np.ndarray) -> np.ndarray:
    """Weigh each chord type by how much the song uses its family: pop has few sevenths and jazz has many."""
    usual = np.zeros(KINDS)
    for _ in range(8):
        likely = np.exp(normalised(fits + np.tile(usual, 12))) * known
        used = likely.reshape(-1, 12, KINDS).sum((0, 1))
        for family in FAMILIES:
            used[family] = used[family].mean()
        prior = STYLE_PRIOR * len(fits)
        usual = np.log((used + prior / KINDS) / (used.sum() + prior) * KINDS)
    return normalised(fits + np.tile(usual, 12))


def blend(one: np.ndarray, other: np.ndarray) -> np.ndarray:
    out = SHARE * one + (1 - SHARE) * other
    out[:, SUSPENDED] += MORE_SUSPENDED
    return normalised(out)


def normalised(scores: np.ndarray) -> np.ndarray:
    return scores - np.logaddexp.reduce(scores, axis=1, keepdims=True)
