"""Writes down what a voice says or sings: Qwen3-ASR, run on the processor without its own libraries."""
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort

RATE = 16000
FFT, STEP, MELS = 400, 160, 128
LAYERS, HEADS, WIDTH = 28, 8, 128  # of its memory of what it has read
ROOM = 800  # tokens it can hold: 13 for each second it hears, and what it writes
LONGEST = 28  # seconds it hears at once
PER_SECOND = 9  # tokens nobody sings faster than
TURN, OVER, SOUND, SOUND_ENDS, HEARD, TEXT, END = 151644, 151645, 151669, 151670, 151676, 151704, 151643
STUCK, CYCLE = 32, 8  # it is going round in circles if its last tokens only repeat a short cycle


def letters_of_bytes() -> dict[str, int]:
    """The vocabulary writes each byte as a character that can be printed. This is the way back, the same as in GPT-2."""
    plain = [*range(33, 127), *range(161, 173), *range(174, 256)]
    rest = [byte for byte in range(256) if byte not in plain]
    return {**{chr(b): b for b in plain}, **{chr(256 + i): b for i, b in enumerate(rest)}}


def quiet(session_file: Path) -> ort.InferenceSession:
    options = ort.SessionOptions()
    options.log_severity_level = 3
    return ort.InferenceSession(str(session_file), options, providers=["CPUExecutionProvider"])


class Writer:
    """It takes over two gigabytes of memory, so it is made for each song and let go."""

    def __init__(self, folder: Path):
        import librosa  # slow to import

        self.words = json.loads((folder / "tokenizer.json").read_text("utf-8"))["model"]["vocab"]
        self.pieces = {number: piece for piece, number in self.words.items()}
        self.bytes = letters_of_bytes()
        self.ears = quiet(folder / "encoder.int4.onnx")
        self.mind = quiet(folder / "decoder_gqa.int4.onnx")
        self.width = self.mind.get_inputs()[0].shape[2]
        self.meanings = np.memmap(folder / "embed_tokens.bin", np.float16, "r").reshape(-1, self.width)
        self.memory = {f"{i}.{part}": ort.OrtValue.ortvalue_from_numpy(np.zeros((1, HEADS, ROOM, WIDTH), np.float32))
                       for i in range(LAYERS) for part in ("key", "value")}
        self.mel = librosa.filters.mel(sr=RATE, n_fft=FFT, n_mels=MELS, fmin=0, fmax=RATE / 2)

    def write(self, voice: np.ndarray, language: str) -> str:
        """The words in up to `LONGEST` seconds of sound at 16 kHz. Without its language it often takes the voice for English, and translates."""
        heard = self.ears.run(None, {"mel": self.spectrum(voice)})[0][0]
        line = self.words["Ċ"]
        before = [TURN, self.words["system"], line, OVER, line, TURN, self.words["user"], line, SOUND]
        prompt = [*before, *[HEARD] * len(heard), SOUND_ENDS, OVER, line, TURN, self.words["assistant"], line,
                  self.words["language"], self.words[f"Ġ{language}"], TEXT]
        given = self.meanings[prompt].astype(np.float32)
        given[len(before):len(before) + len(heard)] = heard
        said, read = [], len(prompt)
        most = min(ROOM - read, 10 + int(len(voice) / RATE * PER_SECOND))
        token = self.next(given, 0)
        while token not in (OVER, END) and len(said) < most and not going_round(said):
            said.append(token)
            token = self.next(self.meanings[[token]].astype(np.float32), read)
            read += 1
        return bytes(self.bytes[c] for t in said for c in self.pieces.get(t, "")).decode("utf-8", "ignore").strip()

    def next(self, given: np.ndarray, read: int) -> int:
        """What it writes after reading some more. Its memory is one place that every step adds to."""
        count = len(given)
        step = self.mind.io_binding()
        for name, value in (("input_embeds", given[None]), ("position_ids", np.arange(read, read + count)[None]), ("num_logits_to_keep", np.array([1])),
                            ("seqlens_k", np.array([read + count - 1], np.int32)), ("total_sequence_length", np.array(read + count, np.int32))):
            step.bind_cpu_input(name, value)
        for name, place in self.memory.items():
            step.bind_ortvalue_input(f"past_key_values.{name}", place)
            step.bind_ortvalue_output(f"present.{name}", place)
        step.bind_output("next_tokens")
        self.mind.run_with_iobinding(step)
        return int(step.get_outputs()[-1].numpy()[0, -1])

    def spectrum(self, voice: np.ndarray) -> np.ndarray:
        padded = np.pad(voice, FFT // 2, mode="reflect")
        starts = np.arange(len(voice) // STEP) * STEP
        window = np.hanning(FFT + 1)[:-1]
        power = np.abs(np.fft.rfft(padded[starts[:, None] + np.arange(FFT)] * window)) ** 2
        mel = np.log10(np.maximum(power @ self.mel.T, 1e-10)).T
        return ((np.maximum(mel, mel.max() - 8) + 4) / 4).astype(np.float32)[None]


def going_round(said: list[int]) -> bool:
    last = said[-STUCK:]
    return len(last) == STUCK and any(last[cycle:] == last[:-cycle] for cycle in range(1, CYCLE + 1))
