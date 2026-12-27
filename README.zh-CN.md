<p align="center"><img src="docs/images/banner.svg" alt="Harmoscope" width="100%"></p>

<p align="center"><b>识别歌曲的和弦，并与录音同步显示。</b><br>可以修改、跟弹、试听爵士版，并导出为 PDF。</p>

<p align="center"><a href="README.md">English</a> · <a href="README.es.md">Español</a> · <b>简体中文</b></p>

<p align="center">
  <img src="docs/images/badge-systems.svg" alt="Windows、Mac 和 Linux">
  <a href="LICENSE"><img src="docs/images/badge-license.zh.svg" alt="MIT 许可证"></a>
  <a href="https://ko-fi.com/edgarcond"><img src="docs/images/badge-kofi.zh.svg" alt="在 Ko-fi 上支持"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/chords-dark.zh.png">
  <img src="docs/images/chords-light.zh.png" alt="Harmoscope 中的一首歌：正在响的和弦、它的钢琴图、人声音符，以及和弦下方带歌词的和弦谱" width="100%">
</picture>

所有处理都在你的电脑上完成，不需要显卡，也不会把音乐上传到网络。只有在你通过链接添加歌曲，或需要下载某些内容（例如歌词模型）时才会联网，而且会事先告诉你。打开时，它还会向 GitHub 查询是否有新版本，不会发送你的任何内容。

## 功能

<table>
  <tr>
    <td width="56"><img src="docs/images/icon-chords.svg" width="40" alt=""></td>
    <td width="44%"><b>识别和弦</b><br>支持音频和视频，包括低音、小节和转调。</td>
    <td width="56"><img src="docs/images/icon-correct.svg" width="40" alt=""></td>
    <td width="44%"><b>随手修改</b><br>标出存疑的和弦，并根据听到的声音给出最可能的选项。</td>
  </tr>
  <tr>
    <td><img src="docs/images/icon-jazz.svg" width="40" alt=""></td>
    <td><b>提供爵士版</b><br>分三个程度，每处可有多个选项，并说明理由。</td>
    <td><img src="docs/images/icon-diagrams.svg" width="40" alt=""></td>
    <td><b>教你怎么弹</b><br>钢琴图和吉他图随歌曲同步变化。</td>
  </tr>
  <tr>
    <td><img src="docs/images/icon-voice.svg" width="40" alt=""></td>
    <td><b>写出人声音符</b><br>用麦克风演唱时，会把你的音高线画在原唱之上。</td>
    <td><img src="docs/images/icon-lyrics.svg" width="40" alt=""></td>
    <td><b>同步歌词</b><br>可以自动写出，也可以用你粘贴的歌词。此功能可选。</td>
  </tr>
  <tr>
    <td><img src="docs/images/icon-key.svg" width="40" alt=""></td>
    <td><b>变调和变速</b><br>和弦与录音一起改变，还能循环你选的小节。</td>
    <td><img src="docs/images/icon-export.svg" width="40" alt=""></td>
    <td><b>导出</b><br>PDF（可带歌词）、文本和 MIDI。</td>
  </tr>
</table>

应用提供西班牙语、英语和简体中文界面，以及浅色和深色外观。

### 爵士版

<img src="docs/images/jazz.zh.png" alt="同一首歌的爵士版，每个和弦下方都有钢琴图" width="100%">

### 人声视图

<img src="docs/images/voice.zh.png" alt="人声视图：放大显示演唱的音符，下方是歌词与和弦" width="100%">

### 你的歌曲

<img src="docs/images/home.zh.png" alt="歌曲库：每首歌都有一张根据和声绘制的封面" width="100%">

<sub>截图中的歌曲是专为本说明创作的。</sub>

## 如何打开

不需要显卡，也不需要高性能电脑。模型很小，用普通处理器就能运行：

| | 最低配置 | 推荐配置 |
|---|---|---|
| 显卡 | 不需要 | 不需要 |
| 内存（RAM） | 8 GB | 16 GB |
| 处理器 | 双核 64 位 Intel 或 AMD，或任意 Apple 芯片 | 四核或更多 |
| 系统 | Windows 10 或 11、macOS 14（Apple 芯片）或 13（Intel）、Linux | 相同 |
| 磁盘空间 | 1 GB | 3.1 GB，这样应用还可以自动写歌词 |

识别一首四分钟歌曲的和弦，在 8 GB 内存的 MacBook Air M1 上用了 7 秒，在配备 Ryzen 5 8600G 的台式机上用了 8 到 10 秒，在配备 Ryzen 5 5500U 和 8 GB 内存的笔记本电脑上用了约 20 秒。安装后的第一首歌需要更久，有时要几分钟，因为应用要先做准备。

