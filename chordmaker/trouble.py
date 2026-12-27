"""What went wrong, in words for the person, and the report they can send. Nothing leaves this computer from here: the page shows the report, and the person decides."""
import ctypes
import errno
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import traceback
from collections import deque
from pathlib import Path
from threading import Lock

from . import NAME, __version__
from .audio import about, said_to_last
from .translate import tr

FULL = {errno.ENOSPC, errno.EDQUOT}
FULL_ON_WINDOWS = {39, 112}  # its own numbers, which Python does not always turn into the others
SHUT = {errno.EACCES, errno.EPERM, errno.EROFS}
HERE = Path(__file__).parent
KEPT = 5  # failures in the report
FRAMES = 8  # of each one, the last places in the code of the app
GB = 1e9

# What listening to a long song takes, measured with one of 20 minutes: the voice needs more than the chords.
MEMORY_A_MINUTE = 0.25 * GB
SHARE = 0.75  # of the memory of the computer
SHORTEST_LIMIT, LONGEST_LIMIT, USUAL_LIMIT = 10, 60, 20  # minutes


def chain(problem: BaseException | None):
    """A failure and the ones that led to it."""
    seen = []
    while problem and problem not in seen:
        seen.append(problem)
        problem = problem.__cause__ or problem.__context__
    return seen


def output(problem: BaseException) -> str:
    """What another program said before it failed."""
    said = getattr(problem, "stderr", None) if isinstance(problem, subprocess.CalledProcessError) else None
    return said.decode(errors="replace") if isinstance(said, bytes) else said or ""


def no_space(problem: BaseException) -> bool:
    return any(isinstance(one, OSError) and (one.errno in FULL or getattr(one, "winerror", None) in FULL_ON_WINDOWS) or "No space left on device" in output(one) for one in chain(problem))


def no_memory(problem: BaseException) -> bool:
    """onnxruntime has no error of its own for it."""
    return any(isinstance(one, MemoryError) or re.search(r"bad.?alloc|failed to allocate|not enough memory|cannot allocate memory", f"{one} {output(one)}", re.I) for one in chain(problem))


def reason(problem: BaseException) -> str | None:
    """What the person can do about it, or nothing if only whoever wrote the app could."""
    if no_space(problem):
        return tr("El disco está lleno. Libera espacio en la computadora donde está Harmoscope y vuelve a intentarlo.")
    if no_memory(problem):
        return tr("No hay memoria suficiente. Cierra otros programas y vuelve a intentarlo.")
    if any(isinstance(one, OSError) and one.errno in SHUT and one.filename for one in chain(problem)):
        return tr("La computadora no dejó usar un archivo de Harmoscope. Quizá otro programa lo tiene abierto o el antivirus lo protege. Vuelve a intentarlo.")
    return None


# The recordings that cannot be used

def unreadable(path: Path | None) -> str:
    """Why there is no sound in a file."""
    if path and path.is_file():
        if not path.stat().st_size:
            return tr("Ese archivo está vacío. Si viene de tu nube, espera a que termine de descargarse y añádelo otra vez.")
        info = about(path)
        if locked(info):
            return tr("Ese archivo está protegido contra copia, y solo lo abre la app de la tienda donde se compró. Hace falta uno sin protección.")
        if "Stream #0" in info and "Audio:" not in info:
            return tr("Ese archivo no tiene sonido.")
        if (length := said_to_last(info)) and length < 1:
            return tr("Ese audio dura menos de un segundo.")
    return tr("Ese archivo no se puede abrir: está dañado, incompleto o no es de audio. Pruébalo en otro programa. Si ahí suena, conviértelo a MP3; si no, descárgalo otra vez.")


def locked(info: str) -> bool:
    """Whether it has the lock of a store, by what ffmpeg says of the file. What is inside would come out as noise."""
    return bool(re.search(r"Audio:.*\bdrms\b", info))


def longest() -> int:
    """How many minutes a new song can last. A longer one would leave the computer without memory halfway."""
    total = memory()
    return max(SHORTEST_LIMIT, min(LONGEST_LIMIT, int(total * SHARE / MEMORY_A_MINUTE))) if total else USUAL_LIMIT


def memory() -> int | None:
    """The bytes of memory of this computer."""
    try:
        if sys.platform != "win32":
            return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")

        class Status(ctypes.Structure):
            _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong), *((name, ctypes.c_ulonglong) for name in ("total", "free", "pages", "free_pages", "virtual", "free_virtual", "extended"))]
        status = Status(size=ctypes.sizeof(Status))
        return status.total if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)) else None
    except (OSError, ValueError, AttributeError):
        return None


# The report

_happened: deque[dict] = deque(maxlen=KEPT)
_lock = Lock()


def keep(problem: BaseException) -> None:
    """Remembers a failure for the report, until the app is closed."""
    lines = []
    for one in [one for one in chain(problem) if type(one).__name__ != "ExceptionGroup"][:3]:
        said = output(one) or str(one)
        if isinstance(one, subprocess.CalledProcessError):
            said = f"code {one.returncode}. {said}"
        lines.append(f"{type(one).__name__}: {' '.join(said.split())[-300:]}")
        frames = traceback.extract_tb(one.__traceback__)
        own = [frame for frame in frames if Path(frame.filename).parent == HERE][-FRAMES:]
        last = [frame for frame in frames[-2:] if frame not in own]  # and where it ended, in a library
        lines += [f"  {within(frame.filename)}:{frame.lineno} {frame.name}" for frame in own + last]
    what = "\n".join(lines)
    with _lock:
        same = next((one for one in _happened if one["what"] == what), None)
        if same:
            _happened.remove(same)
        _happened.append({"what": what, "when": time.time(), "times": same["times"] + 1 if same else 1})


def within(file: str) -> str:
    """A file of the code without the folders of the person it is in."""
    parts = Path(file).parts
    for start in ("site-packages", "chordmaker"):
        if start in parts:
            at = len(parts) - parts[::-1].index(start)
            return "/".join(parts[at - (start == "chordmaker"):])
    return parts[-1] if parts else file


def report(home: Path, songs: Path) -> str:
    """For whoever has to mend it, always in English. Without songs, names or folders of the person."""
    total = memory()
    try:
        free = f"{shutil.disk_usage(songs).free / GB:.1f} GB free on disk"
    except OSError:
        free = "disk not found"
    lines = [f"{NAME} {__version__}", platform.platform(), f"Python {platform.python_version()}, {os.cpu_count()} cores, {f'{total / GB:.1f} GB of memory' if total else 'memory unknown'}, {free}",
             "Songs in " + ("the usual folder" if home == songs else "a folder the person chose")]
    with _lock:
        happened = list(_happened)
    for one in reversed(happened):
        ago = round((time.time() - one["when"]) / 60)
        lines += ["", f"{ago} min ago" + (f", {one['times']} times" if one["times"] > 1 else ""), one["what"]]
    if not happened:
        lines += ["", "No failures since it was opened"]
    return clean("\n".join(lines), home, songs)


def clean(text: str, home: Path, songs: Path) -> str:
    """Without the name of the person, which is in the path of their folders. Python writes a path twice as long inside some errors."""
    for folder, name in sorted(((songs, "<songs>"), (home, "<app>"), (Path.home(), "~")), key=lambda one: -len(str(one[0]))):
        if len(folder.parts) > 1:
            for written in (str(folder), str(folder).replace("\\", "\\\\"), folder.as_posix()):
                text = re.sub(re.escape(written), lambda _: name, text, flags=re.I)
    return text
