"""Make practice songs whose chords are known, to train the network in chordmaker/refine.py.

Each song is random: chords, instruments, tempo, voicings, melody. It goes through MP3 and the app's own analysis,
so the network learns from what the app really hears. Real recordings with maj7, m7b5, dim or aug marked are scarce.

    sudo apt install fluidsynth fluid-soundfont-gm
    pip install pretty_midi
    python tools/practice_songs.py songs.pkl
"""
import pickle
import random
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import imageio_ffmpeg
import pretty_midi

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from chordmaker import notes  # noqa: E402
from chordmaker.audio import SAMPLE_RATE, decode  # noqa: E402
from chordmaker.chords import ChordRecognizer, per_beat  # noqa: E402

SOUNDFONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
JAZZ_SEEDS = [first + i for first in (1000, 2000, 3000, 4000) for i in range(130)]
POP_SEEDS = [first + i for first in (5000, 6000, 7000, 8000) for i in range(130)]

TONES = {
    "maj": (0, 4, 7), "min": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10),
    "hdim7": (0, 3, 6, 10), "dim": (0, 3, 6), "dim7": (0, 3, 6, 9), "aug": (0, 4, 8), "maj6": (0, 4, 7, 9),
    "min6": (0, 3, 7, 9), "minmaj7": (0, 3, 7, 11), "sus4": (0, 5, 7), "sus2": (0, 2, 7),
}
HOW_OFTEN = [5, 5, 5, 7, 5, 7, 4, 5, 6, 4, 4, 2, 3, 1]  # in the order of TONES, for chords outside a progression
TENSIONS = {"maj": [2], "min": [2], "7": [2, 9, 1, 8, 6], "maj7": [2, 9, 6], "min7": [2, 5], "hdim7": [5, 2], "maj6": [2],
            "min6": [2], "minmaj7": [2], "sus4": [10, 2], "dim7": [], "dim": [], "aug": [10], "sus2": []}
MAJOR_SCALE = (0, 2, 4, 5, 7, 9, 11)

JAZZ = ["2min7 7:7 0maj7 9min7", "2min7 7:7 0maj7 0maj6", "2hdim7 7:7 0min7 0min6", "2hdim7 7:7 0min 0minmaj7",
        "0maj7 1dim7 2min7 7:7", "0maj 0aug 0maj6 0:7", "5maj7 6dim7 0maj 9:7", "0maj 7maj 9min 5maj",
        "0maj7 4min7 5maj7 5min6", "9min7 2:7 7sus4 7:7", "5maj 7sus4 7maj 0maj", "6hdim7 11:7 4min7 9min7",
        "0maj 11dim 9min 7aug", "0min 8maj 3maj 10maj", "0maj7 5maj7 0maj7 5maj7", "0min 11aug 3maj 9hdim7",
        "7aug 0maj7 4dim 5maj", "2min 4dim 5maj 7:7"]
POP = ["0maj 7maj 9min 5maj", "5maj 7maj 0maj 0maj", "9min 5maj 0maj 7maj", "2min 7maj 0maj 9min",
       "5maj 7sus4 7maj 0maj", "0maj 5maj 7maj 5maj", "0min 8maj 3maj 10maj", "0maj 4min 5maj 7maj",
       "2min7 7maj 0maj 5maj7", "2maj 7maj 0maj 0sus4", "9min 7maj 5maj 4:7", "5maj 5min 0maj 9:7"]

# General MIDI instruments
CHORD_SOUNDS = [0, 1, 2, 4, 5, 6, 11, 16, 17, 19, 24, 25, 26, 27, 28, 48, 49, 50, 51, 52, 61, 80, 88, 89, 90, 92]
BASS_SOUNDS = [32, 33, 34, 35, 36, 37, 38, 39, 43]
MELODY_SOUNDS = [52, 53, 54, 56, 60, 64, 65, 66, 68, 71, 73, 75, 22, 26, 40, 81]


def parse(progression: str) -> list[tuple[int, str]]:
    out = []
    for word in progression.split():
        digits = 2 if word[:2] in ("10", "11") else 1
        out.append((int(word[:digits]), word[digits:].lstrip(":")))
    return out


