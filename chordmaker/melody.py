"""The notes the voice sings: separate it from the music, follow its pitch and cut it into notes."""
import json
from pathlib import Path

import numpy as np

from . import nets
from .audio import decode
from .harmony import QUALITIES, in_key, key_at
from .store import swap
from .work import breathe, side_by_side

# Spleeter's own numbers.
STEREO_RATE, FFT, HOP, BINS, BLOCK = 44100, 4096, 1024, 1024, 512
# FCPE's own numbers.
RATE, WINDOW, STEP, MELS = 16000, 1024, 160, 128
FRAME = STEP / RATE  # seconds
PIECE, MARGIN = 2000, 10  # frames heard at once, and the ones added on each side
CENTS = np.linspace(1200 * np.log2(32.7 / 10), 1200 * np.log2(1975.5 / 10), 360)
SURE = 0.006  # under this the network hears no pitch
HARDLY, FADED = 0.06, -8.0  # nor does it under this, where the voice is these dB under its loudest: the echo of a note that ended

# The second opinion on every pitch, from the harmonics in the voice.
LOW, HIGH = np.searchsorted(CENTS, 1200 * np.log2(np.array([70, 1190]) / 10))  # what a voice can sing, in FCPE's own steps
PITCHES = 10 * 2 ** (CENTS[LOW:HIGH] / 1200)  # Hz
SPECTRUM, HEARD = 2048, 700  # samples, and the bins used: up to 5.5 kHz
HARMONICS, DOUBT = 12.0, 0.1  # how much the harmonics count beside the network, and how much it can be wrong
GLIDE, NEAR, LEAP = 0.02, 6, 8.0  # cost of moving one step, up to six; and of going anywhere else
# A choir under a high voice sounds like harmonics of a note nobody sings: Bb4 and F5 are the second and third of Bb3.
# So a pitch is a ghost if nearly all its energy is in one harmonic out of two, three or five.
GHOSTS, GHOST = {2: 0.97, 3: 0.8, 5: 0.8}, 2.0
# At the end of a phrase the fundamental dies first, and the last of a Bb4 sounds like a Bb5 to the network.
TAIL, TAIL_FALLS, AFTER = 0.5, -3.0, 0.1  # seconds it lasts at most, dB it falls in them, and seconds without voice that follow
ODD = -26.0  # dB of the odd harmonics under the even ones: with less, the voice did go up an octave
# A held note goes on while its harmonics do, whatever the network hears on top of it for a moment.
HELD, DETOUR, WEAKER = 0.3, 1.0, 6.0  # seconds it was held before and the interruption lasts at most, and dB its harmonics can lose
# When the singer stops the choir is left: a softer note, wider in the stereo than the usual ones of the song.
SOFTER, WIDER, LAST, JOINED = 8.0, 8.0, 0.3, 0.2  # dB, dB, and seconds of silence after it and at most before it
CENTRED = 0.5  # share of the voice in the middle of the stereo; with less, the singer is not there

# Tuned on the training half of Vocadito, solo voices with annotated notes, mixed with music.
LOWEST_NOTE, HIGHEST_NOTE = 38, 86  # D2 to D6
QUIET = -25.0  # dB under the loudest singing: breaths and leftovers of the music
BURIED = -14.0  # dB under the whole recording: what is left where nobody sings
SMOOTHING = 9  # frames
CHANGE_COST, SEMITONE_OFF, FAR, SILENCE = 8.0, 0.9, 3.0, 1.2
DIP = 6.0  # dB: the voice falls this much between two syllables on the same note
SHORTEST = 0.08  # seconds
NEARBY, WILD, LONG = 3.0, 11, 0.6  # a note this many semitones from those around it is a mistake, unless it is long
COMPANY, TOGETHER = 4, 0.3  # or others this near in pitch last this long in all: then the voice did leap
TOUCHING = 0.03  # seconds
# Notes outside both the key and the chord: ornaments join the note they lead to, and doubtful ones take the semitone that fits.
ORNAMENT, LEANING = 0.22, 0.25
HARDLY_SINGS = 0.05  # share of the song with notes; in instrumental music only scraps are left

_models = None
_alone: tuple[tuple[Path, int], np.ndarray] | None = None  # the last voice that was taken apart, and the recording it came from


