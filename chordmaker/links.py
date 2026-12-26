"""Fetches the audio or video file a link points to. The link can come from any device on the network, so it must never reach this computer or that network."""
import http.client
import ipaddress
import re
import socket
import ssl
import time
from functools import lru_cache
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote, urljoin, urlsplit

import certifi

from . import NAME, __version__
from .audio import UnreadableMedia, container, has_video
from .translate import joined, tr
from .work import breathe

LARGEST = 500 * 2 ** 20  # bytes: an hour of video in good quality
LONGEST = 15 * 60  # seconds for the whole download
PATIENCE = 20  # seconds without receiving anything
HOPS = 5
# Their rules do not let other programs download, and here that includes the servers their audio comes from.
CLOSED = {
    "YouTube": ("youtube.com", "youtu.be", "youtube-nocookie.com", "googlevideo.com"),
    "Bilibili": ("bilibili.com", "bilibili.tv", "b23.tv", "bilivideo.com", "bilivideo.cn"),
    "SoundCloud": ("soundcloud.com", "sndcdn.com"),
    "Spotify": ("spotify.com", "spotify.link", "scdn.co"),
}
# What may be opened, and how its file can end. Playlists are left out: they make ffmpeg open other files and addresses.
ENDINGS = {
    "mp3": (".mp3",), "wav": (".wav",), "flac": (".flac",), "ogg": (".ogg", ".opus", ".oga"), "aac": (".aac",), "aiff": (".aiff", ".aif"),
    "mov": (".mp4", ".m4a", ".mov", ".m4v", ".3gp"), "matroska": (".mkv", ".webm", ".mka"), "asf": (".wma", ".wmv", ".asf"), "avi": (".avi",),
    "flv": (".flv",), "mpeg": (".mpg", ".mpeg"), "mpegts": (".ts", ".mts"), "caf": (".caf",), "amr": (".amr",), "ape": (".ape",), "wv": (".wv",),
}
KNOWN = {ending for endings in ENDINGS.values() for ending in endings}
OWN_FILE = 'Si ya tienes el archivo, añádelo con "Elegir archivos".'


class BadLink(Exception):
    """Its message is for the person who pasted the link."""


def fetch(link: str, folder: Path) -> tuple[Path, str]:
    """Saves the file in the folder. Returns where it is and a title for the song."""
    until = time.monotonic() + LONGEST
    first = url = cleaned(link)
    for _ in range(HOPS):
        connection, response = ask(url)
        try:
            if response.status in (301, 302, 303, 307, 308) and response.headers["Location"]:
                url = cleaned(urljoin(url, as_sent(response.headers["Location"])))
                continue
            check(response)
            draft = folder / "link.tmp"
            save(response, draft, until)
            names = [name_in(response.headers), *(unquote(PurePosixPath(urlsplit(one).path).name) for one in (first, url))]
            name = next((n for n in names if ending_of(n) in KNOWN), next(filter(None, names), ""))
            return settle(draft, ending_of(name)), title_of(name)
        finally:
            connection.close()
    raise BadLink(tr("Ese enlace lleva de una dirección a otra sin llegar a un archivo."))


def cleaned(link: str) -> str:
    """The address with everything a browser would fix, or an explanation of why it cannot be used."""
    link = link.strip()
    if "://" not in link:
        link = f"https://{link}"
    try:
        parts = urlsplit(link)
        host, port = (parts.hostname or "").rstrip("."), parts.port
        host = host.encode("idna").decode()
    except ValueError:
        raise BadLink(tr("Ese enlace no está bien escrito. Cópialo otra vez completo."))
    if parts.scheme not in ("http", "https"):
        raise BadLink(joined(tr("Solo sirven los enlaces que empiezan por http:// o https://."), tr(OWN_FILE)))
    if ":" in host:
        raise BadLink(tr("No se pudo abrir {host}. Hace falta un enlace con el nombre del sitio.", host=host))
    if not host:
        raise BadLink(tr("Ese enlace no está bien escrito. Cópialo otra vez completo."))
    for service, domains in CLOSED.items():
        if any(host == domain or host.endswith(f".{domain}") for domain in domains):
            raise BadLink(joined(tr("Las reglas de {service} no permiten que otros programas descarguen sus canciones.", service=service), tr(OWN_FILE)))
    kept = "%/:=&?~+!$,;'@()*[]"
    query = f"?{quote(parts.query, safe=kept)}" if parts.query else ""
    return f"{parts.scheme}://{host}{f':{port}' if port else ''}{quote(parts.path or '/', safe=kept)}{query}"


def public_address(host: str, port: int) -> str:
    """The address to connect to. Whatever the link looks like, what counts is where its name leads. Only IPv4: with IPv6, the devices
    of a home can have addresses that look like anyone's on the internet."""
    found = [entry[4][0] for entry in socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)]
    for address in map(ipaddress.ip_address, found):
        if not address.is_global or address.is_multicast:
            raise BadLink(joined(tr("Ese enlace lleva a un equipo de tu propia red, no a internet."), tr(OWN_FILE)))
    return found[0]


