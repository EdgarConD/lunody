# Créditos y licencias

**Español** · [English](credits.en.md) · [简体中文](credits.zh-CN.md) · [Volver al inicio](../README.es.md)

- Acordes: [BTC](https://github.com/jayg996/BTC-ISMIR19), Park et al., ISMIR 2019 (MIT).
- Tipo de acorde (maj7, m7b5, dim, aug): red propia, entrenada con canciones generadas con el banco de sonidos FluidR3 (Frank Wen, MIT) y con [GuitarSet](https://zenodo.org/records/3371780), Xi et al., ISMIR 2018 (CC BY 4.0).
- Pulso y compases: [Beat This!](https://github.com/CPJKU/beat_this), Foscarin et al., ISMIR 2024, convertido por [beat-this-rs](https://github.com/danigb/beat-this-rs) (MIT).
- Voz separada de la música: [Spleeter](https://github.com/deezer/spleeter), Hennequin et al., [JOSS 2020](https://doi.org/10.21105/joss.02154) (MIT), convertido por [sherpa-onnx](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems).
- Tono de la voz: [FCPE](https://github.com/CNChTu/FCPE) (MIT).
- Nota de quien canta en el micrófono: [SwiftF0](https://github.com/lars76/swift-f0), Lars Nieradzik (MIT).
- Letra: [Qwen3-ASR 1.7B](https://github.com/QwenLM/Qwen3-ASR) (Apache 2.0), convertido por [craigandrews](https://huggingface.co/craigandrews/qwen3-asr-1.7b-onnx-int4-merged). Momento de cada palabra: [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) CTC 300M (Apache 2.0), convertido por [OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports/omnilingual-asr-ctc-300m-onnx). Se descargan aparte.
- Lectura de audio y video: [FFmpeg](https://ffmpeg.org/) (GPL). No viene con el proyecto: lo descarga [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) al instalar. La app de Mac lleva el suyo, hecho de su código sin las partes GPL (LGPL).
- Sonidos de los acordes: el piano de cola es [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html), de Alexander Holm (CC BY 3.0); los demás salen del banco FluidR3, de Frank Wen (MIT).
- Tipografías: Archivo y Fredoka (OFL), DejaVu y [Noto Sans](https://github.com/notofonts/noto-cjk) (OFL), recortada al peso normal y a los caracteres necesarios.

El código de Lunody tiene licencia MIT. Las licencias de lo demás están en [`licenses/`](../licenses). Varios modelos aprendieron de música con derechos reservados o de datos que no permiten uso comercial; esa música no viene aquí, y el botón "Modelos" de la app cuenta lo que se sabe de cada uno.
