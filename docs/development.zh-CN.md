# Lunody 开发说明

[Español](desarrollo.md) · [English](development.en.md) · **简体中文** · [返回首页](../README.zh-CN.md)

```
pip install -e ".[dev]"
pytest
python -m chordmaker --no-browser     # 服务器
cd frontend && npm install && npm run dev   # 自动重新加载的界面
npm test && npm run build                   # 编译到 chordmaker/web
dotnet build launcher -c Release      # Lunody.exe，也可在 Mac 或 Linux 上编译
bash mac/build.sh                     # build/Lunody.dmg，只能在 Mac 上编译
```

Python 分析音频并提供 API（`chordmaker/`）。界面使用 TypeScript 和 React（`frontend/`）。在 Windows 上打开它的程序使用 C#（`launcher/`），基于 Windows 自带的 .NET Framework，通过标准输入和输出与 Python 通信（`chordmaker/window.py`）。在 Mac 上由 Swift 程序（`mac/`）打开，里面带有两种处理器所需的 Python、软件包和 ffmpeg。在 GitHub 的 Actions 中选择 Mac 并点击 "Run workflow"，就会构建并在两种 Mac 上测试（`mac/try.sh`）。
README 和此文件夹中的文档有西班牙语、英语和中文三个版本。修改其中一个时，请同时修改另外两个。

## 界面与文字

- 颜色只在 `frontend/src/style.css` 开头定义，浅色和深色各一份；如果某条规则使用了单独的颜色，或文字不易阅读，`npm test` 会报告。
- 代码中的文字是西班牙语，写在 `tr("…")` 里，翻译在 `chordmaker/translations/` 和 `frontend/src/translations/` 中，每种语言一个文件。修改文字时，翻译也要一起改：缺少任何一条都会编译失败或测试不通过。要添加语言，请加入它的两个文件，并在 `frontend/src/translate.ts` 中写上名称。
- 和弦图在页面中计算：`frontend/src/piano.ts` 把音符分配给两只手，`frontend/src/guitar.ts` 寻找最容易的把位；人人都会学的那些把位则列在一个表里。

## 声音

- 录音通过 Web Audio 播放，与和弦使用同一个时钟（`frontend/src/player.ts`）：服务器解码，页面分段请求采样。
- 如果采样不足，整首歌会一起等待，再一起继续。不要改用 `<video>` 或 `<audio>` 播放：在 Safari 中，卡顿之后声音会落后。
- 和弦的声音是录制的音符，每三个半音一个（`frontend/src/sounds/`），由 `frontend/src/sound.ts` 播放。每个音符按自己的速度衰减，与和弦的长短无关：否则连续的和弦听起来会轻得多。

## 歌曲、队列和链接

- 每首歌是一个文件夹，包含 `song.json`、录音、封面（`cover.jpg`）；如果重新识别过，以前的版本在 `earlier/` 中；带有 `words` 标记的只保存歌词。歌曲库的路由在 `chordmaker/library.py`。
- 歌曲文件夹在窗口中选择；`chordmaker/place.py` 记住它的位置，`moving.py` 负责复制。只属于这台电脑的内容留在默认文件夹：模型、证书，以及 `written/`（这台电脑最后写入的每首歌）。
- 云盘会保留最后到达的版本，并可能悄悄丢弃另一个。因此 `song.json` 和 `lyrics.json` 在 `hands` 中记录每台电脑写过多少次。如果文件夹中的版本没有包含这台电脑最后的修改，`store.py` 会把这台电脑的版本存入 `earlier/`，并加上 `crossed` 标记（`chordmaker/memory.py`）。请始终通过 `Store` 读写这两个文件。
- 队列在 `chordmaker/work.py`，`GET /api/work` 会把它和正在处理的歌词一起返回。页面尚未发送的文件只有页面自己知道（`frontend/src/adding.ts`）；`frontend/src/work.ts` 把两个列表合在一起。
- 链接由 `chordmaker/links.py` 下载。由于同一网络中的任何人都能粘贴链接，它只连接公共地址，也只打开不会引向其他文件的格式。

## 人声与麦克风

