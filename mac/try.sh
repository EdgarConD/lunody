#!/bin/bash
# Installs build/Harmoscope.dmg on this Mac as a person would, opens it and tries it. For the Macs of GitHub: it replaces the Harmoscope in Applications.
set -euo pipefail
cd "$(dirname "$0")/.."
id=io.github.edgarcond.harmoscope app=/Applications/Harmoscope.app shots=$PWD/build/shots
mkdir -p "$shots"
sw_vers -productVersion; uname -m; spctl --status || true

disk=$(hdiutil attach -nobrowse -readonly build/Harmoscope.dmg | sed -n 's/.*\(\/Volumes\/.*\)/\1/p')
ditto "$disk/Harmoscope.app" "$app"
hdiutil detach -quiet "$disk"
codesign --verify --strict "$app"
# As if it had been downloaded, and the person had then pressed "Open Anyway" in the settings: 0040 is that yes, and only the app has it.
xattr -r -w com.apple.quarantine "0083;$(printf %x "$(date +%s)");Safari;" "$app"
spctl -a -vv "$app" 2>&1 || true
xattr -w com.apple.quarantine "00c3;$(printf %x "$(date +%s)");Safari;" "$app"

on() { curl -s -o /dev/null -m 3 http://127.0.0.1:8765/api/version; }
opened() { for _ in $(seq 120); do if on; then return; fi; sleep 1; done; fell; }
fell() { # with what the Mac wrote about it, if it broke
  screencapture -x "$shots/not-open.png"
  for report in ~/Library/Logs/DiagnosticReports/Harmoscope*; do head -c 20000 "$report"; done
  return 1
}
shot() { sleep 3; screencapture -x "$shots/$1.png" || true; }
leave() {
  osascript -e "tell application id \"$id\" to quit" || pkill -x Harmoscope
  for _ in $(seq 15); do if ! on && ! pgrep -f "$app" > /dev/null; then return; fi; sleep 1; done
  echo "It is still there after closing it"; pgrep -fl "$app"; return 1
}

defaults write $id language es
open "$app"; shot 1-opening; opened; shot 2-open
"$app/Contents/Resources/python-$(uname -m)/bin/python3" -I -B mac/check.py
leave
defaults write $id devices -bool true
osascript -e 'tell application "System Events" to tell appearance preferences to set dark mode to true' || true
open "$app"; opened; shot 3-devices
# If the window disappears without a goodbye, the app goes too.
pkill -9 -x Harmoscope; sleep 3
if on; then echo "It stays on without its window"; exit 1; fi
defaults write $id language zh
open "$app"; opened; shot 4-chinese; leave
codesign --verify --strict "$app" # it has written nothing inside itself
echo "All right"
