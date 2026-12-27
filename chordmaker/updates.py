"""Whether there is a newer version of the app. It only asks GitHub which one was published last, and says nothing about the person or their songs."""
import http.client
import json
import re
import time
import urllib.request

from . import NAME, REPOSITORY, __version__
from .links import trusted

SITE = "https://api.github.com"
PAGE = f"https://{REPOSITORY}/releases/latest"  # where a person reads what changed and downloads it
PATIENCE = 5  # seconds
FRESH = 24 * 3600  # seconds that an answer is good for


def numbers(version: str) -> tuple[int, ...] | None:
    """Of 0.44.1 or v0.44.1. Any other name is not a version of the app."""
    return tuple(map(int, version.removeprefix("v").split("."))) if re.fullmatch(r"v?\d+\.\d+\.\d+", version, re.ASCII) else None


def published() -> str:
    """The name of the last release. GitHub leaves out the drafts and the ones marked as a trial."""
    path = REPOSITORY.removeprefix("github.com/")
    request = urllib.request.Request(f"{SITE}/repos/{path}/releases/latest", headers={"User-Agent": f"{NAME}/{__version__}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=PATIENCE, context=trusted()) as answer:
        return json.load(answer)["tag_name"]


class Updates:
    def __init__(self):
        self.last: tuple[int, ...] | None = None
        self.good_until = 0.0

    def newer(self) -> str | None:
        """The version that this one can be changed for. Without internet, or if GitHub does not answer, it is as if there were none: nobody has to do anything about it."""
        if time.monotonic() >= self.good_until:
            try:
                self.last = numbers(published())
            except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
                return None
            self.good_until = time.monotonic() + FRESH
        return ".".join(map(str, self.last)) if self.last and self.last > numbers(__version__) else None
