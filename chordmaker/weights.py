"""The models that write the lyrics. They are too big to come with the app, so they are fetched once, the first time someone asks for lyrics."""
import hashlib
import http.client
import shutil
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlsplit

from . import NAME, __version__, trouble
from .links import trusted
from .translate import tr

SITE = "https://huggingface.co"
PATIENCE = 30  # seconds without receiving anything
PIECE = 2 ** 20
TRIES = 4
SPARE = 2 ** 28  # bytes that stay free on the disk

# A fixed revision and the SHA-256 of every file: what arrives is what was tested, or it is not used.
PLACER = ("OpenVoiceOS-Model-Exports/omnilingual-asr-ctc-300m-onnx", "98c94f141593f68cbd5f180d267ca9b8e92f2a3f", {
    "model.int8.onnx": (328094283, "38a6cc569d46eb382f27d85b3208b883e834ff281b2057a606ec79e4ae501545"),
    "tokens.txt": (90630, "7d99997ef207ff14c2cfe825f2aa037528ea250113cc3c6392bfe49326884ba6"),
})
WRITER = ("craigandrews/qwen3-asr-1.7b-onnx-int4-merged", "53a0e329002df640ef95e069ac1d21c877bd02d7", {
    "decoder_gqa.int4.onnx": (594621, "1d7b7500776d990cd2787fe4c1f0f01491e1d4b9e731c490812b3a67cb2545f1"),
    "decoder_merged.int4.onnx.data": (981661696, "bc56ddffd80fa0e3a0229298444c38f6d03b7a7169000db197df33b0f89d46b8"),
    "embed_tokens.bin": (622329856, "1489075dbd08fcd6b87bc69c5feca278014d29fa5693bd4aa61e47c1a3a160d4"),
    "encoder.int4.onnx": (355775, "76504307ee4e85f340c52486b7c1914dc4c0011455f00b4f62dd8c375e4df289"),
    "encoder.int4.onnx.data": (196471296, "71e87254d564e6efbb19dec6f769cd9dc0b8a845df347610b3e1687fe10fe4b4"),
    "tokenizer.json": (11429377, "bd2a97b55c8f7f9c328c73ee9b9178771037e9f566dfca8e238a063d41cbac92"),
})
FOLDERS = {"placer": PLACER, "writer": WRITER}


class NoWeights(Exception):
    """Its message is for the person."""


def missing(root: Path, *names: str) -> int:
    """How many bytes are left to fetch. A file only gets its name once it is complete and checked."""
    return sum(size for name in names for file, (size, _) in FOLDERS[name][2].items() if not (root / name / file).is_file())


def fetch(root: Path, names: tuple[str, ...], tell: Callable[[float], None]) -> None:
    """Brings what is missing. After a cut, also of the whole app, it goes on from where it was."""
    wanted = [(name, file, *about) for name in names for file, about in FOLDERS[name][2].items() if not (root / name / file).is_file()]
    if not wanted:
        return
    total, done = sum(size for _, _, size, _ in wanted), 0
    root.mkdir(parents=True, exist_ok=True)
    here = sum(part.stat().st_size for part in root.glob("*/*.part"))
    if shutil.disk_usage(root).free < total - here + SPARE:
        raise NoWeights(tr("No hay espacio en el disco: hacen falta {size} GB libres para escribir la letra.", size=f"{(total - here + SPARE) / 1e9:.1f}"))
    for name, file, size, digest in wanted:
        repository, revision, _ = FOLDERS[name]
        place = root / name / file
        place.parent.mkdir(exist_ok=True)
        part = place.with_name(f"{file}.part")
        bring(f"{SITE}/{repository}/resolve/{revision}/{file}", part, size, lambda got: tell((done + got) / total))
        if hashed(part) != digest:
            part.unlink()
            raise NoWeights(tr("La descarga llegó dañada. Vuelve a intentarlo."))
        part.replace(place)
        done += size


def bring(url: str, part: Path, size: int, tell: Callable[[int], None]) -> None:
    failures, came = 0, False
    while (have := part.stat().st_size if part.is_file() else 0) != size:
        if have > size:
            part.unlink()
            continue
        request = urllib.request.Request(url, headers={"User-Agent": f"{NAME}/{__version__}", "Range": f"bytes={have}-"})
        try:
            with urllib.request.urlopen(request, timeout=PATIENCE, context=trusted()) as answer, part.open("ab" if answer.status == 206 else "wb") as out:
                have = out.tell()
                while piece := answer.read(PIECE):
                    out.write(piece)
                    have += len(piece)
                    failures, came = 0, True
                    tell(min(have, size))
        except (urllib.error.URLError, OSError, http.client.HTTPException) as problem:
            if trouble.no_space(problem):
                raise
            # What arrived stays, and the next try asks for the rest.
        if have < size:
            failures += 1
            if failures >= TRIES and not came:
                raise NoWeights(tr("No se pudo llegar a {site}, de donde se descarga. Comprueba tu conexión a internet; en algunas redes y países ese sitio está bloqueado.", site=urlsplit(SITE).hostname))
            if failures >= TRIES:
                raise NoWeights(tr("Se cortó la descarga. Comprueba tu conexión a internet y vuelve a intentarlo; sigue desde donde se quedó."))


def hashed(path: Path) -> str:
    found = hashlib.sha256()
    with path.open("rb") as file:
        while piece := file.read(PIECE):
            found.update(piece)
    return found.hexdigest()
