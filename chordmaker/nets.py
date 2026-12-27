"""Opens the networks that listen to the music."""
from pathlib import Path

import onnxruntime as ort

MODELS = Path(__file__).parent / "models"  # the ones that come with the app


def load(name: str) -> ort.InferenceSession:
    return at(MODELS / f"{name}.onnx")


def at(file: Path, quiet: bool = False) -> ort.InferenceSession:
    """onnxruntime keeps all the memory it ever used in case it needs it again. Here that was most of what the app took, and saved hardly any time."""
    options = ort.SessionOptions()
    options.enable_cpu_mem_arena = False
    if quiet:
        options.log_severity_level = 3
    return ort.InferenceSession(str(file), options, providers=["CPUExecutionProvider"])
