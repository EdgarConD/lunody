"""Rebuild the fonts the PDF uses for the name of the app, and for titles and lyrics in Chinese, Japanese and Korean.

    pip install fonttools
    python tools/export_fonts.py

Downloads Archivo and Noto Sans from the Google Fonts repository, keeps one weight and only the characters
each font is there for, and writes chordmaker/fonts/Archivo-ExtraBold.ttf and NotoSans*-Regular.ttf.
"""
import io
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SOURCE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
OUT = Path(__file__).parent.parent / "chordmaker" / "fonts"


def is_han(code: int) -> bool:
    return 0x3400 <= code <= 0x9FFF or 0xF900 <= code <= 0xFAFF or code >= 0x20000


def is_shared(code: int) -> bool:
    """Punctuation, kana and full-width forms, which every East Asian font draws in its own way."""
    return 0x2000 <= code <= 0x33FF or 0xFE00 <= code <= 0xFFEF


def is_korean(code: int) -> bool:
    return is_shared(code) or 0x1100 <= code <= 0x11FF or 0xA960 <= code <= 0xD7FF


def han_in(encoding: str):
    def wanted(code: int) -> bool:
        return is_shared(code) or is_han(code) and bool(chr(code).encode(encoding, "ignore"))
    return wanted


is_japanese, is_traditional, is_simplified = han_in("euc_jis_2004"), han_in("big5"), han_in("gb2312")


def is_simplified_or_rare(code: int) -> bool:
    """The characters no other font has go here, so that each one is stored somewhere."""
    return is_simplified(code) or is_han(code) and not is_japanese(code) and not is_traditional(code)


def export(name: str, url: str, wanted, **axes: int) -> None:
    font = TTFont(io.BytesIO(urllib.request.urlopen(SOURCE + url).read()))
    options = subset.Options(layout_features=[], hinting=False, notdef_outline=True, name_IDs=["*"])
    cut = subset.Subsetter(options)
    cut.populate(unicodes=[code for code in font.getBestCmap() if wanted(code)])
    cut.subset(font)
    font = instancer.instantiateVariableFont(font, axes or {"wght": 400}, updateFontNames=True)
    path = OUT / f"{name}.ttf"
    font.save(path)
    print(f"{path.name}: {len(font.getBestCmap())} characters, {path.stat().st_size / 1e6:.2f} MB")


export("Archivo-ExtraBold", "archivo/Archivo%5Bwdth,wght%5D.ttf", lambda code: chr(code).isascii() and chr(code).isalpha(), wdth=100, wght=800)
export("NotoSansKR-Regular", "notosanskr/NotoSansKR%5Bwght%5D.ttf", is_korean)
export("NotoSansJP-Regular", "notosansjp/NotoSansJP%5Bwght%5D.ttf", is_japanese)
export("NotoSansTC-Regular", "notosanstc/NotoSansTC%5Bwght%5D.ttf", is_traditional)
export("NotoSansSC-Regular", "notosanssc/NotoSansSC%5Bwght%5D.ttf", is_simplified_or_rare)
