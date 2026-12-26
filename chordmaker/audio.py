"""Decode any audio or video file to samples with the bundled ffmpeg."""
import re
import subprocess
from pathlib import Path
from threading import Lock

import imageio_ffmpeg
import numpy as np

SAMPLE_RATE = 22050
C1 = 32.70319566257483
COVER = 600  # pixels on the long side, enough for a card on a sharp screen
WELL_TUNED = 0.15  # correcting less than this did not help on annotated recordings


class UnreadableMedia(Exception):
    pass


def decode(path: Path, rate: int = SAMPLE_RATE, channels: int = 1) -> np.ndarray:
    """The samples, with one row per channel when there are several."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
           "-ac", str(channels), "-ar", str(rate), "-f", "f32le", "-"]
    result = subprocess.run(cmd, capture_output=True)
    whole = 4 * channels
    samples = np.frombuffer(result.stdout[: len(result.stdout) // whole * whole], dtype=np.float32)
    if len(samples) < rate * channels:
        raise UnreadableMedia(result.stderr.decode(errors="replace").strip()[-300:])
    return samples if channels == 1 else samples.reshape(-1, channels).T


class Sound:
    """The recordings being played, decoded the same way as for the analysis, so that a second here is the same second as in the chart."""
    KEPT = 2  # a five minute song takes about 60 MB of memory

    def __init__(self):
        self._decoded: dict[tuple[Path, int], bytes] = {}
        self._lock = Lock()

    def part(self, path: Path, rate: int, start: int, frames: int) -> bytes:
        """Stereo 16-bit samples from one frame on. Shorter, or empty, at the end of the song."""
        with self._lock:
            whole = self._decoded.pop((path, rate), None)
            if whole is None:
                whole = self._decode(path, rate)
            self._decoded[path, rate] = whole  # the last one used goes last
            while len(self._decoded) > self.KEPT:
                del self._decoded[next(iter(self._decoded))]
        return whole[start * 4:(start + frames) * 4]

    @staticmethod
    def _decode(path: Path, rate: int) -> bytes:
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "2", "-ar", str(rate), "-f", "s16le", "-"]
        result = subprocess.run(cmd, capture_output=True)
        if not result.stdout:
            raise UnreadableMedia(result.stderr.decode(errors="replace").strip()[-300:])
        return result.stdout


def tuning_of(samples: np.ndarray) -> float:
    """How far the recording is from A = 440 Hz, in semitones from -0.5 to 0.5, or 0 when it is close enough."""
    import librosa  # slow to import, so only when a song is analysed

    found = float(librosa.estimate_tuning(y=samples, sr=SAMPLE_RATE))
    return found if abs(found) > WELL_TUNED else 0.0


def pictures(path: Path) -> list[tuple[int, bool]]:
    """The streams with a picture: their number, and whether it is only the cover art."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-i", str(path)]
    info = subprocess.run(cmd, capture_output=True).stderr.decode(errors="replace")
    return [(int(number), "attached pic" in line) for number, line in re.findall(r"Stream #0:(\d+).*?: Video:(.*)", info)]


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
