"""Prepare the recorded sounds that play the chords.

Only needed to regenerate frontend/src/sounds:
    apt install fluidsynth ffmpeg fluid-soundfont-gm
    pip install numpy
    python tools/export_sounds.py path/to/SalamanderGrandPianoV3_44.1khz16bit /usr/share/sounds/sf2/FluidR3_GM.sf2

The piano is the 44.1 kHz, 16-bit version from https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

RATE = 44100
NOTES = range(36, 73, 3)  # every chord fits between them, and none is moved more than a semitone
PIANO_LAYER = 9  # of 16, from the softest touch to the hardest
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
# Program of the sound bank, seconds to keep, and whether it sounds for as long as it is held.
BANK = {"electric": (4, 7.0, False), "guitar": (24, 5.0, False), "organ": (16, 0, True), "strings": (48, 0, True)}
WIDE = {"piano", "strings"}  # the rest are the same on both sides
LOOP_FROM = 1.5  # seconds; the attack is over by then. sound.ts knows this number too
MARGIN = 0.3  # seconds that repeat after the loop, because each browser finds the start of an MP3 at a slightly different place
FADE = 0.4  # seconds

piano, bank = map(Path, sys.argv[1:3])
sounds = Path(__file__).resolve().parent.parent / "frontend" / "src" / "sounds"


def read(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def play(program: int, note: int, seconds: float) -> np.ndarray:
    """A note of the sound bank, dry, held for some seconds."""
    ticks = int(seconds * 960)  # 480 a beat, at 120 beats a minute
    length = bytes([0x80 | ticks >> 14, 0x80 | ticks >> 7 & 0x7F, ticks & 0x7F])
    track = bytes([0, 0xC0, program, 0, 0x90, note, 90]) + length + bytes([0x80, note, 0, 0, 0xFF, 0x2F, 0])
    with tempfile.TemporaryDirectory() as folder:
        midi, wav = Path(folder, "note.mid"), Path(folder, "note.wav")
        midi.write_bytes(b"MThd\0\0\0\6\0\0\0\1\1\xe0MTrk" + len(track).to_bytes(4, "big") + track)
        subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.8", "-r", str(RATE), "-F", wav, bank, midi], check=True, capture_output=True)
        return read(wav)


def from_the_start(sound: np.ndarray, quiet: float = 0.02) -> np.ndarray:
    level = np.abs(sound).max(axis=1)
    sound = sound[max(0, int(np.argmax(level > level.max() * quiet)) - 32):]
    sound[:32] *= np.linspace(0, 1, 32)[:, None]
    return sound


def held_up(sound: np.ndarray) -> np.ndarray:
    """Let what follows the attack fade more slowly, so that a long chord is still heard under a song."""
    step = RATE // 100
    power = np.array([(sound[i:i + 10 * step] ** 2).mean() for i in range(0, len(sound), step)])
    fallen = np.minimum(1, np.sqrt(power / power.max()))
    fallen[:int(np.argmax(power))] = 1
    lift = np.clip(fallen, 1e-3, 1) ** -0.35
    return sound * np.interp(np.arange(len(sound)), np.arange(len(lift)) * step, np.minimum(lift, 4))[:, None].astype(np.float32)


def fade_out(sound: np.ndarray, seconds: float) -> np.ndarray:
    sound = sound[:int(seconds * RATE)]
    tail = min(len(sound), 2 * RATE)
    sound[-tail:] *= np.cos(np.linspace(0, np.pi / 2, tail))[:, None] ** 2
    return sound


def looped(sound: np.ndarray) -> tuple[np.ndarray, float]:
    """A sound that can go back from the end of its loop to the start of it unnoticed, and how long the loop is."""
    start, fade = int(LOOP_FROM * RATE), int(FADE * RATE)
    before = sound[start - fade:start].sum(axis=1)
    shortest = int(2.5 * RATE)
    region = sound[start - fade + shortest:start + shortest + RATE].sum(axis=1)
    size = 2 ** int(np.ceil(np.log2(len(region) + fade)))
    match = np.fft.irfft(np.fft.rfft(region, size) * np.conj(np.fft.rfft(before, size)))[:RATE]
    energy = np.convolve(region ** 2, np.ones(fade), "valid")[:RATE]
    alike = match / np.sqrt(energy * (before ** 2).sum())
    best = int(np.argmax(alike))
    length, r = shortest + best, max(0.0, float(alike[best]))
    end = start + length
    out = sound[:end + int(MARGIN * RATE)].copy()
    up = np.linspace(0, 1, fade)[:, None]
    down = 1 - up
    out[end - fade:end] = (sound[end - fade:end] * down + sound[start - fade:start] * up) / np.sqrt(up ** 2 + down ** 2 + 2 * up * down * r)
    out[end:] = sound[start:start + len(out) - end]
    return out, length / RATE


loops: dict[str, dict[int, float]] = {}
for name in ("piano", *BANK):
    made = {}
    for note in NOTES:
        if name == "piano":
            recorded = read(piano / "44.1khz16bit" / f"{NAMES[note % 12]}{note // 12 - 1}v{PIANO_LAYER}.wav")
            made[note] = fade_out(held_up(from_the_start(recorded)), 8)
            continue
        program, seconds, held = BANK[name]
        sound = from_the_start(play(program, note, seconds or 7), 0.2 if held else 0.02)
        if held:
            made[note], loops.setdefault(name, {})[note] = looped(sound)
        else:
            made[note] = fade_out(held_up(sound), seconds)
    folder = sounds / name
    folder.mkdir(parents=True, exist_ok=True)
    loudest = max(np.abs(sound).max() for sound in made.values())
    for note, sound in made.items():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-ac", "2" if name in WIDE else "1", "-c:a", "libmp3lame", "-q:a", "4", "-map_metadata", "-1", folder / f"{note}.mp3"],
                       input=(sound * (0.8 / loudest)).astype(np.float32).tobytes(), check=True)
(sounds / "loops.json").write_text(json.dumps(loops, indent=1) + "\n")
