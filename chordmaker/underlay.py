"""Where the words of the lyrics go under the bars of the printed chart."""
from bisect import bisect_right
from collections.abc import Callable
from typing import NamedTuple

from . import lettering

ALMOST = 0.12  # seconds: a word sung this close before a beat belongs to it, as on the screen
SIZE = 8.5
APART = 1.0  # between two lines of the lyrics, in letter sizes


class Word(NamedTuple):
    beat: float  # with a fraction when it is sung between two beats
    pieces: lettering.Runs
    first: bool  # it starts a line


def beat_at(beats: list[float], moment: float) -> float:
    at = bisect_right(beats, moment + ALMOST) - 1
    if at < 0:
        return 0
    end = beats[at + 1] if at + 1 < len(beats) else beats[at] + (beats[-1] - beats[0]) / max(1, len(beats) - 1)
    return at + min(max(0, (moment - beats[at]) / max(end - beats[at], 0.01)), 0.99)


def words(lines: list[list[list]], beats: list[float]) -> list[Word]:
    """The lyrics as `lyrics.json` keeps them, by the beat where each word is sung."""
    whole = "".join(text for line in lines for *_, text in line)
    out = [Word(beat_at(beats, start), pieces, i == 0) for line in lines for i, (start, _, text) in enumerate(line)
           if (pieces := lettering.runs(text, bold=False, whole=whole))]
    return sorted(out, key=lambda word: word.beat)


def settle(row: list[Word], place: Callable[[float], float], left: float, right: float, size: float = SIZE) -> list[float] | None:
    """The left edge of each word: where it is sung, or as near as the others let it. Nothing if they do not fit."""
    widths = [lettering.width(word.pieces, size) for word in row]
    apart = [APART * size if word.first else 0 for word in row]  # before each word

    def pushed(spots: list[float], edge: float) -> list[float]:
        """Each word far enough to the right to leave room for the ones before."""
        out = []
        for x, width, gap in zip(spots, widths, apart):
            out.append(max(x, edge + (gap if out else 0)))
            edge = out[-1] + width
        return out

    def pulled(spots: list[float], edge: float) -> list[float]:
        """The same from the end, to the left."""
        out = []
        for x, width, gap in reversed(list(zip(spots, widths, apart))):
            out.append(min(x, edge - width))
            edge = out[-1] - gap
        return out[::-1]
    wanted = [place(word.beat) for word in row]
    # Halfway between both, a crowd of words spreads to its two sides and none ends far from its beat.
    middle = [(a + b) / 2 for a, b in zip(pushed(wanted, left), pulled(wanted, right))]
    out = pulled(pushed(middle, left), right)
    return out if not out or out[0] >= left - 0.1 else None


def astray(row: list[Word], place: Callable[[float], float], spots: list[float]) -> float:
    """How far the worst word ended from where it is sung."""
    return max((abs(place(word.beat) - x) for word, x in zip(row, spots)), default=0)