- **Windows 10 或 11：** 点击绿色的 **Code** 按钮，选择 "Download ZIP" 下载项目，解压后双击 `Harmoscope.exe`。第一次运行时，它会说明要下载什么（约 190 MB：Python 和分析音频所需的软件包），并保存在同一个文件夹里，不需要管理员权限。准备好后，点击“在浏览器中打开”即可使用。只要那个窗口开着，Harmoscope 就一直在运行。
- **Mac：** 从 [Releases](https://github.com/EdgarConD/harmoscope/releases/latest) 下载 `Harmoscope.dmg`，打开后把 Harmoscope 拖到“应用程序”。所需的一切都在里面，支持 Apple 芯片（macOS 14 或更高版本）和 Intel（macOS 13 或更高版本）的 Mac。第一次打开时需要允许它运行，方法见下文。
- **Linux：** 安装 3.10 到 3.14 之间的 Python，像在 Windows 上那样下载项目，在它的文件夹中打开终端，输入 `sh iniciar.sh`。第一次运行时会下载软件包，然后在浏览器中打开应用。

在电脑上，地址是 <http://127.0.0.1:8765>。

`Harmoscope.exe` 必须留在原来的文件夹里，因为它要打开旁边的文件；想放到桌面，请创建快捷方式。它没有数字签名，所以 Windows 可能会提示发布者未知。它的源代码在 `launcher/` 中。

<details>
<summary><b>第一次在 Mac 上打开</b></summary>
<br>

这个应用没有在 Apple 注册，因为每年需要 99 美元，所以 Mac 不会直接打开它：

1. 双击 Harmoscope。系统会提示 Apple 无法验证它：关闭提示，不要移到废纸篓。
2. 打开“系统设置”的“隐私与安全性”，滚动到底部，点按“仍要打开”。
3. 输入密码确认。以后不会再询问。

它的源代码在 `mac/` 中。
</details>

<details>
<summary><b>歌曲保存在哪里</b></summary>
<br>

你的歌曲和修改与程序分开保存：

| 系统 | 文件夹 |
|---|---|
| Windows | `%LOCALAPPDATA%\Harmoscope\library` |
| Mac | `~/Library/Application Support/Harmoscope/library` |
| Linux | `~/.local/share/harmoscope/library` |

想保存到别处，请在 Harmoscope 窗口中点击“更改文件夹”（Linux 上使用 `./iniciar.sh --songs 文件夹`）。如果选择 iCloud、Google Drive 或 OneDrive 的文件夹，并在另一台电脑上选择同一个，两台电脑就会有相同的歌曲和修改。已有的歌曲会复制过去，原来的不会删除。模型不会上传到云端。

> [!TIP]
> 换电脑之前，请等云盘同步完成。如果在此之前两台电脑都修改了同一首歌，会保留最后到达的版本，另一个版本放在“以前的版本”中。

0.41 及更早的版本把它们放在用户目录的 `Chord Maker` 文件夹中；应用第一次打开时会自动移过来。
</details>

<details>
<summary><b>更换为新版本</b></summary>
<br>

有新版本时，应用会在歌曲上方提示，并附上下载链接。你的歌曲、修改和已下载的模型都会保留。更换前请先关闭 Harmoscope。

- **Windows 和 Linux：** 在 [Releases](https://github.com/EdgarConD/harmoscope/releases/latest) 下载 "Source code (zip)"，解压后把里面的内容复制到你的 Harmoscope 文件夹，并同意替换。如果新版本需要其他软件包，打开时会自动下载。
- **Mac：** 下载 `.dmg`，把 Harmoscope 拖到“应用程序”，并同意替换。
</details>

### 在 iPad 或手机上

在 Harmoscope 窗口中打开“允许同一 Wi-Fi 中的其他设备”，用 iPad 的相机对准二维码，或输入旁边显示的地址。在 Linux 上，运行 `./iniciar.sh --lan` 会显示地址。如果 Windows 询问防火墙，请允许专用网络；如果 Mac 询问是否接受传入连接，请允许。

> [!NOTE]
> 打开期间，同一网络中的任何人都能查看和修改你的歌曲。

<details>
<summary><b>用 iPad 或手机的麦克风演唱</b></summary>
<br>

这需要安全连接，因为浏览器只在安全连接下提供麦克风。点击麦克风时，应用会带你前往。第一次打开时，Safari 会提示连接不是私密连接，因为证书由你自己的电脑生成，没有其他机构担保：点击“显示详细信息”，再点击“访问此网站”。如果电脑在 Wi-Fi 中的地址变了，可能会再次提示。公司管理的手机可能不允许这样做；其他功能不受影响。
</details>

### 卸载

在 Windows 上，点击 Harmoscope 窗口中的“卸载”，或在“设置”的“应用”中找到它。它会删除程序、Python 和下载过的所有内容。除非你选择一并删除，否则歌曲会保留；你自己选择的文件夹不受影响。
在 Mac 上，把 Harmoscope 从“应用程序”拖到废纸篓；在 Linux 上，删除程序所在的文件夹。歌曲会留在自己的文件夹里，如果愿意，也可以一并删除。

<details>
<summary><b>具体会删除什么</b></summary>
<br>

它只删除属于自己的内容：你放在文件夹里的其他东西会保留；如果文件夹是 git 仓库，代码也会保留。卸载由一个约 100 KB 的程序副本在 Windows 临时文件夹中完成，副本会留在那里，直到 Windows 清理。
</details>

## 如何使用

1. **添加**歌曲：选择文件、整个文件夹，或音频文件的直接链接。
2. **跟弹**：和弦谱随音乐前进。点击小节可跳到那里，按空格键播放或暂停。
3. 暂停时**修改**：点击一拍并输入和弦，或从应用给出的选项中选择。
4. **切换到爵士版**试听重新配置的和声，然后**导出**你喜欢的版本。

其余内容请看[完整指南](docs/guide.zh-CN.md)。

## 准确度

以 [GuitarSet](https://zenodo.org/records/3371780) 中 60 段吉他录音逐拍测量，演奏者是三位未用于训练的吉他手：

| 弹奏的和弦 | 大三和弦 | 小三和弦 | 7 | m7b5 | maj7 | m7 | 全部 |
|---|---|---|---|---|---|---|---|
| 写法一致 | 95% | 91% | 68% | 61% | 55% | 44% | 72% |

根音有 84% 的时间是正确的。低音、经过和弦、人声音符和歌词各有自己的测量结果和局限，详见[指南](docs/guide.zh-CN.md#准确度)。

## 开发

Harmoscope 是程序的名字；chord-maker 是内部的系统，负责听音乐并写出和弦（`chordmaker/`）。分析和服务器使用 Python，界面使用 TypeScript 和 React（`frontend/`），打开它的程序在 Windows 上使用 C#（`launcher/`），在 Mac 上使用 Swift（`mac/`）。

```
pip install -e ".[dev]"
pytest
python -m chordmaker --no-browser
```

其余内容，从界面到模型，请看[开发说明](docs/development.zh-CN.md)。

## 致谢

- 和弦：[BTC](https://github.com/jayg996/BTC-ISMIR19)，Park et al.，ISMIR 2019（MIT）。
- 和弦类型（maj7、m7b5、dim、aug）：自有网络，用 FluidR3 音色库（Frank Wen，MIT）生成的歌曲和 [GuitarSet](https://zenodo.org/records/3371780)（Xi et al.，ISMIR 2018，CC BY 4.0）训练。
- 节拍和小节：[Beat This!](https://github.com/CPJKU/beat_this)，Foscarin et al.，ISMIR 2024，转换者：[beat-this-rs](https://github.com/danigb/beat-this-rs)（MIT）。
- 人声分离：[Spleeter](https://github.com/deezer/spleeter)，Hennequin et al.，[JOSS 2020](https://doi.org/10.21105/joss.02154)（MIT），转换者：[sherpa-onnx](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems)。
- 人声音高：[FCPE](https://github.com/CNChTu/FCPE)（MIT）。
- 麦克风演唱的音高：[SwiftF0](https://github.com/lars76/swift-f0)，Lars Nieradzik（MIT）。
- 歌词：[Qwen3-ASR 1.7B](https://github.com/QwenLM/Qwen3-ASR)（Apache 2.0），转换者：[craigandrews](https://huggingface.co/craigandrews/qwen3-asr-1.7b-onnx-int4-merged)。每个词的时间：[Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) CTC 300M（Apache 2.0），转换者：[OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports/omnilingual-asr-ctc-300m-onnx)。两者需另行下载。
- 读取音频和视频：[FFmpeg](https://ffmpeg.org/)（GPL）。它不包含在本项目中，安装时由 [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) 下载。Mac 应用自带一份，由其源代码编译，不含 GPL 部分（LGPL）。
- 和弦音色：三角钢琴是 Alexander Holm 的 [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html)（CC BY 3.0）；其余来自 Frank Wen 的 FluidR3 音色库（MIT）。
- 字体：Archivo（OFL）、DejaVu 和 [Noto Sans](https://github.com/notofonts/noto-cjk)（OFL），后者裁剪为常规字重和所需字符。

Harmoscope 的代码采用 MIT 许可证。其他部分的许可证在 `licenses/` 中。有几个模型是用受版权保护的音乐或不允许商业使用的数据训练的；这些音乐不包含在这里，应用中的“模型”按钮说明了每个模型的已知情况。
