"""Chord spelling and key detection."""
import numpy as np

from .translate import tr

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
    "min9b5": ("m9b5", (0, 3, 6, 10, 2)),
    "maj7b5": ("maj7b5", (0, 4, 6, 11)),
    "7#5b9": ("7#5b9", (0, 4, 8, 10, 1)),
    "maj9#5": ("maj9#5", (0, 4, 8, 11, 2)),
    "minmaj9": ("m(maj9)", (0, 3, 7, 11, 2)),
    "min11": ("m11", (0, 3, 7, 10, 5)),
    "maj7#11": ("maj7#11", (0, 4, 7, 11, 6)),
}
LETTERS_ABOVE = (0, 1, 1, 2, 2, 3, 4, 4, 4, 5, 6, 6)  # from the root to the note this many semitones above
# Where that letter would be wrong: C7#11 has an F#, not a Gb. Charts also write Cmaj7b5/F#.
OTHER_LETTERS = {("dim7", 9): 6, ("7#9", 3): 1, ("7#11", 6): 3, ("maj7b5", 6): 3, ("maj7#11", 6): 3}
NO_CHORD = "N"
KEY_CHANGE_COST = 10.0  # high enough to ignore passing chords borrowed from other keys

MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def note_names(tonic: int, mode: str) -> list[str]:
    major = tonic if mode == "major" else (tonic + 3) % 12
    if major in (5, 10, 3, 8, 1, 6):
        return FLATS
    return SHARPS if major in (2, 9, 4, 11) else MIXED


def key_name(key: dict) -> str:
    return tr("{note} mayor" if key["mode"] == "major" else "{note} menor", note=note_names(key["tonic"], key["mode"])[key["tonic"]])


def key_at(keys: list[dict], beat: int) -> dict:
    return [k for k in keys if k["beat"] <= beat][-1]


def in_key(note: int, key: dict) -> bool:
    return (note - key["tonic"]) % 12 in ((0, 2, 4, 5, 7, 9, 11) if key["mode"] == "major" else (0, 2, 3, 5, 7, 8, 10))


def root_name(root: int, quality: str, key: dict) -> str:
    """Chords from outside the key are named as in sheet music: Bbmaj7 in D major, but C#dim in D minor."""
    degree = (root - key["tonic"] - (0 if key["mode"] == "major" else 3)) % 12
    if degree not in (1, 3, 6, 8, 10):
        return note_names(key["tonic"], key["mode"])[root]
    leads_up = degree == 6 or degree in (1, 8) and quality in ("dim", "dim7", "hdim7", "min9b5")
    return (SHARPS if leads_up else FLATS)[root]


def chord_name(chord: dict, key: dict) -> str:
    root, bass = chord["root"], chord.get("bass")
    if root is None:
        return "N.C."
    name = root_name(root, chord["quality"], key)
    text = name + QUALITIES[chord["quality"]][0]
    if bass is None or bass == root:
        return text
    return f"{text}/{chord_note(name[0], root, bass, chord['quality']) or note_names(key['tonic'], key['mode'])[bass]}"


def chord_note(root_letter: str, root: int, note: int, quality: str) -> str | None:
    """Spell a note by its place in the chord, so the third of D is F# in every key. None if there is no simple way."""
    step = (note - root) % 12
    if step not in QUALITIES[quality][1]:
        return None
    letters = "CDEFGAB"
    place = OTHER_LETTERS.get((quality, step), LETTERS_ABOVE[step])
    letter = letters[(letters.index(root_letter) + place) % 7]
    return next((name for name in (letter, letter + "#", letter + "b") if name in (SHARPS[note], FLATS[note])), None)


def sung_name(note: int, chord: dict | None, key: dict) -> str:
    """A note with its octave, A4 for 440 Hz, spelled as in the chord that sounds: C#5 over A7 in D minor."""
    spelled = None
    if chord and chord["root"] is not None:
        letter = root_name(chord["root"], chord["quality"], key)[0]
        spelled = chord_note(letter, chord["root"], note % 12, chord["quality"])
    return f"{spelled or note_names(key['tonic'], key['mode'])[note % 12]}{note // 12 - 1}"


def numbered_bars(song: dict) -> list[tuple[int, int, int]]:
    """Number and beat range of each bar. Beats before the first full bar are a pickup, numbered 0."""
    starts = sorted(set(song["bars"]) | {0})
    pickup = len(starts) > 1 and starts[1] < song["beatsPerBar"]
    return [(i if pickup else i + 1, first, last)
            for i, (first, last) in enumerate(zip(starts, starts[1:] + [len(song["beats"])]))]


def detect_keys(chords: list[dict], beats: int) -> list[dict]:
    """Keys and the beat where each one starts: Krumhansl profiles over the chord notes, joined by Viterbi."""
    notes = np.zeros((beats, 12))
    for chord, end in zip(chords, [c["beat"] for c in chords[1:]] + [beats]):
        if chord["root"] is not None:
            for step in QUALITIES[chord["quality"]][1]:
                notes[chord["beat"]:end, (chord["root"] + step) % 12] = 2 if step == 0 else 1
    notes /= np.maximum(notes.sum(1, keepdims=True), 1)
    profiles = np.array([np.roll(p / p.sum(), tonic) for p in (MAJOR, MINOR) for tonic in range(12)])
    fits = notes @ np.log(profiles).T
    best, back = fits[0], []
    for fit in fits[1:]:
        source = int(np.argmax(best))
        change = best[source] - KEY_CHANGE_COST
        back.append(np.where(best >= change, np.arange(24), source))
        best = np.maximum(best, change) + fit
    path = [int(np.argmax(best))]
    for step in reversed(back):
        path.append(int(step[path[-1]]))
    path.reverse()
    return [{"beat": i, "tonic": path[i] % 12, "mode": "major" if path[i] < 12 else "minor"}
            for i in range(beats) if i == 0 or path[i] != path[i - 1]]
