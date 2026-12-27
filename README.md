<p align="center"><img src="docs/images/banner.svg" alt="Harmoscope" width="100%"></p>

<p align="center"><b>The chords of your songs, in time with the recording.</b><br>Correct them, play along, try a jazz version and export them as a PDF.</p>

<p align="center"><b>English</b> · <a href="README.es.md">Español</a> · <a href="README.zh-CN.md">简体中文</a></p>

<p align="center">
  <img src="docs/images/badge-systems.svg" alt="Windows, Mac and Linux">
  <a href="LICENSE"><img src="docs/images/badge-license.en.svg" alt="MIT license"></a>
  <a href="https://ko-fi.com/edgarcond"><img src="docs/images/badge-kofi.en.svg" alt="Support on Ko-fi"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/chords-dark.en.png">
  <img src="docs/images/chords-light.en.png" alt="A song in Harmoscope: the chord that sounds, its piano diagram, the voice notes and the sheet with the lyrics below the chords" width="100%">
</picture>

Everything is processed on your computer, without a graphics card and without uploading your music to the internet. It only connects if you ask for a song from a link or when it downloads something it needs, such as the lyrics models, and it tells you first. When it opens it also asks GitHub whether there is a new version, without sending anything of yours.

## What it does

<table>
  <tr>
    <td width="56"><img src="docs/images/icon-chords.svg" width="40" alt=""></td>
    <td width="44%"><b>Finds the chords</b><br>Of an audio or video file, with their basses, their bars and the key changes.</td>
    <td width="56"><img src="docs/images/icon-correct.svg" width="40" alt=""></td>
    <td width="44%"><b>Lets you correct them</b><br>It marks the ones it is unsure about and offers the likeliest ones from what is heard.</td>
  </tr>
  <tr>
    <td><img src="docs/images/icon-jazz.svg" width="40" alt=""></td>
    <td><b>Suggests a jazz version</b><br>On three levels, with several options for a chord and the reason for each one.</td>
    <td><img src="docs/images/icon-diagrams.svg" width="40" alt=""></td>
    <td><b>Shows how to play them</b><br>With piano and guitar diagrams that follow the song.</td>
  </tr>
  <tr>
    <td><img src="docs/images/icon-voice.svg" width="40" alt=""></td>
    <td><b>Writes the notes of the voice</b><br>And if you sing into the microphone, it draws your line over the singer's.</td>
    <td><img src="docs/images/icon-lyrics.svg" width="40" alt=""></td>
    <td><b>Times the lyrics</b><br>It writes them by itself or uses the ones you paste. This is optional.</td>
  </tr>
  <tr>
    <td><img src="docs/images/icon-key.svg" width="40" alt=""></td>
    <td><b>Changes the key and the speed</b><br>Of the chords and of the recording too. It repeats the bars you choose.</td>
    <td><img src="docs/images/icon-export.svg" width="40" alt=""></td>
    <td><b>Exports</b><br>As a PDF, with or without lyrics, as text and as MIDI.</td>
  </tr>
</table>

The app is in Spanish, English and Simplified Chinese, in light and in dark.

### Jazz version

<img src="docs/images/jazz.en.png" alt="The same song in the jazz version, with a piano diagram below each chord" width="100%">

### Voice view

<img src="docs/images/voice.en.png" alt="The Voice view: the notes that are sung, large, with the lyrics and the chords below" width="100%">

### Your songs

<img src="docs/images/home.en.png" alt="The library: each song has a cover drawn from its harmony" width="100%">

<sub>The song in the screenshots was written for this README.</sub>

## How to open it

You do not need a graphics card or a powerful computer. The models are small and run on the ordinary processor:

| | Minimum | Recommended |
|---|---|---|
| Graphics card | Not needed | Not needed |
| Memory (RAM) | 8 GB | 16 GB |
| Processor | 64-bit Intel or AMD with 2 cores, or any Apple chip | 4 cores or more |
| System | Windows 10 or 11, macOS 14 (Apple chip) or 13 (Intel), or Linux | The same |
| Disk | 1 GB | 3.1 GB, so that the app can also write the lyrics |

