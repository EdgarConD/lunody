"""Lunody: detect, correct and export the chords of a song."""
import os

NAME = "Lunody"
REPOSITORY = "github.com/EdgarConD/lunody"
DONATIONS = "ko-fi.com/edgarcond"
__version__ = "0.53.2"

# onnxruntime tells Microsoft about its use unless this is there before it is imported, and Lunody says that it sends nothing of the person.
os.environ["ORT_DISABLE_TELEMETRY"] = "1"
