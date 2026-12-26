"""Printable chord chart."""
import io
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from . import lettering, transpose
from .harmony import chord_name, key_name, key_at, numbered_bars
from .text import artist

FONTS = Path(__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("Text", str(FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Chord", str(FONTS / "Archivo-Condensed.ttf")))
pdfmetrics.registerFont(TTFont("Bold", str(FONTS / "DejaVuSans-Bold.ttf")))

WIDTH, HEIGHT = A4
MARGIN = 48
BARS_PER_LINE = 4
LINE = 50
STAFF = 30


def fit(width: float, size: float, room: float, smallest: float = 5) -> float:
    """The size for a text that is this wide at the given one."""
    return max(smallest, min(size, size * room / max(1, width)))


def render(song: dict) -> bytes:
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
    page.setFont("Text", 10)
    page.drawString(MARGIN, top, f"Tonalidad: {key_name(keys[0])}{f' (transpuesta {transpose.said(song)})' if transpose.distance(song) else ''}     "
                                 f"Tempo: {song['tempo']}     Compás: {song['beatsPerBar']}/4")
    y = top - 48
    width = room / BARS_PER_LINE

    def footer():
        page.setFont("Text", 8)
        page.drawString(MARGIN, 28, "Hecho con Chord Maker")
        page.drawRightString(WIDTH - MARGIN, 28, str(page.getPageNumber()))

    for i, (number, first, last) in enumerate(numbered_bars(song)):
        column = i % BARS_PER_LINE
        if column == 0 and i:
            y -= LINE
            if y < 60:
                footer()
                page.showPage()
                y = HEIGHT - 80
        x = MARGIN + column * width
        page.setLineWidth(0.8)
        page.line(x, y, x, y + STAFF)
        page.line(x + width, y, x + width, y + STAFF)
        if column == 0:
            page.setFont("Text", 7)
            page.drawString(x, y + STAFF + 4, str(number or ""))
        for key in keys[1:]:
            if first <= key["beat"] < last:
                page.setFont("Bold", 8)
                page.drawString(x + 14, y + STAFF + 4, key_name(key))
        # A beat with two chords takes twice the room of the others, so both can be read.
        slots = max(last - first, song["beatsPerBar"])
        parts = [p for b in range(first, first + slots) for p in ((b, b + 0.5) if b < last and b + 0.5 in at else (b,))]
        step = (width - 10) / len(parts)
        left = {part: i * step for i, part in enumerate(parts)}
        found = [p for p in parts if p < last and p in at]
        for here, end in zip(found, [left[p] for p in found[1:]] + [width - 10]):
            size = fit(pdfmetrics.stringWidth(at[here], "Chord", 17), 17, end - left[here] - 3)
            page.setFont("Chord", size)
            page.drawString(x + 6 + left[here], y + 12, at[here])
        if not found:  # the previous chord carries on
            page.setFont("Text", 13)
            page.drawCentredString(x + width / 2, y + 11, "%")
        page.setLineWidth(0.5)
        for b in range(last - first):
            page.line(x + 8 + left[first + b], y + 2, x + 8 + left[first + b], y + 5)
    footer()
    page.save()
    return buffer.getvalue()
