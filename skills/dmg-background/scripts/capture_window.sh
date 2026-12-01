#!/usr/bin/env bash
# capture_window.sh — mount a DMG, open it in Finder, and capture ONLY that window.
#
#   ./capture_window.sh dist/App.dmg out.png [--appearance dark|light]
#
# Captures by window ID (screencapture -l), so other windows in front cannot end up
# in the picture — a fixed screen rectangle can, and may capture unrelated private
# content. The window ID is Finder's own window id, which is the CGWindowID.
#
# Needs: Screen Recording permission for the terminal/host app (System Settings ->
# Privacy & Security), and Finder automation permission. --appearance also needs
# System Events automation; it switches macOS to that appearance for the capture and
# ALWAYS restores the previous one on exit.

set -euo pipefail

DMG="${1:?usage: $0 <dmg> <out.png> [--appearance dark|light]}"
OUT="${2:?usage: $0 <dmg> <out.png> [--appearance dark|light]}"
APPEARANCE=""
[ "${3:-}" = "--appearance" ] && APPEARANCE="${4:?--appearance needs dark or light}"
[ -f "$DMG" ] || { echo "no such dmg: $DMG" >&2; exit 1; }

VOL=""
PREV_DARK=""
# A sleeping display cannot render windows: `screencapture -l` then fails with "could not
# create image from window" while a full-screen capture still appears to work. Waking it
# (declaring user activity) is what makes unattended captures reliable.
caffeinate -u -t 60 >/dev/null 2>&1 &
WAKE=$!
disown "$WAKE" 2>/dev/null || true  # so stopping it in cleanup prints no "Terminated" noise
cleanup() {
  kill "$WAKE" 2>/dev/null || true
  osascript -e 'tell application "Finder" to close every window' >/dev/null 2>&1 || true
  [ -n "$VOL" ] && hdiutil detach "$VOL" -quiet 2>/dev/null || true
  [ -n "$PREV_DARK" ] && osascript -e "tell application \"System Events\" to tell appearance preferences to set dark mode to $PREV_DARK" >/dev/null 2>&1 || true
}
trap cleanup EXIT

if [ -n "$APPEARANCE" ]; then
  PREV_DARK=$(osascript -e 'tell application "System Events" to tell appearance preferences to get dark mode')
  want=false; [ "$APPEARANCE" = "dark" ] && want=true
  echo "==> switching macOS to $APPEARANCE mode for the capture (will restore)"
  osascript -e "tell application \"System Events\" to tell appearance preferences to set dark mode to $want"
  sleep 2
fi

VOL=$(hdiutil attach "$DMG" -nobrowse -noautoopen | grep -o '/Volumes/.*' | tail -1)
[ -n "$VOL" ] || { echo "mount failed" >&2; exit 1; }
NAME=$(basename "$VOL")

# Finder needs a moment to register a freshly mounted disk; retry rather than fail.
WID=""
for attempt in 1 2 3 4 5; do
  WID=$(osascript - "$NAME" 2>/dev/null <<'EOF' || true
on run argv
  tell application "Finder"
    activate
    tell disk (item 1 of argv)
      open
      delay 2.5
      return (id of container window) as text
    end tell
  end tell
end run
EOF
) && [ -n "$WID" ] && break
  sleep 1
done
[ -n "$WID" ] || { echo "Finder would not open '$NAME' (is Finder automation allowed?)" >&2; exit 1; }

# The window id can be handed back a moment before the window is capturable; retry.
for attempt in 1 2 3 4; do
  screencapture -x -o -l"$WID" "$OUT" 2>/dev/null && break
  [ "$attempt" = 4 ] && { echo "capture failed — grant Screen Recording permission, or the window never became capturable" >&2; exit 1; }
  sleep 1.5
done
echo "captured $NAME -> $OUT ($(file -b "$OUT" | grep -o '[0-9]* x [0-9]*'))"
