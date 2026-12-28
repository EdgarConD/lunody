"""Writes down what a voice says or sings: Qwen3-ASR, run on the processor without its own libraries."""
import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import onnxruntime as ort

from . import nets

RATE = 16000
FFT, STEP, MELS = 400, 160, 128
LAYERS, HEADS, WIDTH = 28, 8, 128  # of its memory of what it has read
ROOM = 648  # tokens it can hold of each piece: 13 for each second it hears, and what it writes
AT_ONCE = 3  # pieces it writes at the same time. For each word it goes through its two gigabytes, and once does for all of them. Each piece needs 150 MB
LONGEST = 28  # seconds it hears at once
PER_SECOND = 9  # tokens nobody sings faster than
TURN, OVER, SOUND, SOUND_ENDS, HEARD, TEXT, END = 151644, 151645, 151669, 151670, 151676, 151704, 151643
STUCK, CYCLE = 32, 8  # it is going round in circles if its last tokens only repeat a short cycle


def letters_of_bytes() -> dict[str, int]:
    """The vocabulary writes each byte as a character that can be printed. This is the way back, the same as in GPT-2."""
    plain = [*range(33, 127), *range(161, 173), *range(174, 256)]
    rest = [byte for byte in range(256) if byte not in plain]
    return {**{chr(b): b for b in plain}, **{chr(256 + i): b for i, b in enumerate(rest)}}


class Writer:
    """It takes over two gigabytes of memory, so it is made for each song and let go."""

    def __init__(self, folder: Path):
        import librosa  # slow to import

        self.words = json.loads((folder / "tokenizer.json").read_text("utf-8"))["model"]["vocab"]
        self.pieces = {number: piece for piece, number in self.words.items()}
        self.bytes = letters_of_bytes()
        self.ears = nets.at(folder / "encoder.int4.onnx")
        self.mind = nets.at(folder / "decoder_gqa.int4.onnx")
        self.width = self.mind.get_inputs()[0].shape[2]
        self.meanings = np.memmap(folder / "embed_tokens.bin", np.float16, "r").reshape(-1, self.width)
        self.memory = {f"{i}.{part}": np.zeros((AT_ONCE, HEADS, ROOM, WIDTH), np.float32) for i in range(LAYERS) for part in ("key", "value")}
        self.places = [self.lend(slice(at, at + 1)) for at in range(AT_ONCE)]
        self.whole = self.lend(slice(None))
        self.mel = librosa.filters.mel(sr=RATE, n_fft=FFT, n_mels=MELS, fmin=0, fmax=RATE / 2)

    def write(self, voices: Iterable[np.ndarray], language: str, tell: Callable[[int], None] = lambda done: None) -> list[str]:
        """The words in each piece of sound at 16 kHz, of up to `LONGEST` seconds. Without its language it often takes the voice for English, and translates.

        `tell` gets how many pieces are finished, every time it writes a word."""
        waiting, going, texts = list(enumerate(voices)), {}, {}
        count = len(waiting)
        while waiting or going:
            for place in range(AT_ONCE):
                if place not in going and waiting:
                    number, voice = waiting.pop(0)
                    going[place] = self.read(number, voice, language, place)
                    tell(len(texts))
            for place, piece in list(going.items()):
                if piece.ended():
                    texts[piece.number] = self.spelled(piece.said)
                    del going[place]
            if going:
                self.step(going)
            tell(len(texts))
        return [texts[number] for number in range(count)]

    def read(self, number: int, voice: np.ndarray, language: str, place: int) -> "Piece":
        """Hears a piece, and thinks of its first word."""
        heard = self.ears.run(None, {"mel": self.spectrum(voice)})[0][0]
        line = self.words["Ċ"]
        before = [TURN, self.words["system"], line, OVER, line, TURN, self.words["user"], line, SOUND]
        prompt = [*before, *[HEARD] * len(heard), SOUND_ENDS, OVER, line, TURN, self.words["assistant"], line,
                  self.words["language"], self.words[f"Ġ{language}"], TEXT]
        given = self.meanings[prompt].astype(np.float32)
        given[len(before):len(before) + len(heard)] = heard
        first = self.next(given[None], [len(prompt)], self.places[place])[0]
        return Piece(number, len(prompt), min(ROOM - len(prompt), 10 + int(len(voice) / RATE * PER_SECOND)), first)

    def step(self, going: dict[int, "Piece"]) -> None:
        """Adds a word to each piece. A place without one goes through the same sums, for nothing."""
        given = np.zeros((AT_ONCE, 1, self.width), np.float32)
        read = [1] * AT_ONCE
        for place, piece in going.items():
            piece.said.append(piece.token)
            given[place] = self.meanings[piece.token]
            read[place] = piece.start + len(piece.said)
        found = self.next(given, read, self.whole)
        for place, piece in going.items():
            piece.token = found[place]

    def next(self, given: np.ndarray, read: list[int], memory: dict[str, ort.OrtValue]) -> list[int]:
        """What it writes in each piece after reading some more, up to `read` tokens. Its memory is one place that every step adds to."""
        count = given.shape[1]
        step = self.mind.io_binding()
        for name, value in (("input_embeds", given), ("position_ids", np.array([range(end - count, end) for end in read])), ("num_logits_to_keep", np.array([1])),
                            ("seqlens_k", np.array(read, np.int32) - 1), ("total_sequence_length", np.array(max(read), np.int32))):
            step.bind_cpu_input(name, value)
        for name, place in memory.items():
            step.bind_ortvalue_input(f"past_key_values.{name}", place)
            step.bind_ortvalue_output(f"present.{name}", place)
        step.bind_output("next_tokens")
        self.mind.run_with_iobinding(step)
        return step.get_outputs()[-1].numpy()[:, -1].tolist()

    def lend(self, places: slice) -> dict[str, ort.OrtValue]:
        """The memory of some of the pieces, for the network to write on."""
        return {name: ort.OrtValue.ortvalue_from_numpy(place[places]) for name, place in self.memory.items()}

    def spelled(self, said: list[int]) -> str:
        return bytes(self.bytes[c] for t in said for c in self.pieces.get(t, "")).decode("utf-8", "ignore").strip()

    def spectrum(self, voice: np.ndarray) -> np.ndarray:
        padded = np.pad(voice, FFT // 2, mode="reflect")
        starts = np.arange(len(voice) // STEP) * STEP
        window = np.hanning(FFT + 1)[:-1]
        power = np.abs(np.fft.rfft(padded[starts[:, None] + np.arange(FFT)] * window)) ** 2
        mel = np.log10(np.maximum(power @ self.mel.T, 1e-10)).T
        return ((np.maximum(mel, mel.max() - 8) + 4) / 4).astype(np.float32)[None]


@dataclass
class Piece:
    """What it has written of a piece, and the next word."""
    number: int
    start: int  # tokens it read before writing
    most: int  # tokens it may write
    token: int
    said: list[int] = field(default_factory=list)

    def ended(self) -> bool:
        return self.token in (OVER, END) or len(self.said) >= self.most or going_round(self.said)


def going_round(said: list[int]) -> bool:
    last = said[-STUCK:]
    return len(last) == STUCK and any(last[cycle:] == last[:-cycle] for cycle in range(1, CYCLE + 1))
