"""Song titles and lyrics in many scripts: picks, for each character, a bundled font that has it.

Arabic, Hebrew, Thai and the scripts of India are missing: they need their letters joined, stacked
or reordered, and drawString only sets one after another from left to right.
"""
import unicodedata
from functools import lru_cache
from itertools import groupby
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONTS = Path(__file__).parent / "fonts"
HEAVY, LIGHT = "DejaVuSans-Bold", "DejaVuSans"  # also Cyrillic and Greek
KOREAN, JAPANESE, TRADITIONAL, SIMPLIFIED = EAST_ASIAN = tuple(f"NotoSans{name}-Regular" for name in ("KR", "JP", "TC", "SC"))
OUTLINE = 0.04  # of the size: the line around East Asian letters that makes them bold, instead of four more fonts

Runs = list[tuple[str, str]]  # (font, text)


@lru_cache(maxsize=None)
def load(font: str) -> TTFont:
    """The East Asian fonts are large, so each one is read the first time it is needed."""
    pdfmetrics.registerFont(TTFont(font, str(FONTS / f"{font}.ttf")))
    return pdfmetrics.getFont(font)


def has(font: str, character: str) -> bool:
    return ord(character) in load(font).face.charToGlyph


def is_han(character: str) -> bool:
    return unicodedata.name(character, "").startswith("CJK ")


def is_kana(character: str) -> bool:
    return unicodedata.name(character, "").startswith(("HIRAGANA", "KATAKANA"))


def writable(text: str, encoding: str) -> bool:
    try:
        text.encode(encoding)
    except UnicodeEncodeError:
        return False
    return True


def han_font(text: str) -> str:
    """Chinese and Japanese share characters but draw some of them differently. The old national
    encodings tell them apart: each one only holds the characters its own readers use."""
    if any(map(is_kana, text)):
        return JAPANESE
    han = "".join(filter(is_han, text))
    if not han:
        return KOREAN
    for encoding, font in (("gb2312", SIMPLIFIED), ("big5", TRADITIONAL), ("shift_jis", JAPANESE)):
        if writable(han, encoding):
            return font
    return SIMPLIFIED


def writes(text: str) -> bool:
    """Whether the letters come out right. A rare Chinese character may still be missing."""
    return all(unicodedata.bidirectional(c) not in ("R", "AL") and (unicodedata.category(c)[0] != "L" or is_han(c) or any(has(f, c) for f in (LIGHT, *EAST_ASIAN)))
               for c in set(unicodedata.normalize("NFC", text)))


def runs(text: str, bold: bool = True, whole: str | None = None) -> Runs:
    """The text cut into stretches of one font. Emoji and other signs no font has are left out.
    For a word of a longer text, the whole one tells if it is Chinese or Japanese."""
    text = unicodedata.normalize("NFC", text)  # file names from a Mac spell é and 한 in pieces
    latin = HEAVY if bold else LIGHT
    fonts = list(dict.fromkeys((latin, han_font(whole or text), *EAST_ASIAN)))
    found = []
    for character in text:
        font = next((f for f in fonts if has(f, character)), None)
        if font is None and unicodedata.category(character)[0] in "LN":
            font = latin  # it draws an empty box, so a missing letter is noticed
        after_space = not found or found[-1][1] == " "
        if font and not (character == " " and after_space):
            found.append((font, character))
    return [(font, "".join(c for _, c in group)) for font, group in groupby(found, key=lambda pair: pair[0])]


def width(pieces: Runs, size: float) -> float:
    return sum(load(font).stringWidth(text, size) for font, text in pieces)


def shorten(pieces: Runs, size: float, room: float) -> Runs:
    if width(pieces, size) <= room + 0.1:
        return pieces
    end = [(HEAVY, "…")]
    while pieces and width(pieces + end, size) > room:
        font, text = pieces[-1]
        pieces = pieces[:-1] + ([(font, text[:-1])] if len(text) > 1 else [])
    if pieces:
        pieces = pieces[:-1] + [(pieces[-1][0], pieces[-1][1].rstrip())]
    return pieces + end


def draw(page, x: float, y: float, pieces: Runs, size: float, bold: bool = True) -> None:
    page.saveState()
    page.setLineWidth(size * OUTLINE)
    for font, text in pieces:
        page.setFont(font, size)
        page.drawString(x, y, text, mode=2 if bold and font in EAST_ASIAN else 0)
        x += width([(font, text)], size)
    page.restoreState()
