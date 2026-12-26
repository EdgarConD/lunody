"""Printable chord chart, with the lyrics under the bars if they are asked for."""
import io
from pathlib import Path
from typing import NamedTuple

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from . import NAME, REPOSITORY, lettering, transpose, underlay
from .harmony import chord_name, key_name, key_at, numbered_bars
from .text import artist
from .translate import tr

FONTS = Path(__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("Chord", str(FONTS / "Archivo-Condensed.ttf")))
pdfmetrics.registerFont(TTFont("Brand", str(FONTS / "Archivo-ExtraBold.ttf")))  # only the letters from A to Z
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

INDIGO, ROSE, PALE = "#252c66", "#f0566c", "#aeb6e4"


def mark(page: Canvas, x: float, y: float, size: float) -> None:
    """A lens over a chord progression, from its lower left corner. Brand.tsx draws the same one."""
    page.saveState()
    page.translate(x, y + size)
    page.scale(size / 64, -size / 64)
    heights = [37, 29, 21, 33, 25]
    lens = page.beginPath()
    lens.circle(32, 32, 22)
    page.saveState()
    page.clipPath(lens, stroke=0, fill=0)
    page.setFillColor(PALE)
    for i, top in enumerate(heights):
        page.rect(12 + i * 8, top, 8, 41.2 - top, stroke=0, fill=1)
    page.rect(12, 41, 40, 14, stroke=0, fill=1)
    for i, top in enumerate(heights):
        page.setFillColor(ROSE if i == 2 else INDIGO)
        page.rect(12 + i * 8, top, 8, 7, stroke=0, fill=1)
    page.restoreState()
    page.setStrokeColor(INDIGO)
    page.setLineWidth(5)
    page.circle(32, 32, 23)
    page.restoreState()


def signature(page: Canvas) -> None:
    """The name of the app at the top right corner of the first page."""
    name, size, tight = NAME.lower(), 15.5, -0.3
    x = WIDTH - MARGIN - pdfmetrics.stringWidth(name, "Brand", size) - tight * (len(name) - 1)
    page.saveState()
    page.setFillColor(INDIGO)
    page.setFont("Brand", size)
    page.drawString(x, HEIGHT - 35, name, charSpace=tight)
    page.restoreState()
    mark(page, x - 24, HEIGHT - 39, 19)


def fit(width: float, size: float, room: float, smallest: float = 5) -> float:
    """The size for a text that is this wide at the given one."""
    return max(smallest, min(size, size * room / max(1, width)))


def write(page: Canvas, x: float, y: float, text: str, size: float, bold: bool = False) -> float:
    """A text of the app, which can be in Chinese. Returns where it ends."""
    pieces = lettering.runs(text, bold)
    lettering.draw(page, x, y, pieces, size, bold)
    return x + lettering.width(pieces, size)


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
    page.setCreator(NAME)
    signature(page)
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
    x = MARGIN
    for fact in (tr("Tonalidad: {key} (transpuesta {distance})" if transpose.distance(song) else "Tonalidad: {key}", key=key_name(keys[0]), distance=transpose.said(song)),
                 tr("Tempo: {tempo}", tempo=song["tempo"]), tr("Compás: {beats}/4", beats=song["beatsPerBar"])):
        x = write(page, x, top, fact, 10) + 16
    y = top - 48

    def footer():
        mark(page, MARGIN, 23, 14)
        start = write(page, MARGIN + 19, 28, tr("Hecho con {name}: ", name=NAME), 8)
        page.setFont(TEXT, 8)
        end = start + pdfmetrics.stringWidth(REPOSITORY, TEXT, 8)
        page.drawString(start, 28, REPOSITORY)
        page.setLineWidth(0.4)
        page.line(start, 26.5, end, 26.5)
        page.linkURL(f"https://{REPOSITORY}", (start, 24, end, 37))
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
                    write(page, x + 14, y + STAFF + 4, key_name(key), 8, bold=True)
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
