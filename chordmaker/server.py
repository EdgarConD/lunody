"""Local web server: the API and the built interface."""
import math
import mimetypes
import secrets
import shutil
import subprocess
import time
from collections.abc import Callable
from concurrent.futures import Future, wait
from contextvars import copy_context
from pathlib import Path
from threading import Lock, Thread
from typing import Annotated, Literal
from urllib.parse import urlsplit

import imageio_ffmpeg
from fastapi import FastAPI, Form, HTTPException, Query, Request, UploadFile
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as Refusal
from pydantic import AfterValidator, BaseModel, Field, model_validator

from . import NAME, __version__, lettering, library, links, lyrics, melody, midi, models, pdf, reharmony, text, transpose, trouble, updates
from .analysis import analyse, fits, hear_again, options
from .audio import Sound, TooLong, UnreadableMedia, about, artist_of, encode, has_video, lacks
from .harmony import NO_CHORD, QUALITIES
from .library import new_chart
from .moving import Mover
from .network import allowed_host, lan_addresses
from .store import HALF, HEARD, Away, Store, swap
from .translate import closest, joined, language, tr
from .work import Dropped, Work, breathe

PLAYABLE = {".mp3", ".wav", ".m4a", ".ogg", ".opus", ".flac", ".aac", ".mp4", ".webm"}
# Windows can have these registered wrongly, and browsers then refuse to run the page or play the song.
for kind, ending in (("text/javascript", ".js"), ("text/css", ".css"), ("audio/mp4", ".m4a"), ("audio/flac", ".flac"),
                     ("audio/ogg", ".opus"), ("audio/mpeg", ".mp3"), ("video/mp4", ".mp4")):
    mimetypes.add_type(kind, ending)
MELODY = "voice-3.json"  # the notes the voice sings, as they were heard
OLD_MELODIES = ("melody.json", "voice.json", "voice-2.json")  # as older versions heard them: they are listened to again
BAND = "band.flac"  # the recording without the voice, made when someone wants to sing over it. AAC would start a little late
Pitch = Field(ge=0, le=11)
Semitones = Annotated[int, Field(ge=-transpose.FURTHEST, le=transpose.FURTHEST)]
# A chord can also start halfway through a beat, as 74.5. Whole beats stay whole numbers, because they index lists.
ChordBeat = Annotated[float, Field(ge=0, multiple_of=0.5), AfterValidator(lambda beat: int(beat) if beat == int(beat) else beat)]


class Notes(BaseModel):
    root: int | None = Field(ge=0, le=11)
    quality: str
    bass: int | None = Field(None, ge=0, le=11)

    @model_validator(mode="after")
    def known_quality(self):
        if (self.root is None) != (self.quality == NO_CHORD) or (self.root is not None and self.quality not in QUALITIES):
            raise ValueError("unknown chord")
        return self


class Chord(Notes):
    beat: ChordBeat
    doubtful: bool = False


class Key(BaseModel):
    beat: int = Field(ge=0)
    tonic: int = Pitch
    mode: Literal["major", "minor"]


class Pick(BaseModel):
    beat: ChordBeat
    option: str = Field(max_length=20)


class JazzEdit(BaseModel):
    """What the person wrote on a beat of the jazz version, or nothing where they took its chord out."""
    beat: ChordBeat
    chord: Notes | None


class Edits(BaseModel):
    """What a person can change; the audio analysis itself stays as it was."""
    title: str = Field(min_length=1, max_length=200)
    keys: list[Key] = Field(min_length=1)
    beatsPerBar: int = Field(ge=2, le=7)
    bars: list[int]
    chords: list[Chord]
    jazzKept: list[ChordBeat] = []  # beats where the jazz version keeps the original chord
    jazzPicks: list[Pick] = []  # places where the person took another option than the recommended one
    jazzEdits: list[JazzEdit] = []  # chords the person wrote in the jazz version, over whatever it proposes; the original does not change
    jazzLevel: Literal[1, 2, 3] = 2
    transpose: Semitones = 0  # the chords and the keys above stay in the key of the recording
    revision: int


class Link(BaseModel):
    url: str = Field(min_length=1, max_length=4000)
    voice: bool = True


def web_copy(source: Path) -> Path:
    """Browsers cannot play every format, so keep an audio copy they can."""
    target = source.with_name("media.m4a")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-y", "-i", str(source),
                    "-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", str(target)], check=True, capture_output=True)
    source.unlink()
    return target


