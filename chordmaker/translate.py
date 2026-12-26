"""The app in other languages. The code has its texts in Spanish, and translations/*.json give each one in another language."""
import ctypes
import json
import locale
import os
import sys
from collections.abc import Iterable
from contextvars import ContextVar
from pathlib import Path

OWN = "es"  # the language of the texts in the code
FOLDER = Path(__file__).parent / "translations"
BOOKS: dict[str, dict[str, str]] = {path.stem: json.loads(path.read_text("utf-8")) for path in sorted(FOLDER.glob("*.json"))}

# Each request comes in the language of the page that sends it, and two devices can use different ones at once.
language: ContextVar[str] = ContextVar("language", default=OWN)


def tr(text: str, **values) -> str:
    """This Spanish text in the language of whoever asked. `values` fill the gaps, written as {name}."""
    said = BOOKS.get(language.get(), {}).get(text, text)
    return said.format(**values) if values else said


def plural(n: int, one: str, many: str, **values) -> str:
    """`one` or `many`, with the number as {n}."""
    return tr(one if n == 1 else many, n=n, **values)


def joined(*sentences: str | None) -> str:
    """One after another, without the ones that are missing. Chinese puts no space between them."""
    return tr(" ").join(filter(None, sentences))


def closest(tags: Iterable[str]) -> str:
    """The first language of the list that the app speaks, or its own. Tags look like zh-Hans-CN, zh_CN.UTF-8 or en;q=0.8."""
    for tag in tags:
        code = tag.strip().lower().replace("_", "-").split("-")[0].split(";")[0].split(".")[0]
        if code == OWN or code in BOOKS:
            return code
    return OWN


def of_system() -> str:
    """The language of this computer, for the window that starts the app."""
    if sys.platform == "win32":
        return closest([locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), ""), "en"])
    return closest([next((os.environ[name] for name in ("LC_ALL", "LC_MESSAGES", "LANG") if os.environ.get(name)), ""), "en"])
