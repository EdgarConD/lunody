"""What each chord does in its key, and how a sung note sits on it."""
from .harmony import QUALITIES, key_at, numbered_bars

DOMINANTS = ("7", "9", "13", "7b9", "7#9", "7#5", "7#11", "7#5b9", "7sus4")
MINORS = ("min", "min7", "min9", "min6", "minmaj7", "minmaj9", "min11")

# Semitones above the root that a voice can hold over each chord. The rest rub against one of its notes.
# The third over a suspended chord is there because a musician heard no clash in it.
SINGABLE = {quality: steps for qualities, steps in {
    ("maj", "maj6", "add9"): (0, 2, 4, 7, 9, 11), ("min", "min7", "min9", "min11"): (0, 2, 3, 5, 7, 9, 10),
    ("7", "9", "13", "7#11"): (0, 2, 3, 4, 6, 7, 9, 10), ("7b9",): (0, 1, 3, 4, 6, 7, 8, 9, 10), ("7#9",): (0, 3, 4, 6, 7, 8, 10),
    ("maj7", "maj9", "maj7b5", "maj7#11"): (2, 4, 6, 7, 9, 11), ("maj9#5",): (2, 4, 6, 8, 9, 11), ("sus4", "7sus4"): (0, 2, 4, 5, 7, 9, 10),
    ("sus2",): (0, 2, 4, 5, 7, 9, 11), ("min6", "minmaj7", "minmaj9"): (0, 2, 3, 5, 7, 9, 11), ("hdim7", "min9b5"): (0, 2, 3, 5, 6, 8, 10),
    ("dim", "dim7"): (0, 2, 3, 5, 6, 8, 9, 11), ("7#5", "aug"): (0, 2, 4, 6, 8, 10), ("7#5b9",): (0, 1, 3, 4, 6, 8, 10),
}.items() for quality in qualities}
HELD = 0.3  # seconds a note has to last over a chord to be heard as a clash, not as a passing note


def chord(beat: float, root: int, quality: str, bass: int | None = None) -> dict:
    return {"beat": int(beat) if beat == int(beat) else beat, "root": root % 12, "quality": quality, "bass": None if bass is None or bass % 12 == root % 12 else bass % 12,
            "doubtful": False}


def acting_root(c: dict) -> int:
    """Gb/Ab and Ebm7/Ab are Ab7sus4 under other names."""
    return c["bass"] if hangs(c) and c["bass"] is not None else c["root"]


def hangs(c: dict) -> bool:
    """A dominant whose third is replaced by the fourth."""
    if c["quality"] in ("sus4", "7sus4"):
        return c["bass"] is None
    if c["bass"] is None:
        return False
    above = (c["bass"] - c["root"]) % 12
    return above == 2 and c["quality"] in ("maj", "add9", "maj6", "maj7", "maj9") or above == 5 and c["quality"] in ("min", "min7", "min9")


def segments(song: dict) -> list[dict]:
    """Each chord with its end, its key and its degree. The same chord written twice counts once."""
    out = []
    for c in song["chords"]:
        same = out and all(out[-1][k] == c[k] for k in ("root", "quality", "bass"))
        if not same:
            out.append(dict(c))
    for c, end in zip(out, [c["beat"] for c in out[1:]] + [len(song["beats"])]):
        c["end"], c["key"] = end, key_at(song["keys"], c["beat"])
        if c["root"] is not None:
            c["acts"] = acting_root(c)
            c["degree"] = (c["acts"] - c["key"]["tonic"]) % 12
    return out


def is_tonic(c: dict) -> bool:
    return c["root"] is not None and c["degree"] == 0 and not hangs(c) and c["quality"] not in DOMINANTS


def is_dominant(c: dict) -> bool:
    """The dominant of the key, or a chord that stands in for it."""
    if c["root"] is None:
        return False
    if c["degree"] == 7:
        return c["quality"] not in MINORS or hangs(c)
    return c["degree"] == 11 and c["quality"] in ("dim", "dim7", "hdim7") or c["degree"] == 1 and c["quality"] in DOMINANTS


def is_subdominant(c: dict) -> bool:
    return c["root"] is not None and not hangs(c) and (
        c["degree"] == 5 or c["degree"] == 2 and c["quality"] not in ("maj", *DOMINANTS) or c["degree"] in (8, 10) and c["quality"] not in MINORS)


def filled_bars(song: dict, c: dict) -> list[tuple[int, int]]:
    """Bars that open with this chord and keep it at least halfway, with the beat where it stops."""
    bar = song["beatsPerBar"]
    return [(first, min(last, c["end"])) for _, first, last in numbered_bars(song)
            if c["beat"] <= first and last - first == bar and min(last, c["end"]) - first >= max(2, (bar + 1) // 2)]


def seen_from(c: dict, key: dict) -> dict:
    """A chord just before a new key belongs to the key it leads to."""
    return {**c, "key": key, "degree": (c["acts"] - key["tonic"]) % 12}


def clash(note: int, c: dict) -> bool:
    return c["root"] is not None and (note - c["root"]) % 12 not in SINGABLE[c["quality"]]


def rubs(note: int, c: dict) -> int:
    """How many notes of the chord are a semitone away from the one the voice sings."""
    return 0 if c["root"] is None else sum((note - c["root"] - step) % 12 in (1, 11) for step in QUALITIES[c["quality"]][1])
