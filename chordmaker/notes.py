"""Which notes sound on each beat: the bass, to tell F# from F#/A#, and the fourth, to tell Asus4 from A."""
import numpy as np

from .audio import C1, SAMPLE_RATE

HOP = 512
NOTES = 84  # seven octaves from C1
BASS_NOTES = 29  # up to E3
HIGHEST_BASS = 0.3  # a piano alone may have nothing lower than E3; where a lower note sounds, that one is the bass
BASS_BELOW = 15  # notes under D#2, which a guitar cannot reach
PRESENT = 0.5
SHARPNESS = 4
FLOOR = 0.1
SPILL = 0.2  # part of a loud low note that also shows up in the notes beside it
CHORD_RANGE = slice(24, 60)  # from C3 to B5
LOUDER_FOURTH = 0.05  # base ten logarithm of fourth / third
WALKING = 0.5
CLEAR_FLAT_NINTH = 0.6  # these two are parts of the loudest note on the beat
CLEAR_SEVENTH = 0.5
HEARD_SIXTH = 0.35
ABSENT_FIFTH = 1.6  # how many times louder the seventh is
HEARD_NINTH = 0.15


def loudness(samples: np.ndarray, beats: list[float], tuning: float = 0.0) -> np.ndarray:
    """How loud each note is on each beat."""
    return on_beats(levels(samples, tuning), beats)


def levels(samples: np.ndarray, tuning: float = 0.0) -> np.ndarray:
    """How loud each note is, moment by moment."""
    import librosa  # slow to import, so only when a song is analysed

    thirds = np.abs(librosa.cqt(samples, sr=SAMPLE_RATE, hop_length=HOP, fmin=C1 * 2 ** (tuning / 12),
                                n_bins=NOTES * 3, bins_per_octave=36)).T
    # Each note takes the strongest of its three bins, so slightly mistuned recordings still count.
    return np.sqrt(np.maximum.reduce([thirds[:, 1::3], 0.9 * thirds[:, 0::3], 0.9 * thirds[:, 2::3]]))


def on_beats(notes: np.ndarray, beats: list[float]) -> np.ndarray:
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
    spilled = loud[:, BASS_NOTES - 1] > 1.25 * loud[:, BASS_NOTES - 2]
    deep[:, -1] *= HIGHEST_BASS
    deep[spilled, -2] *= HIGHEST_BASS  # otherwise a clear E3 would be read as the Eb beside it
    low = np.zeros((len(loud), 12))
    for note in range(BASS_NOTES):
        low[:, note % 12] = np.maximum(low[:, note % 12], deep[:, note])
    likely = (low / (low.max(1, keepdims=True) + 1e-9)) ** SHARPNESS + FLOOR
    return np.log(likely / likely.sum(1, keepdims=True))


def favour_walking_bass(bass: np.ndarray | None) -> np.ndarray | None:
    """A low note that joins its neighbours by step, as Gb in Ab Ab/Gb F, was played on purpose."""
    if bass is None or len(bass) < 3:
        return bass
    out, lowest = bass.copy(), bass.argmax(1)
    steps = (np.diff(lowest) + 6) % 12 - 6
    into, onward = steps[:-1], steps[1:]
    walks = 1 + np.flatnonzero((into * onward > 0) & (np.abs(into) <= 2) & (np.abs(onward) <= 2))
    out[walks, lowest[walks]] += WALKING
    return out


def has_bass(loud: np.ndarray) -> bool:
    """Without a bass, the lowest strings of a guitar mislead more than they help."""
    deep = loud[:, :BASS_BELOW]
    peak = (deep >= np.pad(deep, ((0, 0), (1, 0)))[:, :-1]) & (deep >= loud[:, 1: BASS_BELOW + 1])
    share = (deep * peak).max(1) / (loud.max(1) + 1e-9)
    return bool(np.percentile(share, 90) >= PRESENT)


def heard_notes(loud: np.ndarray) -> np.ndarray:
    """How strong each of the twelve notes is on each beat, from 0 to 1, whatever its octave."""
    energy = loud[:, CHORD_RANGE] ** 2
    heard = energy.reshape(len(energy), -1, 12).sum(1)
    return heard / (heard.max(1, keepdims=True) + 1e-9)


def suspended(loud: np.ndarray) -> np.ndarray:
    """From 0 to 1 for each beat and root: how clearly its fourth sounds louder than its major third."""
    heard = heard_notes(loud) + 0.02
    roots = np.arange(12)
    fourth_over_third = np.log10(heard[:, (roots + 5) % 12] / heard[:, (roots + 4) % 12])
    return np.clip((fourth_over_third - LOUDER_FOURTH) * 10, 0, 1)


def on_the_third(loud: np.ndarray, bass: np.ndarray | None) -> np.ndarray:
    """From 0 to 1 for each beat and bass note: how clearly the root of a major chord sounds over its third."""
    if bass is None:
        return np.zeros((len(loud), 12))
    roots = heard_notes(loud)[:, (np.arange(12) + 8) % 12]
    return np.clip((roots - HEARD_SIXTH) * 5, 0, 1) * (bass.argmax(1)[:, None] == np.arange(12))


def name_slash_chords(chords: list[dict], loud: np.ndarray) -> list[dict]:
    """C/D is easily heard as Dsus4, but it has a C and an E, and no A."""
    heard, out = heard_notes(loud), []
    for chord, end in zip(chords, [c["beat"] for c in chords[1:]] + [len(loud)]):
        if chord["quality"] == "sus4" and chord["bass"] is None and end - chord["beat"] > 1:
            above = np.roll(heard[chord["beat"]:end].mean(0), -chord["root"])
            if above[10] > ABSENT_FIFTH * above[7] and above[2] >= max(HEARD_NINTH, above[1]):
                chord = {**chord, "root": (chord["root"] + 10) % 12, "quality": "maj", "bass": chord["root"]}
        out.append(chord)
    return out


def alter_dominants(chords: list[dict], loud: np.ndarray) -> list[dict]:
    """The networks know no altered dominants: they hear Bb7b9 as Bb7, and F7#5 as Faug."""
    heard, out = heard_notes(loud), []
    for chord, end in zip(chords, [c["beat"] for c in chords[1:]] + [len(loud)]):
        if chord["quality"] in ("7", "aug"):
            above = np.roll(heard[chord["beat"]:end].mean(0), -chord["root"])
            if chord["quality"] == "aug" and above[10] >= CLEAR_SEVENTH:
                chord = {**chord, "quality": "7#5"}
            # A note of the melody can pass through a flat ninth, so one beat is not enough.
            elif chord["quality"] == "7" and end - chord["beat"] > 1 and above[1] >= max(CLEAR_FLAT_NINTH, above[2]):
                chord = {**chord, "quality": "7b9"}
        out.append(chord)
    return out
