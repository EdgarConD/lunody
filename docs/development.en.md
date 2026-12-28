# Developing Lunody

[Español](desarrollo.md) · **English** · [简体中文](development.zh-CN.md) · [Back to the start](../README.md)

```
pip install -e ".[dev]"
pytest
python -m chordmaker --no-browser     # server
cd frontend && npm install && npm run dev   # interface that reloads by itself
npm test && npm run build                   # builds it into chordmaker/web
dotnet build launcher -c Release      # Lunody.exe, also from Mac or Linux
bash mac/build.sh                     # build/Lunody.dmg, only from a Mac
```

Python analyses the audio and serves the API (`chordmaker/`). The interface is TypeScript with React (`frontend/`). The program that opens it on Windows is C# (`launcher/`), on the .NET Framework that Windows already has; it talks to Python through its input and output (`chordmaker/window.py`). On the Mac it is one in Swift (`mac/`), which has Python, the packages and ffmpeg inside, for both processors. GitHub builds it and tries it on a Mac of each kind when you press "Run workflow" in Actions, Mac (`mac/try.sh`).
The README and the documents in this folder are in Spanish, English and Chinese. When you change one, change the other two as well.

## Interface and texts

- The colors are only at the beginning of `frontend/src/style.css`, one list for light and one for dark; `npm test` warns if a rule uses a color of its own or if a text is hard to read.
- The texts are in Spanish in the code, inside `tr("…")`, and their translations in `chordmaker/translations/` and `frontend/src/translations/`, one file per language. When you change a text you have to change it there too: if one is missing, it does not compile or the tests fail. To add a language, add its two files and its name in `frontend/src/translate.ts`.
- The diagrams are worked out in the page: `frontend/src/piano.ts` shares the notes between the hands and `frontend/src/guitar.ts` looks for the easiest position, except for the ones everybody learns, which are in a list.

## Sound

- The recording plays through Web Audio, with the same clock as the chords (`frontend/src/player.ts`): the server decodes it and the page asks for the samples in stretches.
- If samples are missing, the whole song waits and goes on together. Do not play it through a `<video>` or `<audio>`: in Safari, its sound falls behind after a hiccup.
- The sounds of the chords are recorded notes, one every three semitones (`frontend/src/sounds/`), played by `frontend/src/sound.ts`. Each note dies away at its own pace, however long the chord lasts: if it depended on the chord, chords in quick succession would sound much quieter.

## Songs, queue and links

- Each song is a folder with `song.json`, the recording, its cover (`cover.jpg`) and, if it was detected again, the earlier versions in `earlier/`; the ones with the mark `words` keep only the lyrics. The routes of the library are in `chordmaker/library.py`.
- The folder of the songs is chosen in the window; `chordmaker/place.py` remembers which one it is and `moving.py` copies them. What is only of this computer stays in the usual one: the models, the certificate and `written/`, with the last thing it wrote of each song.
- Clouds keep the version that arrives last and can drop the other without a word. That is why `song.json` and `lyrics.json` say in `hands` how many times each computer wrote them. If the version in the folder did not count with the last one from here, `store.py` keeps the one from here in `earlier/` with the mark `crossed` (`chordmaker/memory.py`). Always read and write those two files with `Store`.
- The queue is in `chordmaker/work.py`, and `GET /api/work` tells it together with the lyrics under way. Files the page has not sent yet are known only to the page (`frontend/src/adding.ts`); `frontend/src/work.ts` joins the two lists.
- Links are downloaded in `chordmaker/links.py`. Since anyone on your network can paste one, it only connects to public addresses and only opens formats that do not lead to other files.

## Voice and microphone

- Without the singer, the recording is played minus the voice that `chordmaker/melody.py` separates. It is made the first time someone asks for it and stays in `band.flac`, in the folder of the song or, if you chose another folder, in `bands/` of this computer; it can be deleted.
- The microphone is opened by `frontend/src/singer.ts`, which also draws the line. `tap.ts` takes the sound with the same clock as the song, `listener.ts` listens to it apart from the page, and `hearing.ts` evens out the volume and tells the voice from the song that comes in through the speakers. The notes are heard by SwiftF0, a small network written by hand in `pitch.ts`; `tools/pitch.c` is its slow part, compiled into `swiftf0.wasm`.
- Do not turn on `echoCancellation` or `noiseSuppression`: they are made for calls and erase the voice of whoever sings over the song, especially in long notes.
- The secure address is in `chordmaker/secure.py`, on the port after the one of the app. The certificate and its key are kept in the `secure` folder of this computer.

## Models, lyrics and jazz version

- The list of models is in `chordmaker/models.py`. A test fails if a model is added without putting it there.
- Open the models with `chordmaker/nets.py`, which gives the memory back after each piece. onnxruntime keeps it unless told otherwise, and that was most of what the app took.
- The song is heard in pieces, several at once and each in one core, with `side_by_side` in `chordmaker/work.py`. That is faster than sharing out each step of a model among all the cores.
- `placer.onnx` and `placer_ears.onnx`, in `chordmaker/models`, only say which sums to do: the numbers are in the model that is downloaded. If you change that download, generate them again with `tools/faster.py`.
- `beat_this_pieces.onnx` does not have the numbers either: it uses the ones in `beat_this_small.onnx`, and only works for pieces of 30 seconds. Shorter songs use the original.
- The lyrics are in `chordmaker/lyrics.py`: `writer.py` writes them from the separated voice, `placer.py` finds when each word sounds and `languages.py` recognizes the language. The two models do not come with the app: `weights.py` downloads them once into the `models` folder of this computer, in a fixed version and checking each file.
- Each song keeps its lyrics in `lyrics.json`, and in `letters.npz` what was heard in the voice, so that a correction is placed at once.
- Failures are explained in `chordmaker/trouble.py`: it recognizes a full disk, a lack of memory and files that cannot be read, decides the longest song from the memory and prepares the report of "Report a problem", without paths or names of songs. The server answers 507 with the disk full, and the page then stops adding the ones that are left. The part of the page is in `frontend/src/reporting.ts` and `Report.tsx`.
- A new file or folder at the root of the project has to be in `Shipped`, in `launcher/Uninstaller.cs`: the uninstaller only deletes what it knows.
- The jazz version comes from rules of harmony written in `chordmaker/reharmony.py`, without a model. `ideas.py` adds the ideas that are not recommended by themselves, `opportunities.py` answers the questions of "Analysis" and `roles.py` tells what each chord does in its key.

## Publishing a version

- The app tells people about the last release on GitHub (`chordmaker/updates.py`), so only what is published in Releases is announced. Drafts and the ones marked as "pre-release" are not.
- The tag has to be the number in `chordmaker/__init__.py`, such as `0.53.1` or `v0.53.1`. With any other name there is no notice.
- While the repository is private, GitHub does not answer and the app says nothing.

## Tools

- `tools/export_btc.py` generates the chord model again from the original repository.
- `tools/export_melody.py` generates again the models that listen to the voice.
- `tools/faster.py` puts the sums of the beat model and of the one that places the lyrics in another order, so that they take less time with the same numbers.
- `tools/export_pitch.py` prepares again the network that hears the microphone.
- `tools/export_sounds.py` prepares again the sounds of the chords.
- `tools/export_fonts.py` trims again the fonts for titles and lyrics in Chinese, Japanese and Korean.
- `tools/practice_songs.py` and `tools/train_refiner.py` train again the network that refines the type of chord.