def models():
    global _models
    if _models is None:
        _models = [nets.load(name) for name in ("spleeter_vocals", "spleeter_accompaniment", "fcpe")]
    return _models


def listen(path: Path) -> list[list[float]]:
    """Every note the voice sings: start and end in seconds, MIDI number, and how far the voice leans from it in semitones."""
    import librosa  # slow to import, so only when a song is analysed

    stereo = decode(path, STEREO_RATE, 2)
    left, right, mix = (librosa.resample(y, orig_sr=STEREO_RATE, target_sr=RATE) for y in (*voices(stereo), stereo.mean(0)))
    keep_alone(path, (left + right) / 2)
    breathe()
    voice = lead(left, right)
    raw, sure = follow(voice)
    pitch = smooth(raw)

    def level(samples, window):
        found = librosa.feature.rms(y=samples, frame_length=window, hop_length=STEP)[0]
        return np.pad(found, (0, max(0, len(pitch) - len(found))))[:len(pitch)]

    over_mix = 20 * np.log10((level(voice, 1600) + 1e-6) / (level(mix, 1600) + 1e-6))
    loud = level(voice, 640)
    loud = 20 * np.log10(loud / (np.percentile(loud, 99) + 1e-9) + 1e-6)
    pitch[(over_mix <= BURIED) | (loud <= QUIET) | (sure <= HARDLY) & (loud < FADED)] = np.nan
    notes = without_leftovers(without_wild(cut(pitch, loud)), loud, left, right)
    sung = sum(end - start for start, end, *_ in notes)
    return notes if sung >= HARDLY_SINGS * stereo.shape[1] / STEREO_RATE else []


def alone(path: Path) -> np.ndarray:
    """The voice of a recording, mono at `RATE`. The lyrics are usually written just after the notes of the same song, so the last one is kept."""
    import librosa

    kept = _alone
    if kept and kept[0] == (path, path.stat().st_mtime_ns):
        return kept[1]
    voice = voices(decode(path, STEREO_RATE, 2)).mean(0)
    return keep_alone(path, librosa.resample(voice, orig_sr=STEREO_RATE, target_sr=RATE).astype(np.float32))


def keep_alone(path: Path, voice: np.ndarray) -> np.ndarray:
    global _alone
    _alone = (path, path.stat().st_mtime_ns), voice
    return voice


def band(path: Path) -> np.ndarray:
    """All but the voice, in stereo at `STEREO_RATE`, as long as the recording."""
    stereo = decode(path, STEREO_RATE, 2)
    return stereo - voices(stereo)


