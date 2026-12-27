"""Decode any audio or video file to samples with the bundled ffmpeg."""
import re
import subprocess
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryFile
from threading import Condition, Lock, Thread

import imageio_ffmpeg
import numpy as np

SAMPLE_RATE = 22050
C1 = 32.70319566257483
COVER = 600  # pixels on the long side, enough for a card on a sharp screen
EARLY = 0.0012  # seconds that rubberband puts the sound ahead for each semitone up, measured on songs with a band
WELL_TUNED = 0.15  # correcting less than this did not help on annotated recordings


class UnreadableMedia(Exception):
    pass


class TooLong(Exception):
    pass


def decode(path: Path, rate: int = SAMPLE_RATE, channels: int = 1, longest: float | None = None) -> np.ndarray:
    """The samples, with one row per channel when there are several. Of a recording of more than `longest` seconds, not even that much is kept."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
           *(["-t", str(longest + 1)] if longest else []), "-ac", str(channels), "-ar", str(rate), "-f", "f32le", "-"]
    result = subprocess.run(cmd, capture_output=True)
    whole = 4 * channels
    samples = np.frombuffer(result.stdout[: len(result.stdout) // whole * whole], dtype=np.float32)
    if len(samples) < rate * channels:
        raise UnreadableMedia(result.stderr.decode(errors="replace").strip()[-300:])
    if longest and len(samples) > longest * rate * channels:
        raise TooLong
    return samples if channels == 1 else samples.reshape(-1, channels).T


def encode(samples: np.ndarray, rate: int, path: Path) -> None:
    """Writes the samples, with one row per channel, in the format that the ending of the file says."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "f32le", "-ar", str(rate), "-ac", str(len(samples)), "-i", "-", str(path)]
    subprocess.run(cmd, input=np.clip(samples, -1, 1).T.astype("<f4").tobytes(), check=True, capture_output=True)


