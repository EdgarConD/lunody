"""Chord spelling and key detection."""
import numpy as np

SHARPS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLATS = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
MIXED = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]

# quality: (symbol, semitones above the root). frontend/src/music.ts repeats this table.
QUALITIES = {
    "maj": ("", (0, 4, 7)),
    "min": ("m", (0, 3, 7)),
    "7": ("7", (0, 4, 7, 10)),
    "maj7": ("maj7", (0, 4, 7, 11)),
    "min7": ("m7", (0, 3, 7, 10)),
    "hdim7": ("m7b5", (0, 3, 6, 10)),
    "dim": ("dim", (0, 3, 6)),
    "dim7": ("dim7", (0, 3, 6, 9)),
    "aug": ("aug", (0, 4, 8)),
    "maj6": ("6", (0, 4, 7, 9)),
    "min6": ("m6", (0, 3, 7, 9)),
    "minmaj7": ("m(maj7)", (0, 3, 7, 11)),
    "sus2": ("sus2", (0, 2, 7)),
    "sus4": ("sus4", (0, 5, 7)),
    "7sus4": ("7sus4", (0, 5, 7, 10)),
    "9": ("9", (0, 4, 7, 10, 2)),
    "maj9": ("maj9", (0, 4, 7, 11, 2)),
    "min9": ("m9", (0, 3, 7, 10, 2)),
    "add9": ("add9", (0, 4, 7, 2)),
    "7b9": ("7b9", (0, 4, 7, 10, 1)),
    "7#9": ("7#9", (0, 4, 7, 10, 3)),
    "7#5": ("7#5", (0, 4, 8, 10)),
    "7#11": ("7#11", (0, 4, 7, 10, 6)),
    "13": ("13", (0, 4, 7, 10, 9)),
}
NO_CHORD = "N"

MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def note_names(tonic: int, mode: str) -> list[str]:
    major = tonic if mode == "major" else (tonic + 3) % 12
    if major in (5, 10, 3, 8, 1, 6):
        return FLATS
    return SHARPS if major in (2, 9, 4, 11) else MIXED


def chord_name(chord: dict, names: list[str]) -> str:
    if chord["root"] is None:
        return "N.C."
    text = names[chord["root"]] + QUALITIES[chord["quality"]][0]
    bass = chord.get("bass")
    return text if bass is None or bass == chord["root"] else f"{text}/{names[bass]}"


def numbered_bars(song: dict) -> list[tuple[int, int, int]]:
    """Number and beat range of each bar. Beats before the first full bar are a pickup, numbered 0."""
    starts = sorted(set(song["bars"]) | {0})
    pickup = len(starts) > 1 and starts[1] < song["beatsPerBar"]
    return [(i if pickup else i + 1, first, last)
            for i, (first, last) in enumerate(zip(starts, starts[1:] + [len(song["beats"])]))]


def detect_key(chords: list[dict], beats: int) -> tuple[int, str]:
    """Compare how long each note sounds in the chords with the Krumhansl key profiles."""
    heard = np.zeros(12)
    ends = [c["beat"] for c in chords[1:]] + [beats]
    for chord, end in zip(chords, ends):
        if chord["root"] is None:
            continue
        for step in QUALITIES[chord["quality"]][1]:
            heard[(chord["root"] + step) % 12] += (end - chord["beat"]) * (2 if step == 0 else 1)
    if not heard.any():
        return 0, "major"
    fits = [(np.corrcoef(np.roll(profile, tonic), heard)[0, 1], tonic, mode)
            for tonic in range(12) for profile, mode in ((MAJOR, "major"), (MINOR, "minor"))]
    _, tonic, mode = max(fits)
    return tonic, mode
