# Installing Lunody

[Español](instalar.md) · **English** · [简体中文](install.zh-CN.md) · [Back to the start](../README.md)

Everything is processed on your computer, without a graphics card and without uploading your music to the internet. It only connects if you ask for a song from a link or when it downloads something it needs, such as the lyrics models, and it tells you first. When it opens it also asks GitHub whether there is a new version, without sending anything of yours.

## What computer you need

You do not need a graphics card or a powerful computer. The models are small and run on the ordinary processor:

| | Minimum | Recommended |
|---|---|---|
| Graphics card | Not needed | Not needed |
| Memory (RAM) | 8 GB | 16 GB |
| Processor | 64-bit Intel or AMD with 2 cores, or any Apple chip | 4 cores or more |
| System | Windows 10 or 11, macOS 14 (Apple chip) or 13 (Intel), or Linux | The same |
| Disk | 1 GB | 3.1 GB, so that the app can also write the lyrics |

Finding the chords of a four-minute song took about 4 seconds on a desktop PC with a Ryzen 5 8600G, 7 on a MacBook Air M1 with 8 GB, and 11 on a laptop with a Ryzen 5 5500U and 8 GB. The first song after installing takes longer, sometimes a couple of minutes, because the app gets ready.

## Installing it

- **Windows 10 or 11:** download the project with the green **Code** button, "Download ZIP", unzip it and double-click `Lunody.exe`. The first time it tells you what it is going to download (about 190 MB: Python and the packages that analyse the audio) and keeps it inside that same folder, without administrator rights. When it is ready, "Open in the browser" opens the app. Lunody stays on as long as that window is open.
- **Mac:** download `Lunody.dmg` from [Releases](https://github.com/EdgarConD/lunody/releases/latest), open it and drag Lunody to Applications. It has everything it needs inside, and works on Macs with Apple chips (macOS 14 or later) and with Intel (macOS 13 or later). The first time you have to allow it, as explained below.
- **Linux:** install Python between 3.10 and 3.14, download the project as on Windows, open a terminal in its folder and type `sh iniciar.sh`. The first time it downloads the packages; then it opens the app in the browser.

On the computer the address is <http://127.0.0.1:8765>.

`Lunody.exe` has to stay in its folder, because it opens the files next to it; to have it on the desktop, create a shortcut. It is not digitally signed, so Windows may warn that it does not know the publisher. Its code is in `launcher/`.

## The first time on a Mac

The app is not registered with Apple, because that costs 99 dollars a year, so the Mac does not open it straight away:

1. Double-click Lunody. A warning says that Apple could not verify it: close it, without moving the app to the Trash.
2. Open System Settings, Privacy & Security, scroll to the end and press "Open Anyway".
3. Confirm it with your password. It does not ask again.

Its code is in `mac/`.

## Where your songs are kept

Your songs and corrections are kept apart from the program:

| System | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\Lunody\library` |
| Mac | `~/Library/Application Support/Lunody/library` |
| Linux | `~/.local/share/lunody/library` |

To keep them in another one, press "Change folder" in the Lunody window (on Linux, `./iniciar.sh --songs FOLDER`). If you choose one of iCloud, Google Drive or OneDrive, and then the same one on your other computer, both have the same songs and corrections. The ones you already had are copied and the old ones are not deleted. The models do not go to the cloud.

> [!TIP]
> Before changing computers, wait for your cloud to finish syncing. If you correct the same song on both before that, the one that arrives last stays and the other goes to "Earlier versions".

Up to 0.47 the app was called Harmoscope, and so was that folder. Up to 0.41 the songs were in the `Chord Maker` folder of your user. The app moves it all by itself the first time it opens.

## Changing to a new version

When there is one, the app says so above your songs, with the link to download it. Your songs, corrections and downloaded models are kept. Close Lunody before changing it.

- **Windows and Linux:** in [Releases](https://github.com/EdgarConD/lunody/releases/latest), download "Source code (zip)", unzip it and copy what is inside to your Lunody folder, agreeing to replace. If the new version needs other packages, it downloads them when it opens.
- **Mac:** download the `.dmg` and drag Lunody to Applications, agreeing to replace.

## On the iPad or the phone

In the Lunody window, turn on "Allow other devices on my Wi-Fi" and point the camera of the iPad at the code, or type the address next to it. On Linux, `./iniciar.sh --lan` shows it. If Windows asks about the firewall, allow private networks; if the Mac asks whether to accept incoming connections, allow them.

> [!NOTE]
> While it is on, anyone on your network can see and change your songs.

### Singing with the microphone of the iPad or the phone

It needs a secure connection, because browsers only lend the microphone there. When you tap the microphone, the app offers to take you to it. The first time, Safari warns that the connection is not private, because the certificate is made by your own computer and nobody else vouches for it: tap "Show Details" and then "visit this website". It may warn again if your computer changes its address on the Wi-Fi. A phone managed by a company may not allow it; everything else works the same.

## Uninstalling

On Windows, press "Uninstall" in the Lunody window, or look for it in Settings, Apps. It removes the program, Python and everything it downloaded. Your songs are kept, unless you choose to delete them too; the ones in a folder you chose are not touched.
On a Mac, drag Lunody from Applications to the Trash; on Linux, delete the folder of the program. Your songs stay in their folder, in case you want to delete it too.

### What exactly it deletes

It only deletes what is its own: if you kept something else in the folder, it stays, and if the folder is a git repository, the code stays too. A copy of the program of about 100 KB does the work from the temporary folder of Windows and stays there until Windows cleans it.