@lru_cache
def trusted() -> ssl.SSLContext:
    """Windows and Mac do not always give Python the certificates that a browser has."""
    context = ssl.create_default_context()
    context.load_verify_locations(certifi.where())
    return context


def ask(url: str) -> tuple[http.client.HTTPConnection, http.client.HTTPResponse]:
    parts = urlsplit(url)
    host, secure = parts.hostname, parts.scheme == "https"
    port = parts.port or (443 if secure else 80)
    wire = None
    try:
        # Connected here and not by name, so that the name cannot lead somewhere else the second time it is looked up.
        wire = socket.create_connection((public_address(host, port), port), PATIENCE)
        if secure:
            wire = trusted().wrap_socket(wire, server_hostname=host)
        connection = (http.client.HTTPSConnection if secure else http.client.HTTPConnection)(host, port)
        connection.sock = wire
        connection.request("GET", parts.path + (f"?{parts.query}" if parts.query else ""), headers={"User-Agent": f"{NAME}/{__version__}", "Accept": "*/*"})
        return connection, connection.getresponse()
    except (OSError, http.client.HTTPException, UnicodeError):
        if wire:
            wire.close()
        raise BadLink(tr("No se pudo abrir {host}. Comprueba el enlace y tu conexión a internet.", host=host))
    except BaseException:
        if wire:
            wire.close()
        raise


def check(response: http.client.HTTPResponse) -> None:
    """Refuses, before downloading it, what is clearly not a song."""
    if response.status in (401, 403):
        raise BadLink(tr('Ese sitio pide iniciar sesión o no permite la descarga. Descarga el archivo desde el navegador y añádelo con "Elegir archivos".'))
    if response.status in (404, 410):
        raise BadLink(tr("En ese enlace ya no hay nada. Comprueba que esté completo."))
    if response.status != 200:
        raise BadLink(tr("Ese sitio respondió con un error ({status}). Vuelve a intentarlo más tarde.", status=response.status))
    if response.headers.get_content_type() in ("text/html", "application/xhtml+xml") and response.headers["Content-Type"]:
        raise BadLink(tr("Ese enlace abre una página, no un archivo de audio o video. Si la página tiene un botón de descarga, copia el enlace de ese botón."))
    if any(name.lower().startswith("icy-") for name in response.headers):
        raise BadLink(tr("Ese enlace es de una radio en vivo, que no tiene final. Hace falta el enlace de una sola canción."))
    if (response.length or 0) > LARGEST:
        too_large()


def too_large():
    raise BadLink(tr('Ese archivo pesa más de {size} MB, el máximo para un enlace. Descárgalo desde el navegador y añádelo con "Elegir archivos".', size=LARGEST // 2 ** 20))


def save(response: http.client.HTTPResponse, draft: Path, until: float) -> None:
    expected, received = response.length, 0
    with draft.open("wb") as out:
        while piece := following(response):
            breathe()
            received += len(piece)
            if received > LARGEST:
                too_large()
            if time.monotonic() > until:
                raise BadLink(tr('La descarga tardó demasiado. Descarga el archivo desde el navegador y añádelo con "Elegir archivos".'))
            out.write(piece)
    if expected is not None and received < expected:
        cut_short()


def following(response: http.client.HTTPResponse) -> bytes:
    try:
        return response.read1(1 << 16)  # what has arrived, so that a server that sends little by little cannot hold it
    except (OSError, http.client.HTTPException):
        cut_short()


def cut_short():
    raise BadLink(tr("La descarga se cortó antes de terminar. Vuelve a intentarlo."))


def as_sent(text: str) -> str:
    """Many sites write letters like ñ in a header as they are, and Python reads them one byte at a time."""
    try:
        return text.encode("latin-1").decode("utf-8")
    except UnicodeError:
        return text


def name_in(headers: http.client.HTTPMessage) -> str:
    """The name the site gives to the file, if any, without folders: it only becomes a title and an ending."""
    return as_sent(headers.get_filename() or "").replace("\\", "/").rsplit("/", 1)[-1]


def ending_of(name: str) -> str:
    return PurePosixPath(name).suffix.lower()


def title_of(name: str) -> str:
    stem = PurePosixPath(name).stem if ending_of(name) in KNOWN else name
    return re.sub(r"[\x00-\x1f\x7f]", "", stem).strip()[:200] or tr("Canción")


def settle(draft: Path, ending: str) -> Path:
    """Names the file after what it is, whatever the link said, once it is known to be safe to open."""
    kind = container(draft, ENDINGS)
    if ending not in ENDINGS[kind]:
        ending = ".m4a" if kind == "mov" and not has_video(draft) else ENDINGS[kind][0]
    media = draft.replace(draft.with_name(f"source{ending}"))
    if container(media, ENDINGS) != kind:  # ffmpeg also goes by the name
        raise UnreadableMedia("it changes with its name")
    return media
