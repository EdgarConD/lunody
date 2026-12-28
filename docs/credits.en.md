# Credits and licenses

[Español](creditos.md) · **English** · [简体中文](credits.zh-CN.md) · [Back to the start](../README.md)

- Chords: [BTC](https://github.com/jayg996/BTC-ISMIR19), Park et al., ISMIR 2019 (MIT).
- Type of chord (maj7, m7b5, dim, aug): a network of its own, trained with songs generated with the FluidR3 sound bank (Frank Wen, MIT) and with [GuitarSet](https://zenodo.org/records/3371780), Xi et al., ISMIR 2018 (CC BY 4.0).
- Beat and bars: [Beat This!](https://github.com/CPJKU/beat_this), Foscarin et al., ISMIR 2024, converted by [beat-this-rs](https://github.com/danigb/beat-this-rs) (MIT).
- Voice separated from the music: [Spleeter](https://github.com/deezer/spleeter), Hennequin et al., [JOSS 2020](https://doi.org/10.21105/joss.02154) (MIT), converted by [sherpa-onnx](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems).
- Pitch of the voice: [FCPE](https://github.com/CNChTu/FCPE) (MIT).
- Note of whoever sings into the microphone: [SwiftF0](https://github.com/lars76/swift-f0), Lars Nieradzik (MIT).
- Lyrics: [Qwen3-ASR 1.7B](https://github.com/QwenLM/Qwen3-ASR) (Apache 2.0), converted by [craigandrews](https://huggingface.co/craigandrews/qwen3-asr-1.7b-onnx-int4-merged). Moment of each word: [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) CTC 300M (Apache 2.0), converted by [OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports/omnilingual-asr-ctc-300m-onnx). They are downloaded separately.
- Reading audio and video: [FFmpeg](https://ffmpeg.org/) (GPL). It does not come with the project: [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) downloads it during installation. The Mac app brings its own, made from its code without the GPL parts (LGPL).
- Sounds of the chords: the grand piano is [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html), by Alexander Holm (CC BY 3.0); the others come from the FluidR3 bank, by Frank Wen (MIT).
- Fonts: Archivo and Fredoka (OFL), DejaVu and [Noto Sans](https://github.com/notofonts/noto-cjk) (OFL), trimmed to the regular weight and the characters needed.

The code of Lunody is under the MIT license. The licenses of everything else are in [`licenses/`](../licenses). Several models learned from copyrighted music or from data that does not allow commercial use; that music is not included here, and the "Models" button of the app tells what is known about each one.
