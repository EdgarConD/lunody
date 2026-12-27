"""Finds when each word is sung: how much the voice sounds like each letter at every moment, and the best way to lay the words over it."""
import unicodedata
from pathlib import Path

import numpy as np

from . import nets
from .work import side_by_side
from .writer import RATE

FRAME = 0.02  # seconds
HOP = round(RATE * FRAME)
PIECE, MARGIN = 20, 2  # seconds heard at once, and the ones added on each side
FIRST, EACH, SHORT = 400, 320, 100  # samples in a frame, and from one to the next, and the frames that the ears hear at once
BLANK = 0
FAINT = -12.0  # how little a letter that is not heard may count, as a logarithm


def alphabet(folder: Path) -> dict[str, int]:
    rows = (line.rsplit(" ", 1) for line in (folder / "tokens.txt").read_text("utf-8").split("\n") if line)
    return {letter: int(number) for letter, number in rows}


def listen(folder: Path, voice: np.ndarray, tell=lambda part: None) -> dict[str, np.ndarray]:
    """For every 20 ms, how likely each letter is, as a logarithm. The letters that are never heard are left out, which makes it small enough to keep."""
    ears, net = (nets.Net(nets.MODELS / f"{name}.onnx", weights=folder) for name in ("placer_ears", "placer"))
    voice = ((voice - voice.mean()) / (voice.std() + 1e-7)).astype(np.float32)

    def hear(start: int) -> tuple[np.ndarray, np.ndarray]:
        first, end = max(0, start - MARGIN * RATE), min(len(voice), start + PIECE * RATE)
        piece = voice[None, first:end + MARGIN * RATE]
        frames = (piece.shape[1] - FIRST) // EACH + 1
        heard = [ears.hear(x=piece[:, at * EACH: (min(at + SHORT, frames) - 1) * EACH + FIRST])[0] for at in range(0, frames, SHORT)]
        scores = net.hear(heard=np.concatenate(heard, 1))[0][0]
        scores -= np.logaddexp.reduce(scores, 1, keepdims=True)
        wanted = (start - first) // HOP + np.arange((end - start) // HOP)
        scores = scores[np.minimum(wanted, len(scores) - 1)]
        return scores.astype(np.float16), scores.max(0)

    parts, best = [], []
    starts = range(0, len(voice), PIECE * RATE)
    for start, (part, top) in zip(starts, side_by_side(hear, starts)):
        parts.append(part)
        best.append(top)
        tell(min(1, (start + PIECE * RATE) / len(voice)))
    kept = np.flatnonzero(np.max(best, 0) > FAINT / 2)
    kept = np.union1d(kept, [BLANK])
    return {"letters": kept, "scores": np.concatenate([part[:, kept] for part in parts])}


def spelled(heard: dict[str, np.ndarray], letters: dict[str, int]) -> str:
    """The letters as they sound, with mistakes, but without a language in mind."""
    names = {number: letter for letter, number in letters.items()}
    best = heard["letters"][heard["scores"].argmax(1)]
    return "".join(names[b] for i, b in enumerate(best) if b != BLANK and (i == 0 or b != best[i - 1]))


def known(word: str, letters: dict[str, int]) -> list[int]:
    """The letters of a word that the model knows."""
    out = []
    for letter in unicodedata.normalize("NFC", word):
        if unicodedata.category(letter)[0] not in "LMN":
            continue
        plain = unicodedata.normalize("NFD", letter)[0]
        found = next((letters[one] for one in (letter.lower(), letter.upper(), letter, plain.lower(), plain.upper()) if one in letters), None)
        if found is not None:
            out.append(found)
    return out


def place(scores: np.ndarray, order: np.ndarray, words: list[list[int]]) -> list[tuple[float, float]]:
    """Start and end of every word, in frames, in the order they are given. `order` says which letter is in each column of `scores`."""
    column = {int(letter): i for i, letter in enumerate(order)}
    spots = [column.get(letter, -1) for word in words for letter in word]
    total = len(scores)
    if not spots or total <= len(spots) + sum(a == b for a, b in zip(spots, spots[1:])):
        return spread([None] * len(words), total)
    firsts, lasts = lay(np.column_stack([scores.astype(np.float32), np.full(total, FAINT, np.float32)]), np.array(spots), column[BLANK])
    out, at = [], 0
    for word in words:
        out.append((float(firsts[at]), float(lasts[at + len(word) - 1])) if word else None)
        at += len(word)
    return spread(out, total)


def spread(found: list[tuple[float, float] | None], total: int) -> list[tuple[float, float]]:
    """Words without a letter to listen for, like a number, share the time between their neighbours."""
    out = list(found)
    at = 0
    while at < len(out):
        if out[at] is None:
            end = next((i for i in range(at, len(out)) if out[i] is not None), len(out))
            left, right = out[at - 1][1] if at else 0.0, out[end][0] if end < len(out) else float(total)
            step = max(0.0, right - left) / (end - at)
            out[at:end] = [(left + step * i, left + step * (i + 1)) for i in range(end - at)]
            at = end
        at += 1
    return out


def lay(scores: np.ndarray, spots: np.ndarray, blank: int) -> tuple[np.ndarray, np.ndarray]:
    """The likeliest path through all the letters in order, with silence allowed between them (Viterbi over CTC)."""
    states = np.full(2 * len(spots) + 1, blank)
    states[1::2] = spots
    jumps = np.zeros(len(states), bool)  # from a letter straight to the next, unless they are the same one
    jumps[3::2] = states[3::2] != states[1:-2:2]
    worst = np.float32(-1e9)
    best = np.full(len(states), worst, np.float32)
    best[:2] = scores[0, states[:2]]
    came = np.zeros((len(scores), len(states)), np.uint8)
    one, two = np.empty_like(best), np.empty_like(best)
    for t in range(1, len(scores)):
        one[0], one[1:] = worst, best[:-1]
        two[:2], two[2:] = worst, np.where(jumps[2:], best[:-2], worst)
        ways = np.stack([best, one, two])
        came[t] = ways.argmax(0)
        best = np.take_along_axis(ways, came[t][None].astype(int), 0)[0] + scores[t, states]
    state = len(states) - (1 if best[-1] >= best[-2] else 2)
    firsts, lasts = np.zeros(len(spots)), np.zeros(len(spots))
    for t in range(len(scores) - 1, -1, -1):
        if state % 2:
            letter = state // 2
            firsts[letter] = t
            lasts[letter] = lasts[letter] or t + 1
        state -= int(came[t, state])
    return firsts, lasts
