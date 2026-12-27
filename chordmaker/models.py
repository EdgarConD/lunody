"""What the app installs to listen to music: every model, what it is for, how much room it takes, who made it and under which licence.

A licence is written here as its authors give it. `note` says what they leave unclear, or what else there is to know."""
from pathlib import Path

from . import weights
from .translate import tr

HERE = Path(__file__).parent / "models"

# `files` come with the app, and `folder` is one of those that weights.py fetches. The files of the placer say what to do with the numbers in its folder.
MODELS = [
    {"use": "Acordes", "name": "BTC", "files": ["btc_large.onnx"],
     "what": "Reconoce qué acorde suena en cada momento.",
     "by": "Jonggwon Park y otros, 2019", "licence": "MIT", "link": "https://github.com/jayg996/BTC-ISMIR19",
     "note": "La licencia es la del proyecto que incluye el modelo; sus autores no dicen nada aparte sobre él. Aprendió de grabaciones comerciales, que no vienen en la app."},
    {"use": "Tipo de acorde", "name": "Red propia", "files": ["refiner.npz"],
     "what": "Afina lo que oye la anterior: distingue mejor maj7, m7b5, dim y aug.",
     "by": "Harmoscope", "licence": "MIT",
     "note": "Aprendió de canciones generadas y de las grabaciones de guitarra de GuitarSet (CC BY 4.0)."},
    {"use": "Pulso y compases", "name": "Beat This!", "files": ["beat_this_small.onnx", "beat_this_pieces.onnx", "mel_spectrogram.onnx"],
     "what": "Encuentra cada pulso y dónde empieza cada compás.",
     "by": "Francesco Foscarin y otros, 2024. Convertido por danigb", "licence": "MIT", "link": "https://github.com/CPJKU/beat_this",
     "note": "La licencia cubre el modelo. Sus autores avisan que parte de la música con que aprendió tiene derechos reservados."},
    {"use": "Separar la voz", "name": "Spleeter", "files": ["spleeter_vocals.onnx", "spleeter_accompaniment.onnx"],
     "what": "Aparta la voz de los instrumentos, para oír las notas y la letra.",
     "by": "Deezer, 2020. Convertido por csukuangfj", "licence": "MIT", "link": "https://github.com/deezer/spleeter",
     "note": "El artículo de sus autores dice que el modelo también es MIT. La página del proyecto solo lo dice del código."},
    {"use": "Notas de la voz", "name": "FCPE", "files": ["fcpe.onnx"],
     "what": "Sigue la altura de la voz para escribir las notas que canta.",
     "by": "CNChTu, 2023", "licence": "MIT", "link": "https://github.com/CNChTu/FCPE",
     "note": "La licencia es la del paquete que incluye el modelo. Sus autores no dicen con qué voces aprendió."},
    {"use": "Tu voz al cantar", "name": "SwiftF0", "files": ["swiftf0.bin", "swiftf0.wasm"],
     "what": "Oye en el micrófono qué nota cantas. Funciona dentro del navegador: tu voz no sale de él.",
     "by": "Lars Nieradzik, 2025", "licence": "MIT", "link": "https://github.com/lars76/swift-f0",
     "note": "La licencia cubre el modelo. Su autor avisa que parte de los datos con que aprendió no permite uso comercial."},
    {"use": "Escribir la letra", "name": "Qwen3-ASR 1.7B", "folder": "writer",
     "what": "Escucha la voz y escribe lo que canta. No hace falta si pegas tú la letra.",
     "by": "Qwen (Alibaba). Convertido por craigandrews", "licence": "Apache 2.0", "link": "https://huggingface.co/Qwen/Qwen3-ASR-1.7B"},
    {"use": "Sincronizar la letra", "name": "Omnilingual ASR CTC 300M", "files": ["placer_ears.onnx", "placer.onnx"], "folder": "placer",
     "what": "Encuentra el momento en que se canta cada palabra.",
     "by": "Meta. Convertido por OpenVoiceOS", "licence": "Apache 2.0", "link": "https://github.com/facebookresearch/omnilingual-asr",
     "note": "Harmoscope hace sus cuentas en otro orden para tardar menos. Lo que aprendió no cambia."},
]


def installed(fetched: Path) -> list[dict]:
    """Every model with its bytes: all of them, and the ones that are on this computer now."""
    out = []
    for model in MODELS:
        about = {k: v for k, v in model.items() if k not in ("files", "folder")}
        if "folder" in model:
            size = sum(bytes_ for bytes_, _ in weights.FOLDERS[model["folder"]][2].values())
            here = size - weights.missing(fetched, model["folder"])
        else:
            size = here = sum((HERE / name).stat().st_size for name in model["files"])
        out.append({**about, **{k: tr(about[k]) for k in ("use", "name", "what", "by", "note") if k in about}, "size": size, "here": here, "optional": "folder" in model})
    return out
