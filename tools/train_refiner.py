"""Train chordmaker/models/refiner.npz, the network in chordmaker/refine.py. Takes about a minute, without a graphics card.

    python tools/practice_songs.py songs.pkl
    pip install torch
    python tools/train_refiner.py songs.pkl path/to/GuitarSet

GuitarSet (https://zenodo.org/records/3371780, CC BY 4.0) needs annotation.zip unpacked in ann/ and audio_mono-mic.zip in mic/.
Only players 00, 01 and 02 are used, so that 03, 04 and 05 can measure the result.
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from chordmaker import notes  # noqa: E402
from chordmaker.audio import decode  # noqa: E402
from chordmaker.beats import BeatTracker  # noqa: E402
from chordmaker.chords import QUALITIES, ChordRecognizer, per_beat  # noqa: E402
from chordmaker.refine import KINDS, features  # noqa: E402

GUITARSET_WEIGHT = 0.5
ROUNDS, BATCH, HIDDEN, RATE = 6, 512, 64, 2e-3
NOTE = dict(zip("CDEFGAB", (0, 2, 4, 5, 7, 9, 11)))
SIMPLER = {"9": "7", "11": "7", "13": "7", "7(#9)": "7", "7(b9)": "7", "7(13)": "7", "maj9": "maj7", "maj7(11)": "maj7",
           "maj7(9)": "maj7", "min9": "min7", "min11": "min7", "min7(11)": "min7", "hdim7(11)": "hdim7", "maj(9)": "maj",
           "maj(2)": "maj", "sus4(b7)": "sus4"}


class Network(nn.Module):
    def __init__(self, size: int):
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(size, HIDDEN), nn.ReLU(), nn.Dropout(0.2), nn.Linear(HIDDEN, HIDDEN), nn.ReLU(),
                                    nn.Dropout(0.2), nn.Linear(HIDDEN, KINDS))
        nn.init.zeros_(self.layers[-1].weight)  # start by agreeing with BTC
        nn.init.zeros_(self.layers[-1].bias)
        self.trust = nn.Parameter(torch.tensor(1.0))

    def forward(self, x):
        return (self.trust * 4 * x[..., :KINDS] + self.layers(x)).flatten(1)


def pack(songs, weight: float):
    inputs, answers = [], []
    for log_probs, loud, truth in songs:
        known = [i for i, chord in enumerate(truth) if chord]
        inputs.append(features(log_probs, loud)[known].astype("float32"))
        answers += [truth[i][0] * KINDS + QUALITIES.index(truth[i][1]) for i in known]
    return torch.tensor(np.concatenate(inputs)), torch.tensor(answers), torch.full((len(answers),), weight)


def train(inputs, answers, weights, seed: int) -> Network:
    torch.manual_seed(seed)
    network = Network(inputs.shape[2])
    optimizer = torch.optim.AdamW(network.parameters(), lr=RATE, weight_decay=1e-3)
    steps = ROUNDS * (len(answers) // BATCH + 1)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, RATE * 2, total_steps=steps)
    for _ in range(ROUNDS):
        for batch in torch.randperm(len(answers)).split(BATCH):
            wrong = nn.functional.cross_entropy(network(inputs[batch]), answers[batch], reduction="none", label_smoothing=0.05)
            optimizer.zero_grad()
            (wrong * weights[batch]).mean().backward()
            optimizer.step()
            schedule.step()
    return network.eval()


def guitarset(folder: Path):
    """The accompaniments of the first three players, with the chord that fills most of each beat."""
    tracker, recognizer = BeatTracker(), ChordRecognizer()
    for path in sorted((folder / "ann").glob("0[0-2]_*_comp.jams")):
        samples = decode(folder / "mic" / f"{path.stem}_mic.wav")
        beats, *_ = tracker.track(samples)
        played = [a["data"] for a in json.loads(path.read_text())["annotations"] if a["namespace"] == "chord"][1]
        truth = [chord_between(played, start, end) for start, end in zip(beats, beats[1:] + [len(samples) / 22050])]
        yield per_beat(recognizer.log_probs(samples), beats), notes.loudness(samples, beats), truth


def chord_between(played: list[dict], start: float, end: float) -> tuple[int, str] | None:
    def shared(chord):
        return min(end, chord["time"] + chord["duration"]) - max(start, chord["time"])

    chord = max(played, key=shared)
    if shared(chord) < 0.6 * (end - start) or ":" not in chord["value"]:
        return None
    root, quality = chord["value"].split("/")[0].split(":")
    quality = SIMPLER.get(quality, quality)
    if quality not in QUALITIES:
        return None
    return (NOTE[root[0]] + root.count("#") - root.count("b")) % 12, quality


if __name__ == "__main__":
    practice = pickle.loads(Path(sys.argv[1]).read_bytes())
    packs = [pack(practice, 1.0), pack(guitarset(Path(sys.argv[2])), GUITARSET_WEIGHT)]
    data = [torch.cat(parts) for parts in zip(*packs)]
    networks = [train(*data, seed) for seed in range(3)]  # three opinions are steadier than one

    def stacked(name, scale=1.0):
        return np.stack([(dict(n.named_parameters())[name] * scale).detach().numpy().T for n in networks]).astype("float32")

    out = Path(__file__).resolve().parent.parent / "chordmaker" / "models" / "refiner.npz"
    np.savez_compressed(out, w0=stacked("layers.0.weight"), b0=stacked("layers.0.bias"), w1=stacked("layers.3.weight"),
                        b1=stacked("layers.3.bias"), w2=stacked("layers.6.weight"), b2=stacked("layers.6.bias"),
                        trust=stacked("trust", 4))
    print(len(data[1]), "beats,", out)
