# 致谢与许可证

[Español](creditos.md) · [English](credits.en.md) · **简体中文** · [返回首页](../README.zh-CN.md)

- 和弦：[BTC](https://github.com/jayg996/BTC-ISMIR19)，Park et al.，ISMIR 2019（MIT）。
- 和弦类型（maj7、m7b5、dim、aug）：自有网络，用 FluidR3 音色库（Frank Wen，MIT）生成的歌曲和 [GuitarSet](https://zenodo.org/records/3371780)（Xi et al.，ISMIR 2018，CC BY 4.0）训练。
- 节拍和小节：[Beat This!](https://github.com/CPJKU/beat_this)，Foscarin et al.，ISMIR 2024，转换者：[beat-this-rs](https://github.com/danigb/beat-this-rs)（MIT）。
- 人声分离：[Spleeter](https://github.com/deezer/spleeter)，Hennequin et al.，[JOSS 2020](https://doi.org/10.21105/joss.02154)（MIT），转换者：[sherpa-onnx](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems)。
- 人声音高：[FCPE](https://github.com/CNChTu/FCPE)（MIT）。
- 麦克风演唱的音高：[SwiftF0](https://github.com/lars76/swift-f0)，Lars Nieradzik（MIT）。
- 歌词：[Qwen3-ASR 1.7B](https://github.com/QwenLM/Qwen3-ASR)（Apache 2.0），转换者：[craigandrews](https://huggingface.co/craigandrews/qwen3-asr-1.7b-onnx-int4-merged)。每个词的时间：[Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) CTC 300M（Apache 2.0），转换者：[OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports/omnilingual-asr-ctc-300m-onnx)。两者需另行下载。
- 读取音频和视频：[FFmpeg](https://ffmpeg.org/)（GPL）。它不包含在本项目中，安装时由 [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) 下载。Mac 应用自带一份，由其源代码编译，不含 GPL 部分（LGPL）。
- 和弦音色：三角钢琴是 Alexander Holm 的 [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html)（CC BY 3.0）；其余来自 Frank Wen 的 FluidR3 音色库（MIT）。
- 字体：Archivo 和 Fredoka（OFL）、DejaVu 和 [Noto Sans](https://github.com/notofonts/noto-cjk)（OFL），后者裁剪为常规字重和所需字符。

Lunody 的代码采用 MIT 许可证。其他部分的许可证在 [`licenses/`](../licenses) 中。有几个模型是用受版权保护的音乐或不允许商业使用的数据训练的；这些音乐不包含在这里，应用中的“模型”按钮说明了每个模型的已知情况。
