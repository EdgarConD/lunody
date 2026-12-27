"""Chord recognition with BTC, decided beat by beat."""
from pathlib import Path

import numpy as np
import onnxruntime as ort

from .audio import C1, SAMPLE_RATE
from .harmony import QUALITIES as SPELLING
from .work import breathe

QUALITIES = ["min", "maj", "dim", "aug", "min6", "maj6", "min7", "minmaj7", "maj7", "7", "dim7", "hdim7", "sus2", "sus4"]
NO_CHORD = 169
UNKNOWN = 168
WINDOW = 108  # frames the network sees at once: ten seconds
FRAME = 10 / WINDOW
CHANGE_COST = 1.0
FOREIGN_NOTE_COST = 0.5  # for each chord note outside the key; at 2 it starts to erase real borrowed chords
COLOURFUL = ("dim", "dim7", "aug")  # these leave the key on purpose
NOT_MINOR = 4.0
SURELY_MINOR = 0.7  # the network's own probability of the minor chord. From 0.2 less, it starts to count
ITS_OWN_THIRD = 0.6  # how loud the third of the minor chord is, against the note that would make it an inversion
BASS_IN_OPTIONS = 1.5  # weight of the low notes among the options: most corrections change the bass
BASS_CHANGE_COST = 0.3  # a bass that walks under a held chord, as in Bm Bm/A
# Cost of a bass other than the root: once when it starts, and again on every beat it lasts.
# A passing bass often lasts one beat, and the third is by far the most common one.
BASS_COSTS = {"third": (0.0, 1.0), "fifth": (0.5, 1.7), "seventh": (0.5, 1.2), "foreign": (2.0, 2.5)}


