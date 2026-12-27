"""Chords that come in half a beat before the beat they are written on.

Soul, R&B and pop often play the chord of the third beat on the "and" of the second. Half of the second beat then belongs
to the next chord, and heard whole it gets that name. Sheet music writes the chord on the beat it was meant for.
"""
import numpy as np

from .chords import decode

# How often a song has to do it on the same beat of the bar. Measured on five songs corrected by ear and ninety guitar recordings:
# above this, listening only to the first half of the beat before got more chords right. In songs without the habit it got fewer.
HABIT = 0.3
TIMES = 3


def in_halves(beats: list[float], end: float) -> list[float]:
    """Where each beat starts, and its second half."""
    edges = np.append(beats, max(end, beats[-1]))
    return np.stack([edges[:-1], (edges[:-1] + edges[1:]) / 2], 1).ravel().tolist()


def without_what_comes_early(scores: np.ndarray, first: np.ndarray, second: np.ndarray, bars: list[int], per_bar: int) -> np.ndarray:
    """The scores of each beat, given those of its two halves. Where the next chord usually comes early, only the first half counts."""
    out, places = scores.copy(), places_in_bar(len(scores), bars, per_bar)
    early = comes_early(first, second)
    for place in range(per_bar):
        there = places == place
        times = np.count_nonzero(early & there)
        if times >= TIMES and times >= HABIT * np.count_nonzero(there):
            before = np.flatnonzero(there[1:])
            out[before] = first[before]
    return out


def comes_early(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    """For each beat, if its chord was already there half a beat before, and not a whole one."""
    path = [chord for chord, _ in decode(np.stack([first, second], 1).reshape(-1, first.shape[1]))]
    early = [path[2 * beat - 2] != path[2 * beat - 1] == path[2 * beat] for beat in range(1, len(first))]
    return np.array([False, *early])


def places_in_bar(beats: int, bars: list[int], per_bar: int) -> np.ndarray:
    """0 for the beat that opens a bar. What comes before the first bar counts back from it."""
    starts = np.array(bars or [0])
    opened = starts[np.maximum(np.searchsorted(starts, np.arange(beats), "right") - 1, 0)]
    return (np.arange(beats) - opened) % per_bar
