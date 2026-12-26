"""Move a song to another key. What is saved stays in the key of the recording; only the distance is kept, and applied to whatever is shown, played or exported."""
from .translate import plural

FURTHEST = 6  # semitones either way, which reaches every key


def distance(song: dict) -> int:
    """How many semitones the person moved the song. Before version 0.16 it could not be moved."""
    return song.get("transpose", 0)


def moved(song: dict) -> dict:
    """The song in the key the person chose. Names are worked out from the key and the notes, so they come out as in sheet music."""
    by = distance(song)
    if not by:
        return song
    out = {**song, **_moved(song, by)}
    if "jazzEdits" in song:
        out["jazzEdits"] = [{**edit, "chord": edit["chord"] and _chord(edit["chord"], by)} for edit in song["jazzEdits"]]
    if "detected" in song:
        out["detected"] = {**song["detected"], **_moved(song["detected"], by)}
    return out


def _moved(chart: dict, by: int) -> dict:
    return {"keys": [{**key, "tonic": (key["tonic"] + by) % 12} for key in chart["keys"]],
            "chords": [_chord(chord, by) for chord in chart["chords"]]}


def _chord(chord: dict, by: int) -> dict:
    return {**chord, "root": _note(chord["root"], by), "bass": _note(chord["bass"], by)}


def _note(note: int | None, by: int) -> int | None:
    return None if note is None else (note + by) % 12


def melody(notes: list[dict], by: int) -> list[dict]:
    """The notes of the voice, which have an octave."""
    return [{**note, "note": note["note"] + by} for note in notes]


def said(song: dict) -> str:
    """How far a moved song is from the recording, for whoever reads it on paper."""
    by = distance(song)
    return plural(abs(by), "{by} semitono", "{by} semitonos", by=f"{by:+d}".replace("-", "−"))