JAZZ, POP = [parse(p) for p in JAZZ], [parse(p) for p in POP]


def compose(seed: int, pop: bool):
    """A MIDI song, its beats, the (root, quality, bass) on each beat, and its length.

    The pop batch adds plain triads, ringing notes and a melody that leaves the chord more often,
    so that the network does not learn to see a seventh everywhere.
    """
    r = random.Random(seed)
    tempo = r.uniform(58, 150)
    beat = 60 / tempo
    simple = pop and r.random() < 0.45
    key = r.randrange(12)
    chords, wanted = [], int(tempo)
    while sum(length for *_, length in chords) < wanted:
        if simple and r.random() < 0.9:
            for degree, quality in r.choice(POP):
                chords.append(((key + degree) % 12, quality, r.choice((2, 4, 4))))
        elif r.random() < 0.6:
            for degree, quality in r.choice(JAZZ) * r.choice((1, 2)):
                chords.append(((key + degree) % 12, quality, r.choice((2, 4, 4) if tempo > 85 else (1, 2, 2, 4))))
        else:
            chords.append((r.randrange(12), r.choices(list(TONES), HOW_OFTEN)[0], r.choice((1, 2, 4))))
        if r.random() < 0.05:
            key = (key + r.choice((1, 2, 5))) % 12

    midi = pretty_midi.PrettyMIDI(initial_tempo=tempo)
    layers = [pretty_midi.Instrument(r.choice(CHORD_SOUNDS)) for _ in range(r.choice((1, 1, 2, 2, 3)))]
    bass = pretty_midi.Instrument(r.choice(BASS_SOUNDS)) if r.random() < 0.85 else None
    melody = pretty_midi.Instrument(r.choice(MELODY_SOUNDS)) if r.random() < (0.8 if pop else 0.7) else None
    drums = pretty_midi.Instrument(0, is_drum=True) if r.random() < 0.65 else None
    styles = [r.choice(("hold", "beat", "arpeggio", "comp")) for _ in layers]
    melody_volume = r.randint(55, 115 if pop else 105)
    ringing = r.choice((0, 0, 0.3, 0.8)) if pop else 0
    off_chord = r.choice((0.1, 0.3, 0.45)) if pop else 0.15
    centres = [r.randint(55, 68) for _ in layers]
    colour = r.choice((0, 0, 0.3, 0.7))
    walking = r.random() < 0.3
    busy = r.random()

    def play(instrument, pitch, start, end, volume):
        velocity = int(max(1, min(127, volume + r.randint(-10, 10))))
        instrument.notes.append(pretty_midi.Note(velocity, int(pitch), max(0, start + r.gauss(0, 0.008)), max(start + 0.05, end)))

    now, beats, truth = 0.3, [], []
    for root, quality, length in chords:
        tones = [(root + step) % 12 for step in TONES[quality]]
        low = r.choice(tones[1:]) if r.random() < 0.12 else root
        for i, (layer, style) in enumerate(zip(layers, styles)):
            used = tones + [(root + step) % 12 for step in TENSIONS[quality][:3] if r.random() < colour * 0.5]
            if bass and r.random() < 0.25 and len(used) > 3:
                used.remove(root)
            fifth = (root + 7) % 12
            if quality in ("maj", "min", "7", "maj7", "min7") and len(used) > 3 and r.random() < 0.3 and fifth in used:
                used.remove(fifth)
            pitches = []
            for tone in used:
                near = [p for p in range(centres[i] - 12, centres[i] + 13) if p % 12 == tone]
                pitches.append(r.choice(near))
                if r.random() < 0.25:
                    pitches.append(r.choice(near))
            if not bass and i == 0:
                pitches.append(min(p for p in range(36, 60) if p % 12 == low))
            pitches = sorted(set(pitches))
            volume = r.randint(55, 95)
            if style == "hold":
                for p in pitches:
                    play(layer, p, now, now + length * beat * 0.98 + (ringing * beat * r.random() if pop else 0), volume)
            elif style == "beat":
                for b in range(length):
                    for p in pitches:
                        play(layer, p, now + b * beat, now + (b + 0.9) * beat, volume)
            elif style == "arpeggio":
                for k in range(length * 2):
                    end = min(length * beat, (k + r.choice((1, 3))) * beat / 2)
                    play(layer, pitches[k % len(pitches)], now + k * beat / 2, now + end, volume)
            else:
                for b in range(length):
                    if b == 0 or r.random() < 0.5:
                        late = r.choice((0, 0, 0.5)) if b else 0
                        for p in pitches:
                            play(layer, p, now + (b + late) * beat, now + (b + late + r.choice((0.4, 0.9))) * beat, volume)
        if bass:
            lowest = min(p for p in range(r.choice((28, 33)), 52) if p % 12 == low)
            for b in range(length):
                step = r.choice(tones + [(low + 7) % 12])
                pitch = lowest if b == 0 or not walking else min(p for p in range(28, 52) if p % 12 == step)
                if b == 0 or walking or r.random() < 0.5:
                    if b or walking:
                        end = now + (b + (0.95 if walking else r.choice((0.5, 1)))) * beat
                    else:
                        end = now + length * beat * 0.95 * r.choice((0.5, 1))
                    play(bass, pitch, now + b * beat, end, r.randint(75, 110))
        if melody:
            k = 0
            while k < length * 2:
                half_beats = r.choice((1, 1, 2, 3))
                if r.random() < 0.35 + busy * 0.4:
                    on_chord = r.random() < 1 - off_chord
                    tone = r.choice(tones + [(root + step) % 12 for step in TENSIONS[quality]] if on_chord
                                    else [(key + step) % 12 for step in MAJOR_SCALE])
                    pitch = r.choice([p for p in range(62, 86) if p % 12 == tone])
                    play(melody, pitch, now + k * beat / 2, now + (k + half_beats) * beat / 2, melody_volume)
                k += half_beats
        for b in range(length):
            beats.append(now + b * beat)
            truth.append((root, quality, low))
            if drums:
                for offset in (0, 0.5):
                    play(drums, 42, now + (b + offset) * beat, now + (b + offset) * beat + 0.1, 70)
                play(drums, 36 if len(beats) % 2 else 38, now + b * beat, now + b * beat + 0.1, 95)
        now += length * beat
    midi.instruments += [i for i in (*layers, bass, melody, drums) if i]
    return midi, beats, truth, now


