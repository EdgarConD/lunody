"""Draws launcher/icon.ico and mac/icon.icns, the mark of Lunody in the sizes Windows and the Mac ask for. Needs Pillow."""
import io
import math
import struct
from pathlib import Path

from PIL import Image, ImageDraw

BLACK, IVORY, LIME = "#141414", "#fbf8ef", "#d8f53a"
FINE = 16  # drawn this many times larger, then reduced
SMALL = 40  # pixels: up to here only the head can be made out


class Pen:
    """Draws in a box of 64 by 64, made smaller around its middle."""

    def __init__(self, side: int, scale: float):
        self.image = Image.new("RGBA", (side, side))
        self.draw, self.unit, self.scale = ImageDraw.Draw(self.image), side / 64, scale
        self.draw.rounded_rectangle((0, 0, side - 1, side - 1), 14 * self.unit, BLACK)

    def at(self, x: float, y: float) -> tuple[float, float]:
        return (32 + (x - 32) * self.scale) * self.unit, (32 + (y - 32) * self.scale) * self.unit

    def oval(self, x: float, y: float, wide: float, high: float, color: str) -> None:
        self.draw.ellipse((*self.at(x - wide, y - high), *self.at(x + wide, y + high)), color)

    def stroke(self, points: list[tuple[float, float]], width: float, color: str) -> None:
        """A line with round ends."""
        self.draw.line([self.at(*point) for point in points], color, round(width * self.scale * self.unit), "curve")
        for point in (points[0], points[-1]):
            self.oval(*point, width / 2, width / 2, color)

    def ear(self, side: int, away: float, foot: float, top: float, bottom: float, width: float, color: str) -> None:
        """Upright at that distance from the middle, and then leaning outwards around its foot, which is a point 10 or 9 from the middle."""
        turn, pivot = math.radians(9 * side), 32 + round(away) * side
        points = [(32 + away * side - pivot, y - foot) for y in (top, bottom)]
        self.stroke([(pivot + x * math.cos(turn) - y * math.sin(turn), foot + x * math.sin(turn) + y * math.cos(turn)) for x, y in points], width, color)

    def face(self, x: float, y: float, size: float) -> None:
        for side in (-1, 1):
            self.oval(x + 6.5 * side * size, y - 2 * size, 2.5 * size, 2.5 * size, BLACK)
        smile = [(x + 2.5 * size * t, y + (5.75 - 1.25 * t * t) * size) for t in (i / 8 for i in range(-8, 9))]
        self.stroke(smile, 2.2 * size, BLACK)

    def box(self, x: float, y: float, right: float, bottom: float, color: str, radius: float = 0, corners: tuple[bool, ...] = (False,) * 4) -> None:
        self.draw.rounded_rectangle((*self.at(x, y), *self.at(right, bottom)), radius * self.scale * self.unit, color, corners=corners)


def head(side: int) -> Image.Image:
    pen = Pen(side, 0.86)
    for way in (-1, 1):
        pen.ear(way, 9.5, 40, 11, 35, 14, IVORY)
        pen.ear(way, 9.5, 40, 12.9, 31.1, 5.8, LIME)
    pen.oval(32, 45, 18, 15, IVORY)
    pen.face(32, 45, 1)
    return pen.image


def whole(side: int) -> Image.Image:
    """The rabbit at the piano, in front of the moon."""
    pen = Pen(side, 0.8)
    pen.oval(32, 27, 26, 26, LIME)
    pen.box(1.6, 42.8, 62.4, 63.8, BLACK)
    for way in (-1, 1):
        for top, bottom, width, color in ((9, 27, 16, BLACK), (9, 27, 12, IVORY), (10.4, 26.6, 4.8, LIME)):
            pen.ear(way, 9, 28, top, bottom, width, color)
    for i in range(5):
        x = 4 + 11.2 * i
        pen.box(x, 45, x + (11.2 if i == 4 else 9.6), 62.5, LIME if i % 2 else IVORY, 0.8 if 0 < i < 4 else 3.5, (False, False, i != 0, i != 4))
    pen.oval(32, 32, 18.9, 15, BLACK)
    pen.oval(32, 31.5, 16.8, 12.8, IVORY)
    pen.face(32, 30.5, 0.93)
    for paw in (20, 44):
        pen.stroke([(paw, 46), (paw, 48)], 13.2, BLACK)
        pen.stroke([(paw, 46), (paw, 48)], 8.8, IVORY)
    return pen.image


def mark(size: int) -> Image.Image:
    return (head if size <= SMALL else whole)(size * FINE).resize((size, size), Image.LANCZOS)


def main():
    sizes = (16, 20, 24, 32, 40, 48, 64, 256)
    pictures = []
    for size in sizes:
        out = io.BytesIO()
        mark(size).save(out, "PNG")
        pictures.append(out.getvalue())
    head, at = struct.pack("<HHH", 0, 1, len(sizes)), 6 + 16 * len(sizes)
    for size, picture in zip(sizes, pictures):
        head += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(picture), at)
        at += len(picture)
    root = Path(__file__).parents[1]
    (root / "launcher" / "icon.ico").write_bytes(head + b"".join(pictures))
    # On a Mac the icons leave room around, for their shadow.
    framed = []
    for size in (1024, 512, 256, 128, 64, 32):
        inner = round(size * 824 / 1024)
        image = Image.new("RGBA", (size, size))
        image.paste(mark(inner), ((size - inner) // 2,) * 2)
        framed.append(image)
    framed[0].save(root / "mac" / "icon.icns", append_images=framed[1:])


if __name__ == "__main__":
    main()