class ChordRecognizer:
    def __init__(self):
        model = Path(__file__).parent / "models" / "btc_large.onnx"
        self.net = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])

    def log_probs(self, samples: np.ndarray, tuning: float = 0.0, hop: int = WINDOW // 2) -> np.ndarray:
        features = log_cqt(samples, tuning)
        size = len(features)
        total, weight = np.zeros((size, 170)), np.zeros((size, 1))
        fade = np.hanning(WINDOW + 2)[1:-1, None] + 1e-3 if hop < WINDOW else np.ones((WINDOW, 1))
        for start in range(0, max(1, size - WINDOW + hop), hop):
            breathe()
            piece = features[start: start + WINDOW]
            n = len(piece)
            piece = np.pad(piece, ((0, WINDOW - n), (0, 0)), constant_values=float(np.log(1e-6)))
            out = self.net.run(None, {"log_cqt": piece[None].astype(np.float32)})[0][0]
            total[start: start + n] += out[:n] * fade[:n]
            weight[start: start + n] += fade[:n]
        return total / weight


def log_cqt(samples: np.ndarray, tuning: float = 0.0) -> np.ndarray:
    import librosa  # slow to import, so only when a song is analysed

    block = SAMPLE_RATE * 10
    parts = [samples[i: i + block] for i in range(0, len(samples), block)]
    if len(parts) > 1 and len(parts[-1]) < SAMPLE_RATE // 2:
        parts.pop()
    cqt = [librosa.cqt(p, sr=SAMPLE_RATE, fmin=C1 * 2 ** (tuning / 12), n_bins=144, bins_per_octave=24, hop_length=2048) for p in parts]
    return np.log(np.abs(np.concatenate(cqt, axis=1)) + 1e-6).T


def per_beat(log_probs: np.ndarray, beats: list[float]) -> np.ndarray:
    edges = [int(round(t / FRAME)) for t in beats] + [len(log_probs)]
    last = len(log_probs) - 1
    return np.array([log_probs[min(a, last): max(min(a, last) + 1, b)].mean(0) for a, b in zip(edges, edges[1:])])


def favour_suspended(log_probs: np.ndarray, suspended: np.ndarray) -> np.ndarray:
    """The network often hears a suspended chord as the major one it resolves to, so the notes get a say."""
    out = log_probs.copy()
    for root in range(12):
        out[:, root * 14 + QUALITIES.index("sus4")] += suspended[:, root]
        for quality in ("maj", "7"):
            out[:, root * 14 + QUALITIES.index(quality)] -= suspended[:, root]
    return out - np.logaddexp.reduce(out, axis=1, keepdims=True)


def favour_inversions(log_probs: np.ndarray, on_the_third: np.ndarray, minor: np.ndarray) -> np.ndarray:
    """The network often hears Gb/Bb as Bbm7. A clear Gb over that bass settles it, unless Bbm7 was clear too:
    then the Gb is a note of the melody or of the strings."""
    out = log_probs.copy()
    for root in range(12):
        for quality in ("min", "min7"):
            out[:, root * 14 + QUALITIES.index(quality)] -= NOT_MINOR * on_the_third[:, root] * (1 - minor[:, root])
    return out - np.logaddexp.reduce(out, axis=1, keepdims=True)


def clearly_minor(log_probs: np.ndarray, heard: np.ndarray) -> np.ndarray:
    """From 0 to 1 for each beat and root: how sure the network is of its minor chord, when the third of that chord sounds."""
    roots = np.arange(12)
    sure = sum(np.exp(log_probs[:, roots * 14 + QUALITIES.index(quality)]) for quality in ("min", "min7"))
    third, sixth = heard[:, (roots + 3) % 12], heard[:, (roots + 8) % 12]
    return np.clip((sure - SURELY_MINOR) * 5 + 1, 0, 1) * (third >= ITS_OWN_THIRD * sixth)


def favour_key(log_probs: np.ndarray, keys: list[dict]) -> np.ndarray:
    """Between two chords that fit the sound equally well, prefer the one that stays in the key."""
    out = log_probs.copy()
    for key, end in zip(keys, [k["beat"] for k in keys[1:]] + [len(out)]):
        # A minor key uses both its natural seventh and its leading note.
        scale = (0, 2, 4, 5, 7, 9, 11) if key["mode"] == "major" else (0, 2, 3, 5, 7, 8, 10, 11)
        for index in range(UNKNOWN):
            root, quality = label(index)
            if quality not in COLOURFUL:
                foreign = sum((root + step - key["tonic"]) % 12 not in scale for step in SPELLING[quality][1])
                out[key["beat"]:end, index] -= FOREIGN_NOTE_COST * foreign
    return out - np.logaddexp.reduce(out, axis=1, keepdims=True)


def decode(scores: np.ndarray, bass: np.ndarray | None = None) -> list[tuple[int, int]]:
    """Most likely chord and bass note per beat (Viterbi), where every change must earn its place."""
    beats, chords = len(scores), scores.shape[1]
    if bass is None:
        bass = np.zeros((beats, 12))
    fits = scores[:, :, None] + bass[:, None, :] - STAYING
    fits[:, NO_CHORD, 0] = scores[:, NO_CHORD] + bass.mean(1)
    # A state is chord * 12 + bass note.
    best, back = fits[0] - STARTING, np.zeros(fits.shape, int)
    stay = np.arange(chords * 12).reshape(chords, 12)
    for i in range(1, beats):
        source = int(np.argmax(best))
        new_chord = best.flat[source] - CHANGE_COST - STARTING
        new_bass = best.max(1, keepdims=True) - BASS_CHANGE_COST - STARTING
        same_chord = stay[:, :1] + best.argmax(1)[:, None]
        change = np.maximum(new_chord, new_bass)
        back[i] = np.where(best >= change, stay, np.where(new_bass > new_chord, same_chord, source))
        best = np.maximum(best, change) + fits[i]
    path = [int(np.argmax(best))]
    for i in range(beats - 1, 0, -1):
        path.append(int(back[i].flat[path[-1]]))
    return [divmod(state, 12) for state in path[::-1]]


def likeliest(scores: np.ndarray, bass: np.ndarray, count: int) -> list[dict]:
    """The chords that best fit these beats heard as one, from the most to the least likely."""
    scores, bass = scores.mean(0), BASS_IN_OPTIONS * bass.mean(0)
    fits = scores[:, None] + bass - STAYING
    fits[NO_CHORD, 0] = scores[NO_CHORD] + bass.mean()
    fits[UNKNOWN] = -np.inf
    out = []
    for state in np.argsort(-fits, axis=None)[:count]:
        index, low = divmod(int(state), 12)
        root, quality = label(index)
        out.append({"root": root, "quality": quality, "bass": None if root in (None, low) else low})
    return out


def label(index: int) -> tuple[int | None, str]:
    return (None, "N") if index >= UNKNOWN else (index // 14, QUALITIES[index % 14])


def bass_costs() -> tuple[np.ndarray, np.ndarray]:
    starting, staying = np.zeros((170, 12)), np.full((170, 12), np.inf)
    staying[NO_CHORD, 0] = 0
    for index in range(UNKNOWN):
        root, quality = label(index)
        for step in range(1, 12):
            in_chord = step in SPELLING[quality][1]
            kind = ("third" if in_chord and step in (3, 4) else "fifth" if in_chord and step < 9
                    else "seventh" if step in (2, 9, 10, 11) else "foreign")
            starting[index, (root + step) % 12], staying[index, (root + step) % 12] = BASS_COSTS[kind]
        staying[index, root] = 0
    return starting, staying


STARTING, STAYING = bass_costs()
