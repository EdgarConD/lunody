<p align="center"><img src="docs/images/banner.svg" alt="Lunody" width="100%"></p>

<p align="center"><b>The chords of your songs, in time with the recording.</b><br>Correct them, play along, try a jazz version and export them as a PDF.</p>

<p align="center"><b>English</b> · <a href="README.es.md">Español</a> · <a href="README.zh-CN.md">简体中文</a></p>

<p align="center">
  <img src="docs/images/badge-systems.svg" alt="Windows, Mac and Linux">
  <a href="LICENSE"><img src="docs/images/badge-license.en.svg" alt="MIT license"></a>
  <a href="https://ko-fi.com/edgarcond"><img src="docs/images/badge-kofi.en.svg" alt="Support on Ko-fi"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/chords-dark.en.png">
  <img src="docs/images/chords-light.en.png" alt="A song in Lunody: the chord that sounds, its piano diagram, the voice notes and the sheet with the lyrics below the chords" width="100%">
</picture>

Your music stays on your computer: Lunody listens to it there, without a graphics card and without uploading it. It only connects to look for new versions, and to download what you ask it for.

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

<table>
  <tr>
    <td width="50%"><b>Jazz version</b><br><img src="docs/images/jazz.en.png" alt="The same song in the jazz version, with a piano diagram below each chord" width="100%"></td>
    <td width="50%"><b>Voice view</b><br><img src="docs/images/voice.en.png" alt="The Voice view: the notes that are sung, large, with the lyrics and the chords below" width="100%"></td>
  </tr>
</table>

<sub>The song in the screenshots was written for this README.</sub>

## Install

**Windows 10 or 11**

1. [Download Lunody](https://github.com/EdgarConD/lunody/archive/refs/heads/main.zip) and unzip it.
2. Double-click `Lunody.exe`. The first time it downloads what it needs (about 190 MB).

If Windows warns that it does not know the publisher, press "More info" and "Run anyway".

**Mac**

1. Download `Lunody.dmg` from [Releases](https://github.com/EdgarConD/lunody/releases/latest), open it and drag Lunody to Applications.
2. Open it. The first time macOS blocks it: go to System Settings, Privacy & Security, and press "Open Anyway".

**Linux**

With Python 3.10 to 3.14, [download Lunody](https://github.com/EdgarConD/lunody/archive/refs/heads/main.zip), unzip it and run `sh iniciar.sh` in its folder.

A computer with 8 GB of memory is enough. The [installation guide](docs/install.en.md) has the requirements and how to use it on the iPad, share your songs between computers, update and uninstall.

## How to use it

1. **Add** a song: choose files, a whole folder or a direct link to an audio file.
2. **Play along** while the sheet follows the music. Click a bar to go there, space bar to play or pause.
3. **Correct** while paused: click a beat and type the chord, or choose one of those the app offers.
4. **Switch to Jazz** to hear the reharmonization, and **export** the version you prefer.

Everything else is in the [full guide](docs/guide.en.md).

## How accurate it is

On guitar recordings that were not used for training, it gets the root right 84% of the time and the exact chord 72%. Basses and short passing chords are the hardest. All the measurements are in the [guide](docs/guide.en.md#how-accurate-it-is).

## Development

The analysis is Python (`chordmaker/`), the interface is TypeScript with React (`frontend/`), and the programs that open it are C# (`launcher/`) and Swift (`mac/`). To get started, see the [development notes](docs/development.en.md).

## Credits and license

The code of Lunody is under the [MIT license](LICENSE). It uses BTC, Beat This!, Spleeter, FCPE, SwiftF0, Qwen3-ASR, Omnilingual ASR and FFmpeg, GuitarSet to train, and the sounds of Salamander Grand Piano and FluidR3. Several models learned from copyrighted music or from data that does not allow commercial use. The authors and the licenses are in the [credits](docs/credits.en.md).
