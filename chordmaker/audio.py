"""Decode any audio or video file to mono samples with the bundled ffmpeg."""
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np

SAMPLE_RATE = 22050


class UnreadableMedia(Exception):
    pass


def decode(path: Path) -> np.ndarray:
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
           "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le", "-"]
    result = subprocess.run(cmd, capture_output=True)
    samples = np.frombuffer(result.stdout[: len(result.stdout) // 4 * 4], dtype=np.float32)
    if len(samples) < SAMPLE_RATE:
        raise UnreadableMedia(result.stderr.decode(errors="replace").strip()[-300:])
    return samples


def has_video(path: Path) -> bool:
    """True for real video, False for audio files whose only picture is the cover art."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-i", str(path)]
    info = subprocess.run(cmd, capture_output=True).stderr.decode(errors="replace")
    return any("attached pic" not in line for line in re.findall(r"Stream #.*Video:.*", info))