def create_app(data: Path, port: int = 8765, lan: bool = False, secure: bool = False, home: Path | None = None) -> FastAPI:
    """`data` has the songs, and `home` what is only of this computer, if it is another folder."""
    app = FastAPI(title=NAME, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.lan, app.state.secure = lan, secure  # whether other devices may come in, and by https. Door changes them while the app runs
    store = app.state.store = Store(data, home)
    writing, hearing, parting, asking, work = Lock(), Lock(), Lock(), Lock(), Work()
    app.state.work = work
    voices: dict[str, Future] = {}  # the songs whose voice is being listened to, or waits for it
    unvoiced: dict[str, str] = {}  # why the voice of a song could not be listened to again the last time
    recordings, news = Sound(), updates.Updates()

    @app.middleware("http")
    async def same_origin(request: Request, call_next):
        """Other websites open in the browser must not reach this server. The answer comes in the language of the page."""
        host, origin = request.headers.get("host", ""), request.headers.get("origin")
        language.set(closest(request.headers.get("accept-language", "").split(",")))
        if not allowed_host(host, app.state.lan) or (origin and urlsplit(origin).netloc != host):
            return JSONResponse({"detail": "forbidden"}, 403)
        response = await call_next(request)
        if request.url.path in ("/", "/index.html"):
            response.headers["Cache-Control"] = "no-cache"  # so an update is seen on the next visit
        return response

    @app.exception_handler(KeyError)
    async def missing(request, error):
        return JSONResponse({"detail": tr("Esa canción ya no está guardada.")}, 404)

    @app.exception_handler(Away)
    async def not_here(request, error):
        return JSONResponse({"detail": str(error)}, 503)

    @app.exception_handler(Dropped)
    async def cancelled(request, error):
        return JSONResponse({"detail": tr("Se canceló antes de terminar. Puedes pedirlo otra vez cuando quieras.")}, 409)

    @app.exception_handler(Refusal)
    async def refused(request, error):
        """What the app says itself, unless the file could not even be received because there was no room for it."""
        return failed(error.__cause__) if error.__cause__ and trouble.reason(error.__cause__) else await http_exception_handler(request, error)

    @app.exception_handler(Exception)
    async def broken(request, error):
        return failed(error)

    def failed(problem: BaseException) -> JSONResponse:
        """The page tells 507 apart, because whatever comes after would fail too."""
        trouble.keep(problem)
        return JSONResponse({"detail": trouble.reason(problem) or tr("Algo falló al procesar la petición. Vuelve a intentarlo.")}, 507 if trouble.no_space(problem) else 500)

    @app.get("/api/report")
    def report():
        """What a person can send when something fails. It only goes to the page, which shows it."""
        return {"text": trouble.report(store.home, store.root)}

    @app.get("/api/version")
    def version():
        """The page compares it with its own: they differ if the app was updated while this ran."""
        return {"version": __version__}

    @app.get("/api/update")
    def update_there_is():
        """The newer version that was published, if there is one, and the page to download it from."""
        return {"version": news.newer(), "page": updates.PAGE}

    @app.get("/api/network")
    def network():
        """`secure` is the port of the https address, where other devices lend their microphone."""
        return {"addresses": [f"http://{ip}:{port}" for ip in lan_addresses()] if app.state.lan else [], "secure": port + 1 if app.state.secure else None}

    @app.get("/api/models")
    def installed_models():
        fetched = store.home / lyrics.WEIGHTS
        return {"models": models.installed(fetched), "folders": {"app": str(models.HERE), "fetched": str(fetched)}}

    @app.get("/api/library")
    def shelf():
        """`shared` is when the person chose the folder, and other computers may use it too."""
        return {"folder": str(store.root), "shared": store.root != store.home}

    def add(asked: str, bring: Callable[[Path], tuple[Path, str]], voice: bool) -> dict:
        """A new song. `bring` puts the file in the folder of the song, and says where it is and what to call it. `asked` is the file or the link the person gave.
        Without `voice`, its notes are not looked for until someone asks."""
        with work.listed("chords", "bringing", name=asked, asked=asked) as task:
            return bring_in(task, bring, {} if voice else {"voiceLater": True})

    def bring_in(task: dict, bring: Callable[[Path], tuple[Path, str]], wishes: dict) -> dict:
        song_id = secrets.token_hex(6)
        folder, media = store.begin(song_id), None
        try:
            media, title = bring(folder)
            task["name"] = title
            work.turn(task)
            origin = {"file": title, "size": media.stat().st_size}  # to know it again, also if the person changes the title
            if trouble.locked(about(media)):
                raise UnreadableMedia
            result = analyse(media, folder / HEARD, trouble.longest() * 60)
            breathe()
            looks = {"artist": artist_of(media), "cover": library.keep_cover(folder, media, result["duration"]), "lacks": lacks(media, result["duration"])}
            if media.suffix not in PLAYABLE:
                media = web_copy(media)
            song = {"id": song_id, "title": title, "created": time.time(), "revision": 0, "jazzLevel": 2,
                    "media": media.name, "video": has_video(media), **origin, **looks, **wishes, **new_chart(result)}
            work.settle(task)
            store.save(song)
            (folder / HALF).unlink(missing_ok=True)
            return song
        except UnreadableMedia:
            why = trouble.unreadable(media)
            shutil.rmtree(folder)
            raise HTTPException(422, why)
        except TooLong:
            shutil.rmtree(folder)
            raise HTTPException(422, tr("Esa grabación es muy larga para la memoria de esta computadora: aquí el máximo son {n} minutos. Córtala en partes con un editor de audio y añádelas por separado.", n=trouble.longest()))
        except links.BadLink as problem:
            shutil.rmtree(folder)
            raise HTTPException(422, str(problem))
        except BaseException:
            shutil.rmtree(folder, ignore_errors=True)
            raise

    @app.post("/api/songs")
    def add_file(file: UploadFile, voice: Annotated[bool, Form()] = True):
        name = Path((file.filename or tr("Canción")).replace("\\", "/")).name

        def bring(folder: Path) -> tuple[Path, str]:
            media = folder / f"source{Path(name).suffix.lower()}"
            with media.open("wb") as out:
                shutil.copyfileobj(file.file, out)
            return media, Path(name).stem[:200] or tr("Canción")
        return add(name, bring, voice)

    @app.post("/api/songs/link")
    def add_link(link: Link):
        return add(link.url, lambda folder: links.fetch(link.url, folder), link.voice)

    def waits_for_voice(song: dict) -> bool:
        """When the song was added nobody wanted the notes of the voice, and nothing has needed them since."""
        return song.get("voiceLater", False) and not (store.folder(song["id"]) / MELODY).is_file()

    @app.get("/api/songs/{song_id}")
    def read(song_id: str):
        song = store.load(song_id)
        return {"revision": 0, "jazzKept": [], "jazzPicks": [], "jazzEdits": [], "transpose": 0, **song, "jazzLevel": reharmony.jazz_level(song),
                "voiceLater": waits_for_voice(song)}

    @app.get("/api/songs/{song_id}/options")
    def other_chords(song_id: str, start: Annotated[float, Query(ge=0)], end: float):
        """What else could sound between two beats, whatever the chart says there now."""
        song = store.load(song_id)
        first, last = math.floor(start), math.ceil(min(end, len(song["beats"])))
        if first >= last:
            raise HTTPException(422, tr("Ese tramo no está en la canción."))
        heard = store.folder(song_id) / HEARD
        if not heard.is_file() or not fits(heard, song["beats"]):
            with hearing:  # opening a song and touching a chord can both ask before it is ready
                if not heard.is_file() or not fits(heard, song["beats"]):
                    hear_again(store.recording(song), song, heard)
        return options(heard, first, last)

    def sung(song: dict, latest: bool = False) -> list[dict]:
        """The melody, written for the chords the song has now. The first time a song needs it, it listens to the voice.
        While it is listened to again the one there was is good, unless what is wanted is the `latest`."""
        found = store.folder(song["id"]) / MELODY
        if not found.is_file():
            listen_to(song, soon=True).result()
        elif latest and (going := voices.get(song["id"])):
            wait([going])
        return melody.tidy(melody.load(found), song)

    def listen_to(song: dict, soon: bool = False, again: bool = False) -> Future:
        """Has the voice of a song listened to when its turn comes, or before the others if someone waits for it. All who need it wait for the same time, so it is cancelled for all of them at once.
        If it already was, that is enough, unless it has to be done `again`."""
        song_id = song["id"]
        found = store.folder(song_id) / MELODY

        def listen():
            problem = None
            try:
                with work.listed("voice", "waiting", song=song_id) as task:
                    work.turn(task, soon)
                    with hearing:
                        notes = melody.listen(store.recording(song))
                    work.settle(task)
                    melody.keep(found, notes)
                for old in OLD_MELODIES:
                    found.with_name(old).unlink(missing_ok=True)
            except BaseException as error:
                problem = error
                if isinstance(error, Dropped):
                    if not found.is_file():
                        leave_for_later(song_id)
                elif not isinstance(error, (Away, KeyError)):
                    trouble.keep(error)
                if again and not isinstance(error, (Dropped, KeyError)):
                    unvoiced[song_id] = joined(tr("No se pudo volver a escuchar la voz de esta canción."), str(error) if isinstance(error, Away) else trouble.reason(error))
            with asking:
                del voices[song_id]
            future.set_exception(problem) if problem else future.set_result(None)

        with asking:
            if song_id in voices:
                if soon:
                    work.hurry(song_id, "voice")
                return voices[song_id]
            future = Future()
            if found.is_file() and not again:
                future.set_result(None)
                return future
            voices[song_id] = future
            unvoiced.pop(song_id, None)
        Thread(target=copy_context().run, args=(listen,), name="voice", daemon=True).start()  # what goes wrong is told in the language of whoever asked
        return future

    def leave_for_later(song_id: str) -> None:
        """Opening the song does not start again what the person cancelled. There is a button there to ask for it."""
        try:
            with writing:
                store.save({**store.load(song_id), "voiceLater": True})
        except (KeyError, FileNotFoundError):
            pass  # deleted meanwhile

    desk = lyrics.Desk(store, lambda song: sung(song, latest=True))

    def heard_so_far(song_id: str) -> dict:
        """What there is of a song besides its chords."""
        voice, words = store.folder(song_id) / MELODY, desk.saved(song_id)
        return {"voice": "none" if not voice.is_file() else "ready" if melody.load(voice) else "silent",
                "voiceProblem": unvoiced.get(song_id),
                "lyrics": "failed" if desk.jobs.get(song_id, {}).get("status") == "failed" else words.get("source", "written") if words.get("lines")
                else "silent" if words.get("source") == "heard" else "none"}

    @app.get("/api/work")
    def at_work():
        """What is being listened to and what waits, in the order it was asked for. The lyrics also listen to the voice, and that is not told apart."""
        # While the lyrics only wait, the voice is told apart: it can be listened to before.
        words = [{"id": f"lyrics-{song_id}", "kind": "lyrics", "song": song_id, **job, "status": "waiting" if job["step"] == "queue" else "working"}
                 for song_id, job in list(desk.jobs.items()) if job["status"] == "working"]
        busy = {task["song"] for task in words if task["status"] == "working"}
        return [task for task in work.now() if task["kind"] != "voice" or task["song"] not in busy] + words

    @app.delete("/api/work/{task_id}")
    def drop(task_id: str):
        """Cancels what waits or is going on. The lyrics have their own way to stop."""
        return {"dropped": work.drop(task_id)}

    @app.get("/api/songs/{song_id}/melody")
    def melody_of(song_id: str):
        return sung(store.load(song_id))

    @app.post("/api/songs/{song_id}/melody")
    def ask_for_melody(song_id: str, again: bool = False):
        """Listens to the voice when its turn comes, without making anyone wait for the answer. What there was stays until then."""
        listen_to(store.load(song_id), again=again)
        return {"asked": True}

    def in_new_key(song_id: str) -> tuple[dict, list[dict]]:
        """The song and its melody in the key the person chose."""
        song = store.load(song_id)
        return transpose.moved(song), transpose.melody(sung(song), transpose.distance(song))

    @app.get("/api/songs/{song_id}/reharmony")
    def reharmonised(song_id: str):
        """It names chords and notes, so unlike the chart it comes in the new key, and says which one that was."""
        song, notes = in_new_key(song_id)
        return {**reharmony.reharmonise(song, notes), "transpose": transpose.distance(song)}

    @app.put("/api/songs/{song_id}")
    def update(song_id: str, edits: Edits):
        with writing:
            song = store.load(song_id)
            revision = song.get("revision", 0)
            if edits.revision == revision - 1 and all(song.get(name) == value for name, value in edits.model_dump(exclude={"revision"}).items()):
                return {"revision": revision}  # it was stored, but the answer was lost on the way and the page tries again
            if edits.revision != revision:
                raise HTTPException(409, tr("Esta canción se corrigió en otro dispositivo o pestaña."))
            total = len(song["beats"])
            beats = [c.beat for c in edits.chords]
            keys = [k.beat for k in edits.keys]
            for order in (beats, edits.bars, keys, [e.beat for e in edits.jazzEdits]):
                if order != sorted(set(order)) or any(not 0 <= b < total for b in order):
                    raise HTTPException(422, tr("Los acordes, los compases o las tonalidades no están en orden."))
            if keys[0] != 0:
                raise HTTPException(422, tr("Falta la tonalidad del principio."))
            store.save({**song, **edits.model_dump(), "revision": revision + 1})
        return {"revision": revision + 1}

    @app.delete("/api/songs/{song_id}")
    def delete(song_id: str):
        for task in work.now():
            if task["song"] == song_id:
                work.drop(task["id"])
        desk.stop(song_id)
        with writing:
            store.delete(song_id)
        return {"deleted": True}

    @app.get("/api/songs/{song_id}/media")
    def media(song_id: str):
        song = store.load(song_id)
        return FileResponse(store.recording(song))

    @app.get("/api/songs/{song_id}/sound")
    def sound(song_id: str, rate: Annotated[int, Query(ge=8000, le=192000)], start: Annotated[int, Query(ge=0)],
              frames: Annotated[int, Query(ge=1, le=2_000_000)], semitones: Semitones = 0, voice: bool = True):
        """A stretch of the recording as plain samples, which the page plays by the same clock as the chords."""
        media = store.recording(store.load(song_id))
        return Response(recordings.part(media if voice else without_voice(song_id, media), rate, start, frames, semitones), media_type="application/octet-stream")

    def without_voice(song_id: str, media: Path) -> Path:
        """The first time it takes some seconds."""
        band = store.beside(song_id, BAND)
        if not band.is_file():
            with parting:
                if not band.is_file():
                    draft = band.with_name(f"draft-{BAND}")
                    encode(melody.band(media), melody.STEREO_RATE, draft)
                    swap(draft, band)
        return band

    @app.get("/api/songs/{song_id}/pdf")
    def chart(song_id: str, version: Literal["original", "jazz"] = "original", with_lyrics: Annotated[bool, Query(alias="lyrics")] = False):
        lines = store.lyrics(song_id).get("lines", []) if with_lyrics else []
        if with_lyrics and not lines:
            raise HTTPException(422, tr("Esta canción todavía no tiene letra. Escríbela o pégala, o exporta el PDF sin ella."))
        if not lettering.writes("".join(text for line in lines for *_, text in line)):
            raise HTTPException(422, tr("El PDF todavía no puede escribir la letra en este alfabeto. Expórtalo sin ella."))
        if version == "original":
            song = transpose.moved(store.load(song_id))
        else:
            song, notes = in_new_key(song_id)
            song = reharmony.jazz_song(song, reharmony.reharmonise(song, notes))
        return Response(pdf.render(song, lines), media_type="application/pdf")

    @app.get("/api/songs/{song_id}/text")
    def plain(song_id: str, version: Literal["original", "jazz"] = "original"):
        if version == "original":
            return Response(text.render(transpose.moved(store.load(song_id))), media_type="text/plain")
        song, notes = in_new_key(song_id)
        plan = reharmony.reharmonise(song, notes)
        return Response(text.render(reharmony.jazz_song(song, plan), text.reasons(song, plan)), media_type="text/plain")

    @app.get("/api/songs/{song_id}/midi")
    def voice(song_id: str):
        song, notes = in_new_key(song_id)
        if not notes:
            raise HTTPException(422, tr("No se oye a nadie cantar en esta canción, así que no hay melodía que exportar."))
        return Response(midi.render(song, notes), media_type="audio/midi")

    app.state.mover = Mover(store, writing, lambda: bool(at_work()))
    app.include_router(library.routes(store, writing, work, heard_so_far))
    app.include_router(lyrics.routes(desk))

    web = Path(__file__).parent / "web"
    if web.is_dir():
        app.mount("/", StaticFiles(directory=web, html=True))
    return app