- 去掉原唱时，播放的是录音减去 `chordmaker/melody.py` 分离出的人声。第一次使用时生成，保存在歌曲文件夹的 `band.flac` 中；如果选择了其他文件夹，则保存在这台电脑的 `bands/` 中。可以删除。
- 麦克风由 `frontend/src/singer.ts` 打开，线条也由它绘制。`tap.ts` 用歌曲的同一个时钟采集声音，`listener.ts` 在页面之外聆听，`hearing.ts` 平衡音量，并把人声与从扬声器传入的歌曲分开。音符由 SwiftF0 识别，这是在 `pitch.ts` 中手写的小型网络；`tools/pitch.c` 是其中较慢的部分，编译为 `swiftf0.wasm`。
- 不要启用 `echoCancellation` 或 `noiseSuppression`：它们为通话而设计，会抹掉跟着歌曲演唱的声音，长音尤其明显。
- 安全地址在 `chordmaker/secure.py`，使用应用端口的下一个端口。证书和密钥保存在这台电脑的 `secure` 文件夹中。

## 模型、歌词和爵士版

- 模型列表在 `chordmaker/models.py`。添加模型却没有写进去时，会有一项测试失败。
- 请用 `chordmaker/nets.py` 打开模型，它会在每个片段之后归还内存。如果不另行设置，onnxruntime 会一直占着这些内存，而应用占用的内存大部分都来自这里。
- 歌曲分成片段来听，用 `chordmaker/work.py` 中的 `side_by_side` 同时处理几个片段，每个片段占用一个核心。这比把模型的每一步分给所有核心更快。
- `chordmaker/models` 中的 `placer.onnx` 和 `placer_ears.onnx` 只说明要做哪些计算，数值在下载的模型里。如果更换了那个下载，请用 `tools/faster.py` 重新生成它。
- `beat_this_pieces.onnx` 同样不含数值：它使用 `beat_this_small.onnx` 里的数值，并且只适用于 30 秒的片段。更短的歌曲使用原来的模型。
- 歌词在 `chordmaker/lyrics.py`：`writer.py` 根据分离出的人声写歌词，`placer.py` 寻找每个词的时间，`languages.py` 识别语言。这两个模型不随应用提供：`weights.py` 会把固定版本下载一次到这台电脑的 `models` 文件夹，并校验每个文件。
- 每首歌的歌词保存在 `lyrics.json`，从人声中听到的内容保存在 `letters.npz`，这样修改后的歌词可以立即定位。
- 故障由 `chordmaker/trouble.py` 说明：它能识别磁盘已满、内存不足和无法读取的文件，根据内存决定歌曲的最长时长，并准备“反馈问题”的报告，不含路径和歌曲名称。磁盘已满时服务器返回 507，页面随即停止添加剩下的歌曲。页面部分在 `frontend/src/reporting.ts` 和 `Report.tsx`。
- 项目根目录下新增的文件或文件夹必须写进 `launcher/Uninstaller.cs` 的 `Shipped`：卸载程序只删除它认识的内容。
- 爵士版来自 `chordmaker/reharmony.py` 中编写的和声规则，不使用模型。`ideas.py` 提供不会主动推荐的想法，`opportunities.py` 回答“分析”中的问题，`roles.py` 说明每个和弦在调性中的作用。

## 发布版本

- 应用会提示 GitHub 上最新发布的版本（`chordmaker/updates.py`），所以只有在 Releases 中发布的版本才会提示。草稿和标记为 "pre-release" 的版本不会提示。
- 标签必须是 `chordmaker/__init__.py` 中的版本号，例如 `0.53.1` 或 `v0.53.1`。使用其他名称时不会有提示。
- 仓库为私有时，GitHub 不会回应，应用也不会提示。

## 工具

- `tools/export_btc.py` 从原始仓库重新生成和弦模型。
- `tools/export_melody.py` 重新生成聆听人声的模型。
- `tools/faster.py` 重新安排节拍模型和歌词对齐模型的计算顺序，用同样的数值，花更少的时间。
- `tools/export_pitch.py` 重新准备聆听麦克风的网络。
- `tools/export_sounds.py` 重新准备和弦的声音。
- `tools/export_fonts.py` 重新裁剪用于中文、日文和韩文歌名与歌词的字体。
- `tools/practice_songs.py` 和 `tools/train_refiner.py` 重新训练用于细分和弦类型的网络。
