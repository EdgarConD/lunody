"""What the home screen does with a saved song: its cover and details, hearing its chords again, and going back."""
import secrets
import time
from collections.abc import Callable
from contextlib import suppress
from contextvars import copy_context
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Annotated

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, StringConstraints

from . import trouble
from .analysis import analyse
from .audio import artist_of, cover_of
from .store import HEARD, Away, Gone, Store, corrected, swap
from .translate import joined, tr
from .work import Dropped, Work

COVER = "cover.jpg"


class Details(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    artist: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""


def new_chart(result: dict) -> dict:
    """The part of a song that comes from hearing it, before anyone corrects it."""
    return {**result, "jazzKept": [], "jazzPicks": [], "jazzEdits": [], "detected": {k: result[k] for k in ("keys", "beatsPerBar", "bars", "chords")}}


def keep_cover(folder: Path, source: Path, duration: float = 0) -> int:
    """Saves the picture that comes in a file. Returns its version, which changes with every new cover, or 0 if there is none."""
    picture = cover_of(source, duration)
    if not picture:
        return 0
    draft = folder / f"cover-{secrets.token_hex(4)}.tmp"
    draft.write_bytes(picture)
    swap(draft, folder / COVER)
    return round(time.time() * 1000)


def routes(store: Store, writing: Lock, work: Work, heard_so_far: Callable[[str], dict]) -> APIRouter:
    router = APIRouter(prefix="/api/songs")
    looking, asking = Lock(), Lock()
    unheard: dict[str, str] = {}  # why the chords of a song could not be found again the last time

    def change(song_id: str, **fields) -> None:
        with writing:
            store.save({**store.load(song_id), **fields})

    @router.get("")
    def songs():
        listening = work.rehearing()
        return [{**song, **heard_so_far(song["id"]), "listening": song["id"] in listening, "problem": unheard.get(song["id"])} for song in store.list()]

    @router.post("/covers")
    def look():
        """For songs saved without looking for a cover or an artist. This does it once."""
        with looking:
            for song_id in [s["id"] for s in store.list() if s["cover"] is None]:
                try:
                    song = store.load(song_id)
                    media = store.recording(song)
                    found = {"artist": artist_of(media), "cover": keep_cover(store.folder(song_id), media, song["duration"])}
                    with writing:
                        song = store.load(song_id)
                        if "cover" not in song:  # nobody chose one meanwhile
                            store.save({**found, **song})
                except (KeyError, FileNotFoundError, Away):
                    continue  # deleted meanwhile, or still in the cloud
        return songs()

    @router.get("/{song_id}/cover")
    def cover(song_id: str):
        path = store.folder(song_id) / COVER
        if not store.load(song_id).get("cover") or not path.is_file():
            raise HTTPException(404, tr("Esta canción no tiene portada."))
        return FileResponse(path, headers={"Cache-Control": "private, max-age=31536000, immutable"})  # the page asks for each version apart

    @router.put("/{song_id}/cover")
    def choose_cover(song_id: str, file: UploadFile):
        store.load(song_id)
        folder = store.folder(song_id)
        given = folder / f"given-{secrets.token_hex(4)}"
        try:
            given.write_bytes(file.file.read())
            version = keep_cover(folder, given)
        finally:
            given.unlink(missing_ok=True)
        if not version:
            raise HTTPException(422, tr("No se pudo abrir esa imagen. Prueba con un JPG o un PNG."))
        change(song_id, cover=version)
        return {"cover": version}

    @router.delete("/{song_id}/cover")
    def remove_cover(song_id: str):
        change(song_id, cover=0)
        (store.folder(song_id) / COVER).unlink(missing_ok=True)
        return {"cover": 0}

    @router.put("/{song_id}/details")
    def describe(song_id: str, details: Details):
        with writing:
            song = store.load(song_id)
            # The song screen saves the title along with the chords, so a device with the old one must read it again first.
            step = int(details.title != song["title"])
            store.save({**song, **details.model_dump(), "revision": song.get("revision", 0) + step})
        return details

    @router.post("/{song_id}/redetect")
    def redetect(song_id: str):
        """Hears the song again when its turn comes and replaces its chords. The version it had is set aside first.
        It does not make anyone wait for the answer: a browser has only six requests going at once, and whoever asks for many songs would be left without the rest of the app."""
        store.load(song_id)
        listed = Event()

        def hear():
            with work.listed("chords", "waiting", song=song_id) as task:
                listed.set()
                try:
                    work.turn(task)
                    hear_again(song_id, task)
                except (Dropped, KeyError):
                    pass  # cancelled, or deleted meanwhile
                except Exception as problem:
                    if not isinstance(problem, Away):
                        trouble.keep(problem)
                    why = str(problem) if isinstance(problem, Away) else trouble.reason(problem)
                    unheard[song_id] = joined(tr("No se pudo volver a escuchar esta canción. Sus acordes siguen como estaban."), why)

        with asking:
            if song_id in work.rehearing():
                raise HTTPException(409, tr("Ya se están buscando los acordes de esta canción."))
            unheard.pop(song_id, None)
            Thread(target=copy_context().run, args=(hear,), name="chords", daemon=True).start()
            listed.wait()
        return {"asked": True}

    def hear_again(song_id: str, task: dict) -> None:
        song, folder = store.load(song_id), store.folder(song_id)
        heard = folder / f"heard-{secrets.token_hex(4)}.npz"
        try:
            result = analyse(store.recording(song), heard)
            work.settle(task)
            with writing:
                song = store.load(song_id)  # with what was corrected on another device meanwhile
                store.set_aside(song, HEARD)
                swap(heard, folder / HEARD)
                store.save({**song, **new_chart(result), "revision": song.get("revision", 0) + 1})
        except FileNotFoundError:
            raise Gone(song_id)  # deleted meanwhile
        finally:
            heard.unlink(missing_ok=True)

    @router.get("/{song_id}/earlier")
    def earlier(song_id: str):
        store.load(song_id)
        crossed, reworded = store.crossed(song_id), store.reworded(song_id)
        out = []
        for moment in store.earlier(song_id):
            with suppress(OSError, LookupError, ValueError):  # a damaged one does not hide the others
                out.append({"moment": moment, "corrected": corrected(store.load_earlier(song_id, moment)), "crossed": moment in crossed, "words": moment in reworded})
        return out

    @router.delete("/{song_id}/crossed")
    def looked(song_id: str):
        """The person has seen that another computer corrected the song too. The versions stay."""
        store.looked(song_id)
        return {"crossed": 0}

    @router.post("/{song_id}/earlier/{moment}")
    def bring_back(song_id: str, moment: int):
        with writing:
            store.bring_back(song_id, moment, HEARD)
        return {"restored": True}

    return router
