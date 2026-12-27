#!/bin/bash
# Makes build/Harmoscope.dmg: one Harmoscope.app for Macs with Apple and Intel processors, with everything it needs inside.
# It runs on a Mac with the command line tools of Xcode, and with internet.
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON=3.13 # the last one that onnxruntime has for Intel
PYTHON_RELEASE=20261215
FFMPEG=9.0.3
FFMPEG_SUM=ca9648b3add91f598ae8fecdddc18d8e58adc210efff22fd14a3ed39664aa7da
# The oldest macOS for each processor: the one its packages ask for.
APPLE=14.0 INTEL=13.0

work=$PWD/build/mac made=$(mktemp -d) # `work` keeps what is slow to get, for the next time
app=$made/disk/Harmoscope.app
inside=$app/Contents/Resources
version=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' chordmaker/__init__.py)
mkdir -p "$work" "$app/Contents/MacOS" "$inside"

echo "== The window"
swiftc -O -swift-version 5 -target "arm64-apple-macos$APPLE" mac/*.swift -o "$made/window-arm64"
swiftc -O -swift-version 5 -target "x86_64-apple-macos$INTEL" mac/*.swift -o "$made/window-x86_64"
lipo -create "$made"/window-{arm64,x86_64} -output "$app/Contents/MacOS/Harmoscope"

echo "== ffmpeg"
# The one that imageio-ffmpeg brings is under the GPL. This has only what the app uses, and is under the LGPL.
make_ffmpeg() { # processor, macOS
  local folder=$work/ffmpeg-$FFMPEG-$1
  if [ -x "$folder/ffmpeg" ]; then return; fi
  mkdir -p "$folder"
  (
    cd "$folder"
    "$work/ffmpeg-$FFMPEG/configure" --cc="clang -arch $1 -mmacosx-version-min=$2" --arch="$1" --target-os=darwin --enable-cross-compile --disable-x86asm \
      --disable-autodetect --enable-zlib --disable-network --disable-doc --disable-debug --disable-ffplay --disable-ffprobe --disable-devices --disable-hwaccels \
      --disable-encoders --enable-encoder=aac,flac,mjpeg,pcm_f32le,pcm_s16le \
      --disable-muxers --enable-muxer=ffmetadata,flac,image2pipe,ipod,pcm_f32le,pcm_s16le \
      --disable-filters --enable-filter=adelay,aformat,anull,aresample,asetpts,asetrate,atempo,atrim,format,hflip,null,rotate,scale,setsar,thumbnail,transpose,trim,vflip \
      > configure.log
    make -j"$(sysctl -n hw.ncpu)" ffmpeg > make.log 2>&1 || { tail -30 make.log; exit 1; }
  )
}
if [ ! -d "$work/ffmpeg-$FFMPEG" ]; then
  curl -fsSL "https://ffmpeg.org/releases/ffmpeg-$FFMPEG.tar.xz" -o "$work/ffmpeg.tar.xz"
  echo "$FFMPEG_SUM  $work/ffmpeg.tar.xz" | shasum -a 256 -c
  tar xJf "$work/ffmpeg.tar.xz" -C "$work"
fi
make_ffmpeg arm64 "$APPLE"
make_ffmpeg x86_64 "$INTEL"
lipo -create "$work/ffmpeg-$FFMPEG"-{arm64,x86_64}/ffmpeg -output "$inside/ffmpeg"

echo "== Python and its packages"
from=https://github.com/astral-sh/python-build-standalone/releases/download/$PYTHON_RELEASE
curl -fsSL "$from/SHA256SUMS" -o "$work/SHA256SUMS"
get_python() { # processor, its name there
  local file
  file=$(sed -n "s/.*  \(cpython-$PYTHON\.[0-9]*+$PYTHON_RELEASE-$2-apple-darwin-install_only_stripped\.tar\.gz\)$/\1/p" "$work/SHA256SUMS")
  if [ ! -f "$work/$file" ]; then curl -fsSL "$from/${file/+/%2B}" -o "$work/$file"; fi
  (cd "$work" && grep -F "  $file" SHA256SUMS | shasum -a 256 -c)
  mkdir "$made/$1"
  tar xzf "$work/$file" -C "$made/$1"
}
get_python arm64 aarch64
get_python x86_64 x86_64
python=$made/$(uname -m)/python/bin/python3
"$python" -c 'import tomllib; print(*tomllib.load(open("pyproject.toml", "rb"))["project"]["dependencies"], sep="\n")' > "$made/needs.txt"
packages() { # processor, macOS
  local place=$inside/python-$1/lib/python$PYTHON
  # Without what the app does not use: windows of its own, tests and what is for programming in C.
  rsync -a --exclude=/include --exclude=/share --exclude='/lib/*tcl*' --exclude='/lib/*tk*' --exclude='/lib/Tk*' --exclude='/lib/thread*' --exclude=/lib/pkgconfig \
    --exclude=site-packages --exclude="/lib/python$PYTHON/test" --exclude=idlelib --exclude=tkinter --exclude=turtledemo --exclude=ensurepip --exclude='config-*' \
    --exclude='_tkinter*' --exclude=__pycache__ "$made/$1/python/" "$inside/python-$1/"
  "$python" -m pip install --disable-pip-version-check -q --no-compile --only-binary=:all: --implementation cp --python-version "$PYTHON" \
    --platform "macosx_${2/./_}_$1" --target "$made/packages-$1" -r "$made/needs.txt"
  rsync -a --exclude=/bin --exclude='/imageio_ffmpeg/binaries/ffmpeg*' --exclude=tests/ "$made/packages-$1/" "$place/site-packages/"
  echo ../../../../app > "$place/site-packages/harmoscope.pth"
}
packages arm64 "$APPLE"
packages x86_64 "$INTEL"

echo "== The app"
mkdir "$inside/app"
git archive HEAD chordmaker | tar x -C "$inside/app"
"$python" mac/licenses.py "$inside" "$work/ffmpeg-$FFMPEG" "$FFMPEG"
# Compiled now, because the app does not write inside itself.
"$python" -m compileall -q -j 0 --invalidation-mode unchecked-hash "$inside"/python-*/lib/python$PYTHON "$inside/app"
cp mac/icon.icns "$inside/icon.icns"
# The menus of the system, and what it says when it asks for permission to use the folder of the songs, in the language of the person.
ask_for=(DocumentsFolder DesktopFolder DownloadsFolder RemovableVolumes NetworkVolumes FileProviderDomain)
reason() { # language, why
  mkdir "$inside/$1.lproj"
  for what in "${ask_for[@]}"; do echo "NS${what}UsageDescription = \"$2\";"; done > "$inside/$1.lproj/InfoPlist.strings"
}
why="Harmoscope guarda tus canciones en la carpeta que elegiste."
reason es "$why"
reason en "Harmoscope keeps your songs in the folder you chose."
reason zh-Hans "Harmoscope 会把歌曲保存在你选择的文件夹中。"
cat > "$app/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Harmoscope</string>
  <key>CFBundleIdentifier</key><string>io.github.edgarcond.harmoscope</string>
  <key>CFBundleExecutable</key><string>Harmoscope</string>
  <key>CFBundleIconFile</key><string>icon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>$version</string>
  <key>CFBundleVersion</key><string>$version</string>
  <key>CFBundleDevelopmentRegion</key><string>es</string>
  <key>LSApplicationCategoryType</key><string>public.app-category.music</string>
  <key>LSMinimumSystemVersion</key><string>$INTEL</string>
  <key>LSMinimumSystemVersionByArchitecture</key><dict><key>arm64</key><string>$APPLE</string><key>x86_64</key><string>$INTEL</string></dict>
  <key>NSHighResolutionCapable</key><true/>
$(for what in "${ask_for[@]}"; do echo "  <key>NS${what}UsageDescription</key><string>$why</string>"; done)
  <key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
PLIST
plutil -lint -s "$app/Contents/Info.plist"

echo "== Signature and disk"
# Without an account of Apple there is no name in the signature. It still shows that nothing inside has changed, and Macs with Apple processors ask for it.
codesign --force --sign - "$inside/ffmpeg"
codesign --force --sign - "$app"
codesign --verify --strict "$app"
ln -s /Applications "$made/disk/Applications"
hdiutil create -quiet -volname Harmoscope -srcfolder "$made/disk" -fs HFS+ -format ULMO -ov build/Harmoscope.dmg
du -sh "$app" build/Harmoscope.dmg