def container(path: Path, allowed: Iterable[str]) -> str:
    """Which of the allowed formats the file really has. ffmpeg opens nothing else, so a file that only points to others is refused."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-protocol_whitelist", "file", "-format_whitelist", ",".join(allowed), "-i", str(path)]
    info = subprocess.run(cmd, capture_output=True).stderr.decode(errors="replace")
    found = re.search(r"^Input #0, (\S+), from ", info, re.MULTILINE)
    if not found:
        raise UnreadableMedia(info.strip()[-300:])
    return found[1].split(",")[0]


class Samples:
    """Stereo 16-bit samples coming out of ffmpeg. What is ready can be used while the rest comes."""

    def __init__(self, path: Path, rate: int, filters: str | None = None):
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0", *(["-af", filters] if filters else []),
               "-ac", "2", "-ar", str(rate), "-f", "s16le", "-"]
        self._samples = bytearray()
        self._done = self._stopped = False
        self._error = ""
        self._more = Condition()
        self._errors = TemporaryFile()  # a pipe nobody reads could fill up and stop the program
        self._program = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=self._errors)
        Thread(target=self._collect, daemon=True).start()

    def _collect(self) -> None:
        with self._program as program, self._errors:
            while piece := program.stdout.read(1 << 18):
                with self._more:
                    self._samples += piece
                    self._more.notify_all()
            program.wait()
            self._errors.seek(0)
            self._error = self._errors.read().decode(errors="replace").strip()[-300:]
        with self._more:
            self._done = True
            self._more.notify_all()

    def part(self, start: int, frames: int) -> bytes:
        """From one frame on. Shorter, or empty, at the end of the song."""
        with self._more:
            self._more.wait_for(lambda: self._done or len(self._samples) >= (start + frames) * 4)
            if not self._samples or self._stopped:
                raise UnreadableMedia(self._error)
            return bytes(self._samples[start * 4:(start + frames) * 4])

    def stop(self) -> None:
        self._stopped = True
        self._program.kill()


class Recording:
    """A whole recording, moved some semitones. That takes seconds, so when someone waits in the middle of the song, what follows is made first and what goes before joins it later."""
    FAR, JOIN = 10, 0.05  # seconds

    def __init__(self, path: Path, rate: int, semitones: int, here: int):
        self._join = round(self.JOIN * rate)
        self._split = here if semitones and here > self.FAR * rate else 0
        first = self._split - self._join if self._split else 0
        self._after = Samples(path, rate, moved(rate, semitones, first) if semitones else None)
        self._before = Samples(path, rate, moved(rate, semitones, 0, self._split)) if self._split else None

    def part(self, start: int, frames: int) -> bytes:
        split, join, end = self._split, self._join, start + frames
        if not self._before:
            return self._after.part(start, frames)
        after = self._after.part(max(0, start - split + join), end - max(start, split - join)) if end > split - join else b""
        if start >= split:
            return after
        before = self._before.part(start, min(end, split) - start)
        if not after:
            return before
        # The waves of both do not match, so one fades into the other.
        old, new = (np.frombuffer(part, "<i2").reshape(-1, 2) for part in (before, after))
        shared = min(end, split) - max(start, split - join)
        rise = ((np.arange(shared) + max(start, split - join) - split + join + 0.5) / join)[:, None]
        mixed = old[-shared:] * (1 - rise) + new[:shared] * rise
        return b"".join((old[:-shared].tobytes(), mixed.astype("<i2").tobytes(), new[shared:].tobytes()))

    def stop(self) -> None:
        for samples in filter(None, (self._before, self._after)):
            samples.stop()


class Sound:
    """The recordings being played, decoded the same way as for the analysis, so that a second here is the same second as in the chart."""
    KEPT = 3  # a five minute song takes about 60 MB of memory

    def __init__(self):
        self._recordings: dict[tuple[Path, int, int], Recording] = {}
        self._lock = Lock()

    def part(self, path: Path, rate: int, start: int, frames: int, semitones: int = 0) -> bytes:
        """Stereo 16-bit samples from one frame on, moved to another key without changing how long they last. Shorter, or empty, at the end of the song."""
        which = path, rate, semitones
        with self._lock:
            # The page asks for two parts at once and the second can arrive first, so there is room for the one before.
            recording = self._recordings.pop(which, None) or Recording(*which, start - frames)
            self._recordings[which] = recording  # the last one used goes last
            while len(self._recordings) > self.KEPT:
                self._recordings.pop(next(iter(self._recordings))).stop()
        try:
            return recording.part(start, frames)
        except UnreadableMedia:
            with self._lock:  # so that the next attempt starts again
                if self._recordings.get(which) is recording:
                    del self._recordings[which]
            raise


def moved(rate: int, semitones: int, first: int = 0, last: int | None = None) -> str:
    """The ffmpeg filters that change the key and nothing else, from one frame of the recording on, and up to another at least."""
    ratio = 2 ** (semitones / 12)
    lead = min(first, rate)  # the filters need a moment to settle
    if can_shift():
        change, early = f"rubberband=pitch={ratio}:pitchq=quality:channels=together", round(EARLY * semitones * rate)
    else:  # not in the ffmpeg for Macs with Apple processors: play it faster, and then stretch it back
        change, early = f"asetrate={round(rate * ratio)},aresample={rate},atempo={1 / ratio}", 0
    cut = f"atrim=start_sample={first - lead}" + (f":end_sample={last + rate}" if last is not None else "")
    # Samples to leave out at the beginning, or silence to put there.
    place = f"atrim=start_sample={lead - early}" if lead >= early else f"adelay={early - lead}S:all=1"
    return f"aresample={rate},{cut},asetpts=PTS-STARTPTS,{change},{place}"


@lru_cache
def can_shift() -> bool:
    found = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-filters"], capture_output=True, text=True)
    return " rubberband " in found.stdout


def tuning_of(samples: np.ndarray) -> float:
    """How far the recording is from A = 440 Hz, in semitones from -0.5 to 0.5, or 0 when it is close enough."""
    import librosa  # slow to import, so only when a song is analysed

    found = float(librosa.estimate_tuning(y=samples, sr=SAMPLE_RATE))
    return found if abs(found) > WELL_TUNED else 0.0


def lacks(path: Path, heard: float) -> int:
    """The seconds missing at the end of a recording that was cut short, as when its download stopped. A video can go on without sound, so there it is not known."""
    info = about(path)
    missing = said_to_last(info) - heard
    return round(missing) if missing > max(5, 0.03 * heard) and not has_video(path) else 0


def said_to_last(info: str) -> float:
    """The seconds that a file says it lasts, or nothing when ffmpeg only guessed."""
    found = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    if not found or "Estimating duration" in info:
        return 0
    hours, minutes, seconds = found.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def about(path: Path) -> str:
    """All that ffmpeg says of a file."""
    return subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-i", str(path)], capture_output=True).stderr.decode(errors="replace")


def pictures(path: Path) -> list[tuple[int, bool]]:
    """The streams with a picture: their number, and whether it is only the cover art."""
    return [(int(number), "attached pic" in line) for number, line in re.findall(r"Stream #0:(\d+).*?: Video:(.*)", about(path))]


def has_video(path: Path) -> bool:
    """True for real video, False for audio files whose only picture is the cover art."""
    return any(not attached for _, attached in pictures(path))


def cover_of(path: Path, duration: float = 0) -> bytes | None:
    """A small JPEG to recognise the song by: the cover art, or else a frame of the video. Also shrinks a picture on its own."""
    found = sorted(pictures(path), key=lambda picture: not picture[1])
    if not found:
        return None
    number, attached = found[0]
    # A quarter into the song the opening titles are over. Of the frames there, `thumbnail` takes the most typical one.
    moments = [duration / 4, 0] if duration and not attached else [0]
    size = f"scale=iw*sar:ih,scale='min({COVER},iw)':'min({COVER},ih)':force_original_aspect_ratio=decrease,setsar=1"
    for moment in moments:
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error",
               *(["-ss", str(moment)] if moment else []),  # looking for second 0 skips the cover art
               "-i", str(path), "-map", f"0:{number}",
               "-vf", f"thumbnail=50,{size}" if duration and not attached else size,
               "-frames:v", "1", "-c:v", "mjpeg", "-pix_fmt", "yuvj420p", "-q:v", "3", "-f", "image2pipe", "-"]
        picture = subprocess.run(cmd, capture_output=True).stdout
        if picture:
            return picture
    return None


def artist_of(path: Path) -> str:
    """Who the file says is playing, or nothing."""
    for source in ("0:g", "0:s:a:0"):  # Ogg and Opus keep it with the sound instead of with the file
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-i", str(path), "-map_metadata", source, "-f", "ffmetadata", "-"]
        tags = subprocess.run(cmd, capture_output=True).stdout.decode(errors="replace")
        found = re.search(r"^artist=((?:\\.|[^\\\n])*)", tags, re.MULTILINE | re.IGNORECASE | re.DOTALL)
        if found:
            return " ".join(re.sub(r"\\(.)", r"\1", found[1], flags=re.DOTALL).split())[:200]
    return ""