recognizer = None


def heard(job: tuple[int, bool]):
    """What the app hears in one song: BTC's opinion and the loudness of each note, per beat."""
    global recognizer
    recognizer = recognizer or ChordRecognizer()
    seed, pop = job
    midi, beats, truth, length = compose(seed, pop)
    r = random.Random(seed)
    with tempfile.TemporaryDirectory() as folder:
        mid, wav, mp3 = (f"{folder}/song.{kind}" for kind in ("mid", "wav", "mp3"))
        midi.write(mid)
        subprocess.run(["fluidsynth", "-ni", "-q", "-r", str(SAMPLE_RATE), "-g", "0.5", "-F", wav, "-T", "wav", SOUNDFONT, mid],
                       check=True, capture_output=True)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-i", wav,
                        "-b:a", r.choice(("96k", "128k", "192k")), mp3], check=True)
        samples = decode(Path(mp3))[:int((length + 0.2) * SAMPLE_RATE)]
    beats = [max(0, t + r.gauss(0, 0.02)) for t in beats]  # the app does not place beats perfectly either
    scores, loud = per_beat(recognizer.log_probs(samples), beats), notes.loudness(samples, beats)
    return scores.astype("float32"), loud.astype("float32"), truth


if __name__ == "__main__":
    jobs = [(seed, False) for seed in JAZZ_SEEDS] + [(seed, True) for seed in POP_SEEDS]
    with Pool() as pool:
        songs = pool.map(heard, jobs, chunksize=2)
    Path(sys.argv[1]).write_bytes(pickle.dumps(songs))
    print(len(songs), "songs,", sum(len(truth) for *_, truth in songs), "beats")
