"""Printable chord chart."""
import io
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from .harmony import chord_name, note_names

FONTS = Path(__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("Text", str(FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Chord", str(FONTS / "Archivo-Condensed.ttf")))
pdfmetrics.registerFont(TTFont("Bold", str(FONTS / "DejaVuSans-Bold.ttf")))

WIDTH, HEIGHT = A4
MARGIN = 48
BARS_PER_LINE = 4
LINE = 50
STAFF = 30


def fit(text: str, font: str, size: float, room: float, smallest: float = 5) -> float:
    return max(smallest, min(size, size * room / max(1, pdfmetrics.stringWidth(text, font, size))))


def shorten(text: str, font: str, size: float, room: float) -> str:
    if pdfmetrics.stringWidth(text, font, size) <= room + 0.1:
        return text
    while text and pdfmetrics.stringWidth(text + "…", font, size) > room:
        text = text[:-1]
    return text.rstrip() + "…"


def bars_of(song: dict) -> list[tuple[int, int]]:
    """Beat ranges of each bar, with any beats before the first full bar as a pickup."""
    starts = sorted(set(song["bars"]) | {0})
    return list(zip(starts, starts[1:] + [len(song["beats"])]))


def render(song: dict) -> bytes:
    buffer = io.BytesIO()
    page = Canvas(buffer, pagesize=A4)
    page.setTitle(song["title"])
    names = note_names(song["key"]["tonic"], song["key"]["mode"])
    at = {c["beat"]: chord_name(c, names) for c in song["chords"]}
    room = WIDTH - 2 * MARGIN

    size = fit(song["title"], "Bold", 20, room, smallest=12)
    page.setFont("Bold", size)
    page.drawString(MARGIN, HEIGHT - 62, shorten(song["title"], "Bold", size, room))
    page.setFont("Text", 10)
    mode = "mayor" if song["key"]["mode"] == "major" else "menor"
    page.drawString(MARGIN, HEIGHT - 82, f"Tonalidad: {names[song['key']['tonic']]} {mode}     "
                                         f"Tempo: {song['tempo']}     Compás: {song['beatsPerBar']}/4")
    y, number = HEIGHT - 130, 1
    bars = bars_of(song)
    pickup = bars[0][1] - bars[0][0] < song["beatsPerBar"] and len(bars) > 1
    width = room / BARS_PER_LINE

    def footer():
        page.setFont("Text", 8)
        page.drawString(MARGIN, 28, "Hecho con Chord Maker")
        page.drawRightString(WIDTH - MARGIN, 28, str(page.getPageNumber()))

    for i, (first, last) in enumerate(bars):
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
            page.drawString(x, y + STAFF + 4, str(i if pickup else i + 1) if i or not pickup else "")
        slots = max(last - first, song["beatsPerBar"])
        step = (width - 10) / slots
        found = [b for b in range(first, last) if b in at]
        for here, following in zip(found, found[1:] + [first + slots]):
            size = fit(at[here], "Chord", 17, (following - here) * step - 3)
            page.setFont("Chord", size)
            page.drawString(x + 6 + (here - first) * step, y + 12, at[here])
        if not found:  # the previous chord carries on
            page.setFont("Text", 13)
            page.drawCentredString(x + width / 2, y + 11, "%")
        page.setLineWidth(0.5)
        for b in range(last - first):
            page.line(x + 8 + b * step, y + 2, x + 8 + b * step, y + 5)
    footer()
    page.save()
    return buffer.getvalue()
