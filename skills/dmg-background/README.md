# dmg-background

An agent skill for designing, building and **verifying** a styled macOS DMG install window — the
background artwork, icon positions and `/Applications` drop target users see when they open your app's
disk image.

The hard part is not drawing the picture. It is that every way a DMG background fails, it fails
silently: the file is right, the build is green, and the window opens plain. This skill ships the
tooling to prove the background actually rendered, on the macOS and build tool in front of you.

## What it does

- **Generates a starter background** from your brand colours (`make_background.py`): a field, a
  full-bleed neutral shelf behind the icons, and a chevron trail between them — retina, with a
  `@2x` and a TIFF.
- **Checks label legibility** with WCAG contrast on the worst pixels behind the icon labels, for the
  label colours Finder may use (`check_background.py`).
- **Mocks the window up** with the real title bar, icons and labels in both colours (`mockup.py`).
- **Captures the mounted Finder window and measures it** (`capture_window.sh`, `verify_render.py`):
  did the background render, how tall is the title bar, was the retina image used, what colour are
  the labels.
- **Fixes** electron-builder versions that silently build a plain window (`fix_dmg_background.sh`).

## Install

Copy this folder into your agent's skills directory, e.g. for Claude Code:

```
cp -R dmg-background ~/.claude/skills/
```

## Quick start

```
pip3 install pillow
```
```
cp dmg.example.json dmg.json
```
```
python3 scripts/make_background.py --out build
```
```
python3 scripts/check_background.py build/background.png
```

Then wire `build/background.png` into your build tool (`references/build-tools.md`), build, and run
the capture + verify steps in `SKILL.md`.

## Requirements

macOS, Python 3 with Pillow, and for verification: Screen Recording and Finder automation
permission for your terminal. Rendering your own SVG artwork (`render_background.sh`) additionally
needs an SVG rasteriser — `brew install librsvg` is best; ImageMagick works but is weakest.

## What is and is not verified

Measured on **macOS 26.6.2, Apple Silicon** with electron-builder 24.13.3 – 26.18.0, dmgbuild 2.0.0
and `hdiutil`. **Older macOS, Intel, CI runners, Tauri and create-dmg are untested** — the default
label rule is deliberately conservative for that reason, and `scripts/verify_render.py` exists so you
can measure your own stack. See [`references/compatibility.md`](references/compatibility.md) for the
full record and how to add yours.

## Files

```
SKILL.md                   the workflow and rules
dmg.example.json           geometry, label colours, brand palette
references/                artwork guidance, per-tool wiring, compatibility record
scripts/                   generator, checker, mockup, capture, verifier, fix
```
