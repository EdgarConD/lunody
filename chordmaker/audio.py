"""Decode any audio or video file to samples with the bundled ffmpeg."""
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np

SAMPLE_RATE = 22050
C1 = 32.70319566257483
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


def tuning_of(samples: np.ndarray) -> float:
    """How far the recording is from A = 440 Hz, in semitones from -0.5 to 0.5, or 0 when it is close enough."""
    import librosa  # slow to import, so only when a song is analysed

    found = float(librosa.estimate_tuning(y=samples, sr=SAMPLE_RATE))
    return found if abs(found) > WELL_TUNED else 0.0


def has_video(path: Path) -> bool:
    """True for real video, False for audio files whose only picture is the cover art."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-i", str(path)]
    info = subprocess.run(cmd, capture_output=True).stderr.decode(errors="replace")
    return any("attached pic" not in line for line in re.findall(r"Stream #.*Video:.*", info))