Finding the chords of a four-minute song took 7 seconds on a MacBook Air M1 with 8 GB, 8 to 10 on a desktop PC with a Ryzen 5 8600G, and about 20 on a laptop with a Ryzen 5 5500U and 8 GB. The first song after installing takes longer, sometimes a couple of minutes, because the app gets ready.

- **Windows 10 or 11:** download the project with the green **Code** button, "Download ZIP", unzip it and double-click `Harmoscope.exe`. The first time it tells you what it is going to download (about 190 MB: Python and the packages that analyse the audio) and keeps it inside that same folder, without administrator rights. When it is ready, "Open in the browser" opens the app. Harmoscope stays on as long as that window is open.
- **Mac:** download `Harmoscope.dmg` from [Releases](https://github.com/EdgarConD/harmoscope/releases/latest), open it and drag Harmoscope to Applications. It has everything it needs inside, and works on Macs with Apple chips (macOS 14 or later) and with Intel (macOS 13 or later). The first time you have to allow it, as explained below.
- **Linux:** install Python between 3.10 and 3.14, download the project as on Windows, open a terminal in its folder and type `sh iniciar.sh`. The first time it downloads the packages; then it opens the app in the browser.

On the computer the address is <http://127.0.0.1:8765>.

`Harmoscope.exe` has to stay in its folder, because it opens the files next to it; to have it on the desktop, create a shortcut. It is not digitally signed, so Windows may warn that it does not know the publisher. Its code is in `launcher/`.

<details>
<summary><b>The first time on a Mac</b></summary>
<br>

The app is not registered with Apple, because that costs 99 dollars a year, so the Mac does not open it straight away:

1. Double-click Harmoscope. A warning says that Apple could not verify it: close it, without moving the app to the Trash.
2. Open System Settings, Privacy & Security, scroll to the end and press "Open Anyway".
3. Confirm it with your password. It does not ask again.

Its code is in `mac/`.
</details>

<details>
<summary><b>Where your songs are kept</b></summary>
<br>

Your songs and corrections are kept apart from the program:

| System | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\Harmoscope\library` |
| Mac | `~/Library/Application Support/Harmoscope/library` |
| Linux | `~/.local/share/harmoscope/library` |

To keep them in another one, press "Change folder" in the Harmoscope window (on Linux, `./iniciar.sh --songs FOLDER`). If you choose one of iCloud, Google Drive or OneDrive, and then the same one on your other computer, both have the same songs and corrections. The ones you already had are copied and the old ones are not deleted. The models do not go to the cloud.

> [!TIP]
> Before changing computers, wait for your cloud to finish syncing. If you correct the same song on both before that, the one that arrives last stays and the other goes to "Earlier versions".

Up to 0.41 they were in the `Chord Maker` folder of your user; the app moves them by itself the first time it opens.
</details>

<details>
<summary><b>Changing to a new version</b></summary>
<br>

When there is one, the app says so above your songs, with the link to download it. Your songs, corrections and downloaded models are kept. Close Harmoscope before changing it.

- **Windows and Linux:** in [Releases](https://github.com/EdgarConD/harmoscope/releases/latest), download "Source code (zip)", unzip it and copy what is inside to your Harmoscope folder, agreeing to replace. If the new version needs other packages, it downloads them when it opens.
- **Mac:** download the `.dmg` and drag Harmoscope to Applications, agreeing to replace.
</details>

### On the iPad or the phone

In the Harmoscope window, turn on "Allow other devices on my Wi-Fi" and point the camera of the iPad at the code, or type the address next to it. On Linux, `./iniciar.sh --lan` shows it. If Windows asks about the firewall, allow private networks; if the Mac asks whether to accept incoming connections, allow them.

> [!NOTE]
> While it is on, anyone on your network can see and change your songs.

<details>
<summary><b>Singing with the microphone of the iPad or the phone</b></summary>
<br>

It needs a secure connection, because browsers only lend the microphone there. When you tap the microphone, the app offers to take you to it. The first time, Safari warns that the connection is not private, because the certificate is made by your own computer and nobody else vouches for it: tap "Show Details" and then "visit this website". It may warn again if your computer changes its address on the Wi-Fi. A phone managed by a company may not allow it; everything else works the same.
</details>

### Uninstalling

On Windows, press "Uninstall" in the Harmoscope window, or look for it in Settings, Apps. It removes the program, Python and everything it downloaded. Your songs are kept, unless you choose to delete them too; the ones in a folder you chose are not touched.
On a Mac, drag Harmoscope from Applications to the Trash; on Linux, delete the folder of the program. Your songs stay in their folder, in case you want to delete it too.

<details>
<summary><b>What exactly it deletes</b></summary>
<br>

It only deletes what is its own: if you kept something else in the folder, it stays, and if the folder is a git repository, the code stays too. A copy of the program of about 100 KB does the work from the temporary folder of Windows and stays there until Windows cleans it.
</details>

## How to use it

1. **Add** a song: choose files, a whole folder or a direct link to an audio file.
2. **Play along** while the sheet follows the music. Click a bar to go there, space bar to play or pause.
3. **Correct** while paused: click a beat and type the chord, or choose one of those the app offers.
4. **Switch to Jazz** to hear the reharmonization, and **export** the version you prefer.

Everything else is in the [full guide](docs/guide.en.md).

## How accurate it is

Measured by beat on 60 guitar recordings from [GuitarSet](https://zenodo.org/records/3371780), by three guitarists who were not used for training:

| Chord played | Major | Minor | 7 | m7b5 | maj7 | m7 | All |
|---|---|---|---|---|---|---|---|
| Written the same | 95% | 91% | 68% | 61% | 55% | 44% | 72% |

The root is right 84% of the time. Basses, passing chords, voice notes and lyrics have their own measurements and limits, told in the [guide](docs/guide.en.md#how-accurate-it-is).

## Development

Harmoscope is the program; chord-maker is the system inside, the one that listens to the music and writes the chords (`chordmaker/`). The analysis and the server are Python, the interface is TypeScript with React (`frontend/`) and the programs that open it are C# on Windows (`launcher/`) and Swift on the Mac (`mac/`).

```
pip install -e ".[dev]"
pytest
python -m chordmaker --no-browser
```

The rest, from the interface to the models, is in the [development notes](docs/development.en.md).

## Credits

- Chords: [BTC](https://github.com/jayg996/BTC-ISMIR19), Park et al., ISMIR 2019 (MIT).
- Type of chord (maj7, m7b5, dim, aug): a network of its own, trained with songs generated with the FluidR3 sound bank (Frank Wen, MIT) and with [GuitarSet](https://zenodo.org/records/3371780), Xi et al., ISMIR 2018 (CC BY 4.0).
- Beat and bars: [Beat This!](https://github.com/CPJKU/beat_this), Foscarin et al., ISMIR 2024, converted by [beat-this-rs](https://github.com/danigb/beat-this-rs) (MIT).
- Voice separated from the music: [Spleeter](https://github.com/deezer/spleeter), Hennequin et al., [JOSS 2020](https://doi.org/10.21105/joss.02154) (MIT), converted by [sherpa-onnx](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems).
- Pitch of the voice: [FCPE](https://github.com/CNChTu/FCPE) (MIT).
- Note of whoever sings into the microphone: [SwiftF0](https://github.com/lars76/swift-f0), Lars Nieradzik (MIT).
- Lyrics: [Qwen3-ASR 1.7B](https://github.com/QwenLM/Qwen3-ASR) (Apache 2.0), converted by [craigandrews](https://huggingface.co/craigandrews/qwen3-asr-1.7b-onnx-int4-merged). Moment of each word: [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) CTC 300M (Apache 2.0), converted by [OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports/omnilingual-asr-ctc-300m-onnx). They are downloaded separately.
- Reading audio and video: [FFmpeg](https://ffmpeg.org/) (GPL). It does not come with the project: [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) downloads it during installation. The Mac app brings its own, made from its code without the GPL parts (LGPL).
- Sounds of the chords: the grand piano is [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html), by Alexander Holm (CC BY 3.0); the others come from the FluidR3 bank, by Frank Wen (MIT).
- Fonts: Archivo (OFL), DejaVu and [Noto Sans](https://github.com/notofonts/noto-cjk) (OFL), trimmed to the regular weight and the characters needed.

The code of Harmoscope is under the MIT license. The licenses of everything else are in `licenses/`. Several models learned from copyrighted music or from data that does not allow commercial use; that music is not included here, and the "Models" button of the app tells what is known about each one.