def voices(stereo: np.ndarray) -> np.ndarray:
    """All that is sung, in stereo. It works by blocks of twelve seconds, so long songs need no more memory than short ones."""
    vocals, music, _ = models()
    size = stereo.shape[1]
    frames = size // HOP + 1
    padded = np.pad(stereo, ((0, 0), (FFT // 2, FFT // 2 + HOP)))
    window = np.hanning(FFT + 1)[:-1].astype(np.float32)
    out, weight = np.zeros(padded.shape, np.float32), np.zeros(padded.shape[1], np.float32)

    def sing(first: int) -> tuple[np.ndarray, np.ndarray]:
        count = min(BLOCK, frames - first)
        starts = (first + np.arange(count)) * HOP
        spectrum = np.fft.rfft(padded[:, starts[:, None] + np.arange(FFT)] * window).astype(np.complex64)
        heard = np.zeros((2, 1, BLOCK, BINS), np.float32)
        heard[:, 0, :count] = np.abs(spectrum[:, :, :BINS])
        sung, played = (net.hear(x=heard)[0][:, 0, :count] ** 2 for net in (vocals, music))
        spectrum[:, :, :BINS] *= (sung + 5e-11) / (sung + played + 1e-10)
        spectrum[:, :, BINS:] = 0
        return starts, (np.fft.irfft(spectrum, FFT) * window).swapaxes(0, 1)

    for starts, pieces in side_by_side(sing, range(0, frames, BLOCK)):
        for start, piece in zip(starts, pieces):
            out[:, start: start + FFT] += piece
            weight[start: start + FFT] += window ** 2
    return (out / np.maximum(weight, 1e-3))[:, FFT // 2: FFT // 2 + size]


def lead(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    """The singer without the choir: the singer is in the middle of the stereo, and choirs are spread to the sides."""
    import librosa

    both, apart = (librosa.stft(y, n_fft=2048, hop_length=512) for y in ((left + right) / 2, (left - right) / 2))
    middle = both * np.clip(1 - np.abs(apart) ** 2 / (np.abs(both) ** 2 + 1e-12), 0, 1)
    centred = np.sum(np.abs(middle) ** 2) >= CENTRED * np.sum(np.abs(both) ** 2)
    return librosa.istft(middle if centred else both, hop_length=512, length=len(left))


def follow(voice: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The pitch every ten milliseconds as a fractional MIDI number, or NaN where there is none, and how sure the network is, up to 1."""
    import librosa

    net = models()[2]
    mel = librosa.filters.mel(sr=RATE, n_fft=WINDOW, n_mels=MELS, fmin=0, fmax=RATE / 2)
    window = np.hanning(WINDOW + 1)[:-1]
    left = (WINDOW - STEP) // 2
    frames = len(voice) // STEP
    padded = np.pad(voice, (left, WINDOW))
    whole = np.pad(voice, ((SPECTRUM - STEP) // 2, SPECTRUM))
    wide, comb = np.hanning(SPECTRUM + 1)[:-1], teeth()

    def hear(first: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        before, after = max(0, first - MARGIN), min(frames, first + PIECE + MARGIN)
        starts = np.arange(before, after) * STEP
        spectrum = np.fft.rfft(padded[starts[:, None] + np.arange(WINDOW)] * window)
        features = np.log(np.maximum(np.sqrt(np.abs(spectrum) ** 2 + 1e-9) @ mel.T, 1e-5)).astype(np.float32)
        likely = net.hear(mel=features[None])[0][0][first - before:][:PIECE]
        starts = np.arange(first, first + len(likely)) * STEP
        partials = np.abs(np.fft.rfft(whole[starts[:, None] + np.arange(SPECTRUM)] * wide)[:, :HEARD]).astype(np.float32)
        shape = np.sqrt(partials)
        shape /= np.linalg.norm(shape, axis=1, keepdims=True) + 1e-6
        near = np.max([likely[:, LOW + d: HIGH + d] for d in (-1, 0, 1)], axis=0)
        return likely, partials, np.log(near + DOUBT) + HARMONICS * shape @ comb - GHOST * ghosts(partials)

    if not frames:
        return np.zeros(0), np.zeros(0)
    heard, shapes, fits = zip(*side_by_side(hear, range(0, frames, PIECE)))
    likely, step = np.concatenate(heard), LOW + steadiest(np.concatenate(fits))
    around = step[:, None] + np.arange(-3, 4)
    weight = np.take_along_axis(likely, around, 1)
    sure = weight.sum(1) > 0.05  # the network hears that note too, so it says how far in or out of tune it is
    cents = np.where(sure, (CENTS[around] * weight).sum(1) / np.maximum(weight.sum(1), 1e-9), CENTS[step])
    most = likely.max(1)
    pitch = np.where(most > SURE, 69 + 12 * np.log2(10 * 2 ** (cents / 1200) / 440), np.nan)
    partials = np.concatenate(shapes)
    return without_detours(without_flips(pitch, most, partials), partials), most


def without_flips(pitch: np.ndarray, sure: np.ndarray, partials: np.ndarray) -> np.ndarray:
    """The end of each phrase in the octave it was sung."""
    pitch = pitch.copy()
    energy = np.sum(partials ** 2, axis=1, dtype=float)
    steps = np.diff(pitch)
    for start in np.flatnonzero(np.abs(steps - 12) < 1.5) + 1:
        moves = np.flatnonzero(~(np.abs(steps[start:]) < 1.5))
        end = start + int(moves[0]) + 1 if len(moves) else len(pitch)
        third = max(1, (end - start) // 3)
        falls = 10 * np.log10((energy[end - third:end].mean() + 1e-12) / (energy[start:start + third].mean() + 1e-12))
        louder = energy[start:end].mean() > energy[max(0, start - 20):start].mean()
        goes_on = np.mean(np.append(sure[end:end + round(AFTER / FRAME)], 0) > HARDLY) > 0.5
        if (end - start) * FRAME > TAIL or louder or falls > TAIL_FALLS or goes_on:
            continue
        rows, below = np.arange(start, end), 440 * 2 ** ((pitch[start:end] - 81) / 12)
        odd, even = (sum(partials[rows[:, None], np.round(n * below * SPECTRUM / RATE).astype(int)[:, None] + [-1, 0, 1]].max(1) ** 2 for n in group).sum()
                     for group in ((1, 3, 5, 7), (2, 4, 6)))
        if 10 * np.log10((odd + 1e-12) / (even + 1e-12)) >= ODD:
            pitch[start:end] -= 12
    return pitch


def without_detours(pitch: np.ndarray, partials: np.ndarray) -> np.ndarray:
    """Held notes in one piece, where the pitch leaves one and comes back but its harmonics never stopped."""
    pitch = pitch.copy()
    before = round(HELD / FRAME)
    for start in np.flatnonzero(np.abs(np.diff(pitch)) >= 1.5) + 1:
        held = pitch[max(0, start - before):start]
        note = np.median(held)
        if len(held) < before or not np.all(np.abs(held - note) < 1.5) or abs(pitch[start] - note) < 2:
            continue
        back = np.flatnonzero(np.abs(pitch[start:start + round(DETOUR / FRAME)] - note) < 1)
        if not len(back):
            continue
        end = start + int(back[0])
        hertz = 440 * 2 ** ((note - 69) / 12) * np.arange(1, 7)
        places = np.round(hertz[hertz < 5300] * SPECTRUM / RATE).astype(int)[:, None] + np.arange(-2, 3)

        def heard(first: int, last: int) -> tuple[np.ndarray, float]:
            """The strength of each harmonic of the note, and how much of the voice they are."""
            each = (partials[first:last][:, places].max(2) ** 2).mean(0)
            return 10 * np.log10(each + 1e-12), each.sum() / ((partials[first:last] ** 2).sum(1).mean() + 1e-12)

        (was, part), (now, still) = heard(start - before, start), heard(start, end)
        strong = was > was.max() - 20
        if strong.sum() >= 2 and strong[::2].any() and np.all(now[strong] > was[strong] - WEAKER) and still > part / 2:
            pitch[start:end] = note
    return pitch


def teeth() -> np.ndarray:
    """For each pitch, a comb with a tooth on every harmonic and a gap between them (as in SWIPE, Camacho and Harris 2008)."""
    places = np.arange(HEARD)[:, None] * RATE / SPECTRUM / PITCHES
    comb = np.zeros_like(places)
    for harmonic in range(1, 9):
        away = np.abs(places - harmonic)
        tooth = np.cos(2 * np.pi * away) * np.where(away < 0.25, 1, 0.5) * (away < 0.75) * (harmonic * PITCHES <= 5000)
        comb += tooth / np.sqrt(harmonic)
    return (comb / np.linalg.norm(np.maximum(comb, 0), axis=0)).astype(np.float32)


def ghosts(partials: np.ndarray) -> np.ndarray:
    """How sure it is, from 0 to 1, that each pitch is not sung and only shares harmonics with one that is."""
    energy = np.pad(np.cumsum(partials.astype(float) ** 2, axis=1), ((0, 0), (1, 0)))
    place = PITCHES * np.arange(1, 13)[:, None] * SPECTRUM / RATE
    low, high = (np.clip(np.round(edge), 0, HEARD - 1).astype(int) for edge in (place * 0.975 - 0.5, place * 1.025 + 0.5))
    each = energy[:, high + 1] - energy[:, low]
    total = each.sum(1) + 1e-9
    return np.max([np.maximum(0, each[:, n - 1::n].sum(1) / total - share) / (1 - share) for n, share in GHOSTS.items()], axis=0)


def steadiest(fits: np.ndarray) -> np.ndarray:
    """The path through the pitches that fits best and moves least."""
    count = fits.shape[1]
    moves = np.arange(-NEAR, NEAR + 1)
    cost, stay = GLIDE * np.abs(moves), np.arange(count)
    back = np.zeros(fits.shape, np.int16)
    best = np.full(count + 2 * NEAR, -np.inf)
    inside = best[NEAR:-NEAR]
    inside[:] = fits[0]
    around = np.lib.stride_tricks.sliding_window_view(best, len(moves))
    for i in range(1, len(fits)):
        glide = around - cost
        move = glide.argmax(1)
        reached = glide[stay, move]
        source = int(inside.argmax())
        leap = inside[source] - LEAP
        back[i] = np.where(reached >= leap, stay + moves[move], source)
        inside[:] = np.maximum(reached, leap) + fits[i]
    path = np.zeros(len(fits), int)
    path[-1] = inside.argmax()
    for i in range(len(fits) - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    return path


def smooth(pitch: np.ndarray) -> np.ndarray:
    """Running median, which takes out the wobble of the vibrato and lone jumps."""
    around = np.sort(np.lib.stride_tricks.sliding_window_view(np.pad(pitch, SMOOTHING // 2, constant_values=np.nan), SMOOTHING), axis=1)
    known = np.isfinite(around).sum(1)  # NaN is sorted to the end
    rows, middle = np.arange(len(pitch)), np.maximum(known - 1, 0)
    return np.where(np.isfinite(pitch), (around[rows, middle // 2] + around[rows, (middle + 1) // 2]) / 2, np.nan)


def cut(pitch: np.ndarray, loud: np.ndarray) -> list[list[float]]:
    """The steadiest line of semitones and rests through the pitch, split where a syllable repeats the note."""
    sings = np.isfinite(pitch)
    if not sings.any():
        return []
    # Singer and band can be a little off A = 440 Hz.
    off = np.angle(np.mean(np.exp(2j * np.pi * pitch[sings]))) / (2 * np.pi)
    semitones = np.arange(LOWEST_NOTE, HIGHEST_NOTE + 1)
    fits = np.full((len(pitch), len(semitones) + 1), -FAR)
    fits[sings, :-1] = -np.minimum(np.abs(pitch[sings, None] - off - semitones) / SEMITONE_OFF, FAR)
    fits[:, -1] = np.where(sings, -FAR - SILENCE, 0)

    best, back = fits[0], np.zeros(fits.shape, np.int16)
    stay = np.arange(fits.shape[1])
    for i in range(1, len(fits)):
        source = int(best.argmax())
        change = best[source] - CHANGE_COST
        back[i] = np.where(best >= change, stay, source)
        best = np.maximum(best, change) + fits[i]
    line = np.zeros(len(fits), int)
    line[-1] = best.argmax()
    for i in range(len(fits) - 1, 0, -1):
        line[i - 1] = back[i, line[i]]

    edges = [0, *(np.flatnonzero(np.diff(line)) + 1), len(line)]
    notes = []
    for start, end in zip(edges, edges[1:]):
        if line[start] == len(semitones):
            continue
        note = int(semitones[line[start]])
        places = [start, *syllables(loud[start:end]) + start, end]
        for a, b in zip(places, places[1:]):
            if (b - a) * FRAME >= SHORTEST:
                sung = pitch[a:b][sings[a:b]]
                lean = float(np.median(sung)) - off - note if len(sung) else 0.0
                notes.append([round(a * FRAME, 2), round(b * FRAME, 2), note, round(lean, 2)])
    return notes


def syllables(loud: np.ndarray) -> np.ndarray:
    """Where the voice falls and comes back inside a held note."""
    from scipy.signal import find_peaks, medfilt  # comes with librosa

    if len(loud) < 20:
        return np.zeros(0, int)
    dips, _ = find_peaks(-medfilt(loud, 5), prominence=DIP, distance=10)
    return dips[(dips > 10) & (len(loud) - dips > 8)]


def without_wild(notes: list[list[float]]) -> list[list[float]]:
    for _ in range(2):
        notes = [n for i, n in enumerate(notes) if n[1] - n[0] > LONG or (middle := usual(notes, i)) is None
                 or abs(n[2] - middle) <= WILD or company(notes, i) >= TOGETHER]
    return notes


def without_leftovers(notes: list[list[float]], loud: np.ndarray, left: np.ndarray, right: np.ndarray) -> list[list[float]]:
    """The notes without those of a choir that goes on when the singer stops."""
    import librosa

    if not notes:
        return notes
    middle, sides = (np.abs(librosa.stft(y, n_fft=2048, hop_length=512)) ** 2 for y in ((left + right) / 2, (left - right) / 2))

    def width(start: float, end: float, note: int) -> float:
        hertz = 440 * 2 ** ((note - 69) / 12) * np.arange(1, 7)
        bins = (np.round(hertz[hertz < 5300] * 2048 / RATE).astype(int)[:, None] + [-1, 0, 1]).ravel()
        frames = slice(int(start * RATE / 512), int(end * RATE / 512) + 1)
        return 10 * np.log10((sides[bins, frames].sum() + 1e-9) / (middle[bins, frames].sum() + 1e-9))

    widths = [width(*n[:3]) for n in notes]
    usual_width = np.median(widths)
    level = [loud[int(n[0] / FRAME):int(n[1] / FRAME)].mean() for n in notes]
    kept = []
    for i, n in enumerate(notes):
        first = i
        while first and notes[first][0] - notes[first - 1][1] < JOINED and n[0] - notes[first - 1][1] < 2:
            first -= 1
        last = i == len(notes) - 1 or notes[i + 1][0] - n[1] >= LAST
        choir = widths[i] > max(usual_width + WIDER, -10)  # under that there is no choir at the sides
        if not (first < i and last and choir and level[i] < max(level[first:i]) - SOFTER):
            kept.append(n)
    return kept


def neighbours(notes: list[list[float]], i: int) -> list[list[float]]:
    start, end = notes[i][:2]
    return [n for j, n in enumerate(notes) if j != i and n[1] > start - NEARBY and n[0] < end + NEARBY]


def company(notes: list[list[float]], i: int) -> float:
    """Seconds of the notes around one that are also near it in pitch."""
    return sum(n[1] - n[0] for n in neighbours(notes, i) if abs(n[2] - notes[i][2]) <= COMPANY)


def usual(notes: list[list[float]], i: int) -> float | None:
    """The middle of the notes sung around one, by time."""
    near = sorted((n[2], n[1] - n[0]) for n in neighbours(notes, i))
    if not near:
        return None
    passed = np.cumsum([length for _, length in near])
    return near[int(np.searchsorted(passed, passed[-1] / 2))][0]


def seconds_at(song: dict, beat: float) -> float:
    """The second a beat starts, or the middle of one."""
    beats, whole = song["beats"], int(beat)
    start = beats[whole] if whole < len(beats) else song["duration"]
    if beat == whole:
        return start
    return (start + (beats[whole + 1] if whole + 1 < len(beats) else song["duration"])) / 2


def spans(song: dict, chords: list[dict]) -> list[tuple[float, float, dict]]:
    """When each chord sounds, in seconds."""
    starts = [seconds_at(song, c["beat"]) for c in chords] + [song["duration"]]
    return list(zip(starts, starts[1:], chords))


def tidy(notes: list[list[float]], song: dict) -> list[dict]:
    """The melody written in the key and the chords the song has now, so it follows the corrections."""
    sounding = spans(song, song["chords"])

    def foreign(start: float, end: float, note: int) -> bool:
        beat = max(0, int(np.searchsorted(song["beats"], (start + end) / 2, "right")) - 1)
        if in_key(note, key_at(song["keys"], beat)):
            return False
        return not any(end > a and start < b and c["root"] is not None and (note - c["root"]) % 12 in QUALITIES[c["quality"]][1]
                       for a, b, c in sounding)

    out = [list(n) for n in notes]
    i = 0
    while i < len(out):
        start, end, note, lean = out[i]
        if foreign(start, end, note):
            before = out[i - 1] if i and start - out[i - 1][1] < TOUCHING else None
            after = out[i + 1] if i + 1 < len(out) and out[i + 1][0] - end < TOUCHING else None
            near = [(abs(n[2] - note), n[0] - n[1], side) for side, n in enumerate((before, after))
                    if n and abs(n[2] - note) <= 2 and not foreign(*n[:3])]
            if end - start < ORNAMENT and near:
                if min(near)[2] == 0:
                    before[1] = end
                else:
                    after[0] = start
                del out[i]
                continue
            other = note + (1 if lean > 0 else -1)
            if abs(lean) > LEANING and not foreign(start, end, other):
                out[i][2] = other
                if before and before[2] == other:  # it was that same note, a little out of tune
                    before[1] = end
                    del out[i]
                    i -= 1
                if after and after[2] == other:
                    out[i][1] = after[1]
                    del out[i + 1]
        i += 1
    return [{"start": start, "end": end, "note": note} for start, end, note, _ in out]


def keep(path: Path, notes: list[list[float]]) -> None:
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(notes), "utf-8")
    swap(draft, path)  # another request may be reading the ones there were


def load(path: Path) -> list[list[float]] | None:
    """Nothing if the voice was not listened to yet, or if a power cut or a cloud service left the file damaged: it can be listened to again."""
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return None
