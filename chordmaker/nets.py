"""Opens the networks that listen to the music."""
from pathlib import Path

import onnxruntime as ort

MODELS = Path(__file__).parent / "models"  # the ones that come with the app


class Net(ort.InferenceSession):
    """A network that hears whole pieces of a song, each in one core: see `side_by_side`.

    onnxruntime keeps all the memory it ever used in case it needs it again, which was most of what the app took. Asking Windows for
    it at every step is slow, though, so each piece reuses its own and gives it back at the end."""

    def __init__(self, file: Path, weights: Path | None = None):
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        if weights:  # the file only says what to do, and the numbers are in this folder
            options.log_severity_level = 3
            options.add_session_config_entry("session.model_external_initializers_file_folder_path", str(weights))
        super().__init__(file.read_bytes() if weights else str(file), options, providers=["CPUExecutionProvider"])
        self.tidy = ort.RunOptions()
        self.tidy.add_run_config_entry("memory.enable_memory_arena_shrinkage", "cpu:0")

    def hear(self, **given) -> list:
        return self.run(None, given, self.tidy)


def load(name: str) -> Net:
    return Net(MODELS / f"{name}.onnx")


def at(file: Path) -> ort.InferenceSession:
    """For a network that goes step by step and cannot hear two pieces at once: it shares each step out among the cores."""
    options = ort.SessionOptions()
    options.enable_cpu_mem_arena = False
    options.log_severity_level = 3
    return ort.InferenceSession(str(file), options, providers=["CPUExecutionProvider"])
