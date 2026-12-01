#!/usr/bin/env bash
# fix_dmg_background.sh — make Finder re-write a DMG's .DS_Store so the background renders.
#
#   ./fix_dmg_background.sh dist/App.dmg [AppName.app]
#
# ONLY NEEDED when verify_render.py says "render: NO". Measured on macOS 26.6.2 arm64:
# electron-builder <= 26.4.1 builds an APFS volume and writes a background alias Finder
# cannot resolve, so the window comes out plain with no error (26.5.0+ renders correctly;
# see references/compatibility.md). Letting Finder rewrite .DS_Store against the real
# volume produces a valid alias.
#
# Rewrites the DMG IN PLACE (it is a build artefact). Needs Finder automation
# permission for the terminal (System Settings > Privacy & Security > Automation).
#
# SIGNING: repacking changes the file, so any signature or stapled ticket ON THE DMG is
# invalidated. Run this BEFORE signing/notarising the DMG. (A signed app inside is
# untouched.) The script warns if it finds a valid signature.
#
# Geometry comes from dmg.json (see geometry.py); the window is set to the image size.

set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
eval "$(python3 "$HERE/geometry.py" --shell)"

DMG="${1:?usage: $0 <dmg> [AppName.app]}"
APP="${2:-}"
[ -f "$DMG" ] || { echo "no such dmg: $DMG" >&2; exit 1; }
DMG=$(cd "$(dirname "$DMG")" && pwd)/$(basename "$DMG")

SIGNED=0
codesign --verify "$DMG" >/dev/null 2>&1 && SIGNED=1

WORK=$(mktemp -d)
VOL=""
cleanup() {
  [ -n "$VOL" ] && hdiutil detach "$VOL" -quiet 2>/dev/null || true
  rm -rf "$WORK"
}
trap cleanup EXIT

echo "==> converting to read-write"
hdiutil convert "$DMG" -format UDRW -o "$WORK/rw.dmg" -quiet

echo "==> mounting"
VOL=$(hdiutil attach "$WORK/rw.dmg" -nobrowse -noautoopen | grep -o '/Volumes/.*' | tail -1)
[ -n "$VOL" ] || { echo "mount failed" >&2; exit 1; }
NAME=$(basename "$VOL")
echo "    volume: $NAME"

# Two layouts exist: .background/<file> (older tools) and .background.<ext> at the root.
if [ -d "$VOL/.background" ] && [ -n "$(ls "$VOL/.background" 2>/dev/null)" ]; then
  BG=$(ls "$VOL/.background" | head -1); BGPATH="$VOL/.background/$BG"
else
  BG=$(cd "$VOL" && ls -a | grep -E '^\.background\.' | head -1 || true); BGPATH="$VOL/$BG"
fi
[ -n "$BG" ] || { echo "no background image found in the volume - nothing to fix" >&2; exit 1; }
echo "    background asset: $BG"
case "$BG" in *.tiff) echo "    (multi-representation TIFF: retina)" ;; esac

[ -n "$APP" ] || APP=$(ls "$VOL" | grep '\.app$' | head -1 || true)
[ -n "$APP" ] || { echo "could not find an .app in the volume" >&2; exit 1; }
echo "    app: $APP"

echo "==> handing off to Finder"
# Arguments go in as argv, never interpolated into the script, so names with quotes are safe.
osascript - "$NAME" "$APP" "$BGPATH" "$IMG_W" "$IMG_H" "$ICON_SIZE" "$APP_X" "$APP_Y" "$APPS_X" "$APPS_Y" >/dev/null <<'EOF'
on run argv
  set volName to item 1 of argv
  set appName to item 2 of argv
  set bgPath to item 3 of argv
  -- (`by` is reserved in AppleScript, so the Applications position is {px, py}.)
  set {w, h, isz, ax, ay, px, py} to {(item 4 of argv) as integer, (item 5 of argv) as integer, (item 6 of argv) as integer, (item 7 of argv) as integer, (item 8 of argv) as integer, (item 9 of argv) as integer, (item 10 of argv) as integer}
  tell application "Finder"
    tell disk volName
      open
      set current view of container window to icon view
      set toolbar visible of container window to false
      set statusbar visible of container window to false
      set the bounds of container window to {400, 120, 400 + w, 120 + h}
      set vo to the icon view options of container window
      set arrangement of vo to not arranged
      set icon size of vo to isz
      set background picture of vo to ((POSIX file bgPath) as alias)
      set position of item appName of container window to {ax, ay}
      set position of item "Applications" of container window to {px, py}
      close
      open
      update without registering applications
      delay 2
      close
    end tell
  end tell
end run
EOF

sync; sleep 1

# No byte-level check of .DS_Store here on purpose: the alias Finder writes varies by macOS version
# and layout (a working fix once looked "wrong" to such a check), so it blocked fixes that worked.
# The only reliable proof is rendering — capture_window.sh + verify_render.py, below.

echo "==> repacking"
hdiutil detach "$VOL" -quiet; VOL=""
hdiutil convert "$WORK/rw.dmg" -format UDZO -o "$WORK/out.dmg" -quiet
mv -f "$WORK/out.dmg" "$DMG"

echo
echo "done: $DMG"
[ "$SIGNED" = 1 ] && echo "NOTE: the DMG was signed; that signature is now invalid. Re-sign (and notarise/staple) the DMG now."
echo "Verify: scripts/capture_window.sh \"$DMG\" out.png && python3 scripts/verify_render.py out.png <background.png>"
