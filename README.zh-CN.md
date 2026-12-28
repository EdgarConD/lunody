<p align="center"><img src="docs/images/banner.svg" alt="Lunody" width="100%"></p>

<p align="center"><b>识别歌曲的和弦，并与录音同步显示。</b><br>可以修改、跟弹、试听爵士版，并导出为 PDF。</p>

<p align="center"><a href="README.md">English</a> · <a href="README.es.md">Español</a> · <b>简体中文</b></p>

<p align="center">
  <img src="docs/images/badge-systems.svg" alt="Windows、Mac 和 Linux">
  <a href="LICENSE"><img src="docs/images/badge-license.zh.svg" alt="MIT 许可证"></a>
  <a href="https://ko-fi.com/edgarcond"><img src="docs/images/badge-kofi.zh.svg" alt="在 Ko-fi 上支持"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/chords-dark.zh.png">
  <img src="docs/images/chords-light.zh.png" alt="Lunody 中的一首歌：正在响的和弦、它的钢琴图、人声音符，以及和弦下方带歌词的和弦谱" width="100%">
</picture>

你的音乐只留在自己的电脑上：Lunody 就在那里分析，不需要显卡，也不会上传。它只在检查新版本和下载你要求的内容时才联网。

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

<table>
  <tr>
    <td width="50%"><b>爵士版</b><br><img src="docs/images/jazz.zh.png" alt="同一首歌的爵士版，每个和弦下方都有钢琴图" width="100%"></td>
    <td width="50%"><b>人声视图</b><br><img src="docs/images/voice.zh.png" alt="人声视图：放大显示演唱的音符，下方是歌词与和弦" width="100%"></td>
  </tr>
</table>

<sub>截图中的歌曲是专为本说明创作的。</sub>

## 安装

**Windows 10 或 11**

1. [下载 Lunody](https://github.com/EdgarConD/lunody/archive/refs/heads/main.zip) 并解压。
2. 双击 `Lunody.exe`。第一次运行时会下载所需的内容（约 190 MB）。

如果 Windows 提示发布者未知，请点击“更多信息”，再点击“仍要运行”。

**Mac**

1. 从 [Releases](https://github.com/EdgarConD/lunody/releases/latest) 下载 `Lunody.dmg`，打开后把 Lunody 拖到“应用程序”。
2. 打开它。第一次打开时 macOS 会阻止：前往“系统设置”的“隐私与安全性”，点按“仍要打开”。

**Linux**

需要 3.10 到 3.14 之间的 Python。[下载 Lunody](https://github.com/EdgarConD/lunody/archive/refs/heads/main.zip) 并解压，在它的文件夹中运行 `sh iniciar.sh`。

8 GB 内存的电脑就够用。[安装指南](docs/install.zh-CN.md)介绍了配置要求，以及如何在 iPad 上使用、在多台电脑之间共享歌曲、更新和卸载。

## 如何使用

1. **添加**歌曲：选择文件、整个文件夹，或音频文件的直接链接。
2. **跟弹**：和弦谱随音乐前进。点击小节可跳到那里，按空格键播放或暂停。
3. 暂停时**修改**：点击一拍并输入和弦，或从应用给出的选项中选择。
4. **切换到爵士版**试听重新配置的和声，然后**导出**你喜欢的版本。

其余内容请看[完整指南](docs/guide.zh-CN.md)。

## 准确度

对于未用于训练的吉他录音，根音有 84% 的时间正确，完整和弦有 72% 的时间正确。最难的是低音和短暂的经过和弦。全部测量结果见[指南](docs/guide.zh-CN.md#准确度)。

## 开发

分析部分使用 Python（`chordmaker/`），界面使用 TypeScript 和 React（`frontend/`），打开它的程序使用 C#（`launcher/`）和 Swift（`mac/`）。入门请看[开发说明](docs/development.zh-CN.md)。

## 致谢与许可证

Lunody 的代码采用 [MIT 许可证](LICENSE)。它使用了 BTC、Beat This!、Spleeter、FCPE、SwiftF0、Qwen3-ASR、Omnilingual ASR 和 FFmpeg，用 GuitarSet 训练，并采用 Salamander Grand Piano 和 FluidR3 的声音。其中一些模型是用受版权保护的音乐或不允许商用的数据训练的。作者和许可证见[致谢](docs/credits.zh-CN.md)。
