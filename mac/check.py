"""Tries the Harmoscope that is open on this computer as a person would: adds a song whose chords are known, listens to it and exports it."""
import io
import json
import sys
import time
import urllib.request
import wave

import numpy as np

HERE, RATE = "http://127.0.0.1:8765", 44100
PLAYED = {"C": (48, 60, 64, 67), "Am": (45, 60, 64, 69), "F": (41, 60, 65, 69), "G": (43, 59, 62, 67)}


def note(pitch: int, seconds: float) -> np.ndarray:
    t = np.arange(int(seconds * RATE)) / RATE
    tone = 440 * 2 ** ((pitch - 69) / 12)
    return sum(np.sin(2 * np.pi * tone * k * t) / k ** 1.6 for k in range(1, 7)) * np.exp(-2.2 * t)


def song() -> bytes:
    beat = RATE // 2
    click = np.random.default_rng(1).normal(size=RATE // 33) * np.exp(-np.linspace(0, 8, RATE // 33))
    beats = []
    for pitches in list(PLAYED.values()) * 4:
        for i in range(4):
            one = sum(note(pitch, 0.5) for pitch in pitches)[:beat]
            one[:len(click)] += click * (3 if i == 0 else 1.2)
            beats.append(one)
    whole = np.concatenate(beats)
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setparams((1, 2, RATE, 0, "NONE", ""))
        file.writeframes((whole / abs(whole).max() * 30000).astype("<i2").tobytes())
    return out.getvalue()


def ask(path: str, data: bytes | None = None, kind: str = "") -> bytes:
    request = urllib.request.Request(HERE + path, data, {"content-type": kind} if kind else {})
    return urllib.request.urlopen(request, timeout=600).read()


def main():
    begun = time.time()
    while True:
        try:
            print("Open:", ask("/api/version").decode(), f"after {time.time() - begun:.0f} s")
            break
        except OSError:
            if time.time() - begun > 180:
                sys.exit("It did not open")
            time.sleep(1)
    assert b"<html" in ask("/")
    begun = time.time()
    file = b'--x\r\nContent-Disposition: form-data; name="file"; filename="test.wav"\r\n\r\n' + song() + b"\r\n--x--\r\n"
    where = "/api/songs/" + json.loads(ask("/api/songs", file, "multipart/form-data; boundary=x"))["id"]
    print(f"Analysed in {time.time() - begun:.0f} s")
    text = ask(where + "/text").decode()
    print(text)
    assert not set(PLAYED) - set(text.replace("|", " ").split()), "some chord is missing"
    assert ask(where + "/pdf").startswith(b"%PDF")
    for semitones in (0, 2):
        assert len(ask(f"{where}/sound?rate={RATE}&start={RATE}&frames={RATE}&semitones={semitones}")) == 4 * RATE
    assert ask(where + "/reharmony")
    begun = time.time()
    assert isinstance(json.loads(ask(where + "/melody")), list)  # it separates the voice first
    print(f"Voice in {time.time() - begun:.0f} s. All right")


if __name__ == "__main__":
    main()
