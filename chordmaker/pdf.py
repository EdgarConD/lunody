"""Printable chord chart, with the lyrics under the bars if they are asked for."""
import io
from pathlib import Path
from typing import NamedTuple

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from . import lettering, transpose, underlay
from .harmony import chord_name, key_name, key_at, numbered_bars
from .text import artist

FONTS = Path(__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("Chord", str(FONTS / "Archivo-Condensed.ttf")))
TEXT, BOLD = lettering.LIGHT, lettering.HEAVY
for font in (TEXT, BOLD):
    lettering.load(font)

WIDTH, HEIGHT = A4
MARGIN = 48
BARS_PER_LINE = 4
LINE = 50
STAFF = 30
LYRICS = 14  # what the lyrics add to a line
ASTRAY = 1  # beats: the furthest a word may be from its place before the bars of its line get wider


def fit(width: float, size: float, room: float, smallest: float = 5) -> float:
    """The size for a text that is this wide at the given one."""
    return max(smallest, min(size, size * room / max(1, width)))


class Bar(NamedTuple):
    number: int
    first: int
    last: int
    x: float
    width: float
    left: dict[float, float]  # where each beat starts inside the bar, and each half beat with a chord of its own

    def place(self, beat: float) -> float:
        """Where a moment between two beats falls on the page."""
        before = max(part for part in self.left if part <= beat)
        after = min((part for part in self.left if part > beat), default=before + 1)
        start, end = self.left[before], self.left.get(after, self.width - 10)
        return self.x + 6 + start + (end - start) * (beat - before) / (after - before)


class Row(NamedTuple):
    bars: list[Bar]
    words: list[underlay.Word]
    spots: list[float]
    size: float  # of the lyrics


def measure(bars: list[tuple[int, int, int]], columns: int, chords: dict[float, str], beats_per_bar: int) -> list[Bar]:
    width = (WIDTH - 2 * MARGIN) / columns
    out = []
    for column, (number, first, last) in enumerate(bars):
        # A beat with two chords takes twice the room of the others, so both can be read.
        slots = max(last - first, beats_per_bar)
        parts = [p for b in range(first, first + slots) for p in ((b, b + 0.5) if b < last and b + 0.5 in chords else (b,))]
        step = (width - 10) / len(parts)
        out.append(Bar(number, first, last, MARGIN + column * width, width, {part: i * step for i, part in enumerate(parts)}))
    return out


def rows_of(bars: list[tuple[int, int, int]], words: list[underlay.Word], chords: dict[float, str], beats_per_bar: int) -> list[Row]:
    """Four bars in each line. Where the words do not fit under them, those four take two lines, or four."""
    out = []
    for at in range(0, len(bars), BARS_PER_LINE):
        four = bars[at:at + BARS_PER_LINE]
        for columns in (BARS_PER_LINE, 2, 1):
            rows, fits = [], True
            for start in range(0, len(four), columns):
                row = measure(four[start:start + columns], columns, chords, beats_per_bar)
                sung = [word for word in words if row[0].first <= word.beat < row[-1].last]

                def place(beat: float) -> float:
                    return next(bar for bar in row if beat < bar.last).place(beat)
                size, right = underlay.SIZE, WIDTH - MARGIN
                spots = underlay.settle(sung, place, MARGIN, right, size)
                fits = fits and spots is not None and underlay.astray(sung, place, spots) <= ASTRAY * (row[0].width - 10) / beats_per_bar
                while spots is None:  # only seen if one bar alone has too many words
                    size *= 0.95
                    spots = underlay.settle(sung, place, MARGIN, right, size)
                rows.append(Row(row, sung, spots, size))
            if fits:
                break
        out += rows
    return out


def render(song: dict, lines: list[list[list]] | None = None) -> bytes:
    """`lines` are the ones of the lyrics, with the moment of each word."""
    buffer = io.BytesIO()
    page = Canvas(buffer, pagesize=A4)
    page.setTitle(song["title"])
    keys = song["keys"]
    at = {c["beat"]: chord_name(c, key_at(keys, c["beat"])) for c in song["chords"]}
    room = WIDTH - 2 * MARGIN

    title = lettering.runs(song["title"])
    size = fit(lettering.width(title, 20), 20, room, smallest=9)
    lettering.draw(page, MARGIN, HEIGHT - 62, lettering.shorten(title, size, room), size)
    top = HEIGHT - 82
    if credit := artist(song):
        lettering.draw(page, MARGIN, top + 2, lettering.shorten(lettering.runs(credit), 11, room), 11)
        top -= 16
    page.setFont(TEXT, 10)
    page.drawString(MARGIN, top, f"Tonalidad: {key_name(keys[0])}{f' (transpuesta {transpose.said(song)})' if transpose.distance(song) else ''}     "
                                 f"Tempo: {song['tempo']}     Compás: {song['beatsPerBar']}/4")
    y = top - 48

    def footer():
        page.setFont(TEXT, 8)
        page.drawString(MARGIN, 28, "Hecho con Chord Maker")
        page.drawRightString(WIDTH - MARGIN, 28, str(page.getPageNumber()))

    words = underlay.words(lines or [], song["beats"])
    for row in rows_of(numbered_bars(song), words, at, song["beatsPerBar"]):
        if y < (60 + LYRICS if row.words else 60):
            footer()
            page.showPage()
            y = HEIGHT - 80
        for column, (number, first, last, x, width, left) in enumerate(row.bars):
            page.setLineWidth(0.8)
            page.line(x, y, x, y + STAFF)
            page.line(x + width, y, x + width, y + STAFF)
            if column == 0:
                page.setFont(TEXT, 7)
                page.drawString(x, y + STAFF + 4, str(number or ""))
            for key in keys[1:]:
                if first <= key["beat"] < last:
                    page.setFont(BOLD, 8)
                    page.drawString(x + 14, y + STAFF + 4, key_name(key))
            found = [p for p in left if p < last and p in at]
            for here, end in zip(found, [left[p] for p in found[1:]] + [width - 10]):
                size = fit(pdfmetrics.stringWidth(at[here], "Chord", 17), 17, end - left[here] - 3)
                page.setFont("Chord", size)
                page.drawString(x + 6 + left[here], y + 12, at[here])
            if not found:  # the previous chord carries on
                page.setFont(TEXT, 13)
                page.drawCentredString(x + width / 2, y + 11, "%")
            page.setLineWidth(0.5)
            for b in range(first, last):
                page.line(x + 8 + left[b], y + 2, x + 8 + left[b], y + 5)
        for word, x in zip(row.words, row.spots):
            lettering.draw(page, x, y - 10, word.pieces, row.size, bold=False)
        y -= LINE + LYRICS if row.words else LINE
    footer()
    page.save()
    return buffer.getvalue()
