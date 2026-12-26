"""Draws launcher/icon.ico, the mark of Harmoscope in the sizes Windows asks for. Needs Pillow."""
import io
import struct
from pathlib import Path

from PIL import Image, ImageDraw

TOPS = (37, 29, 21, 33, 25)
FINE = 16  # drawn this many times larger, then reduced


def mark(size: int) -> Image.Image:
    side = size * FINE
    unit = side / 64
    box = lambda *at: [round(v * unit) for v in at]
    image = Image.new("RGBA", (side, side))
    ImageDraw.Draw(image).rounded_rectangle(box(0, 0, 64, 64), 14 * unit, "#252c66")
    under, lens = Image.new("L", (side, side)), Image.new("L", (side, side))
    ImageDraw.Draw(lens).ellipse(box(10, 10, 54, 54), 255)
    for i, top in enumerate(TOPS):
        ImageDraw.Draw(under).rectangle(box(12 + i * 8, top, 20 + i * 8, 64), 255)
    image.paste("#5963b0", mask=Image.composite(under, Image.new("L", (side, side)), lens))
    draw = ImageDraw.Draw(image)
    for i, top in enumerate(TOPS):
        draw.rectangle(box(12 + i * 8, top, 20 + i * 8, top + 7), "#ff93a0" if i == 2 else "#fff")
    draw.ellipse(box(6.5, 6.5, 57.5, 57.5), outline="#fff", width=round(5 * unit))
    return image.resize((size, size), Image.LANCZOS)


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
    (Path(__file__).parents[1] / "launcher" / "icon.ico").write_bytes(head + b"".join(pictures))


if __name__ == "__main__":
    main()
