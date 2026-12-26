"""The melody of the voice as a standard MIDI file, written on the song's own beats."""
import struct

import numpy as np

from .harmony import numbered_bars
from .translate import tr

QUARTER = 480  # ticks in a beat
LOUDNESS = 90
SHARPS_IN_MAJOR = (0, -5, 2, -3, 4, -1, -6, 1, -4, 3, -2, 5)  # by tonic; below zero they are flats


def render(song: dict, notes: list[dict]) -> bytes:
    """Bar lines fall on the bars of the chart, and every note keeps its time, so the file also lines up with the recording."""
    beats, lead = song["beats"], lead_in(song["beats"])
    places = [*range(lead, lead + len(beats) + 1)]
    times = [*beats, beats[-1] + beats[-1] - beats[-2]]
    if lead:
        places, times = [0, *places], [0.0, *times]
    else:
        times[0] = 0.0  # what little sounds before the first beat goes with it

    # What comes after the last beat goes on at its speed.
    pace = times[-1] - times[-2]
    places, times = [*places, places[-1] + 1000], [*times, times[-1] + 1000 * pace]

    guide = [(0, meta(3, song["title"].encode("utf-8")))]
    tempo = None
    for place, start, following, end in zip(places, times, places[1:], times[1:]):
        now = min(0xFFFFFF, max(1, round(1e6 * (end - start) / (following - place))))
        if now != tempo:
            guide.append((place * QUARTER, meta(0x51, now.to_bytes(3, "big"))))
        tempo = now
    guide += [(place * QUARTER, meta(0x58, bytes((length, 2, 24, 8)))) for place, length in signatures(song, lead)]
    for key in song["keys"]:
        tonic = key["tonic"] if key["mode"] == "major" else (key["tonic"] + 3) % 12
        place = key["beat"] + lead if key["beat"] else 0
        guide.append((place * QUARTER, meta(0x59, struct.pack("bB", SHARPS_IN_MAJOR[tonic], key["mode"] == "minor"))))

    voice = [(0, meta(3, tr("Voz").encode()))]
    free = 0
    for note in notes:
        start, end = (round(QUARTER * float(np.interp(note[side], times, places))) for side in ("start", "end"))
        start = max(start, free)
        free = max(end, start + 1)
        voice += [(start, bytes((0x90, note["note"], LOUDNESS))), (free, bytes((0x80, note["note"], 0)))]
    return b"MThd" + struct.pack(">IHHH", 6, 1, 2, QUARTER) + track(guide) + track(voice)


def lead_in(beats: list[float]) -> int:
    """How many beats fit before the first one that was heard."""
    return round(beats[0] / float(np.median(np.diff(beats))))


def signatures(song: dict, lead: int) -> list[tuple[int, int]]:
    """Where the length of the bars changes, and how many beats they have from there on. What comes before the first full bar is a shorter one."""
    size = song["beatsPerBar"]
    bars = [(first, last - first) for _, first, last in numbered_bars(song)]
    if bars[-1][1] < size:
        bars[-1] = (bars[-1][0], size)  # the song stops before its last bar is full
    first, length = bars[0]
    before = lead + (length if length < size and len(bars) > 1 else 0)  # the silence and the pickup
    found = [(place, beats) for place, beats in ((0, before % size), (before % size, size)) if beats and place < before]
    found += [(lead + start, length) for start, length in bars if lead + start >= before]
    return [one for i, one in enumerate(found) if i == 0 or one[1] != found[i - 1][1]]


def meta(kind: int, data: bytes) -> bytes:
    return bytes((0xFF, kind)) + number(len(data)) + data


def number(value: int) -> bytes:
    """Seven bits in each byte; all but the last have the eighth one set."""
    out = [value & 0x7F]
    while value := value >> 7:
        out.append(value & 0x7F | 0x80)
    return bytes(reversed(out))


def track(events: list[tuple[int, bytes]]) -> bytes:
    data, now = b"", 0
    for tick, event in sorted(events, key=lambda one: one[0]):  # what shares a tick keeps its order: a note ends before the next one starts
        data += number(tick - now) + event
        now = tick
    data += number(0) + meta(0x2F, b"")
    return b"MTrk" + struct.pack(">I", len(data)) + data
