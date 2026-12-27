"""Puts in Harmoscope.app the licences of all that goes inside it: licenses.py <Resources> <folder of the code of ffmpeg> <its version>"""
import re
import shutil
import sys
from pathlib import Path

inside, ffmpeg, version = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
root, out = Path(__file__).parents[1], inside / "licenses"
shutil.copytree(root / "licenses", out)
shutil.copy(root / "LICENSE", out / "Harmoscope.txt")
shutil.copy(next(inside.glob("python-*/lib/python3*/LICENSE.txt")), out / "Python.txt")
recipe = re.search(r"make_ffmpeg\(\).*?\n\}", (root / "mac" / "build.sh").read_text("utf-8"), re.S)[0]
(out / "FFmpeg.txt").write_text(
    f"FFmpeg {version}, https://ffmpeg.org\nIts code, without changes: https://ffmpeg.org/releases/ffmpeg-{version}.tar.xz\n"
    f"How it was made, from mac/build.sh of Harmoscope:\n\n{recipe}\n\n{(ffmpeg / 'COPYING.LGPLv2.1').read_text('utf-8')}", "utf-8")

packages = out / "Python packages"
packages.mkdir()
for about in sorted(inside.glob("python-*/lib/python3*/site-packages/*.dist-info")):
    found = [file for file in sorted(about.rglob("*")) if file.is_file() and re.match(r"(licen[cs]e|copying|notice|authors)", file.name, re.I)]
    said = re.search(r"^License(?:-Expression)?: (.+)$", (about / "METADATA").read_text("utf-8", "replace"), re.M)
    name = about.name.removesuffix(".dist-info")
    texts = [f"{name}\n{said[0] if said else ''}\nhttps://pypi.org/project/{name.rpartition('-')[0]}/", *(file.read_text("utf-8", "replace") for file in found)]
    (packages / f"{name}.txt").write_text("\n\n----\n\n".join(texts), "utf-8")
