# Compatibility record

What has been **measured**, on what, and what has not. Behaviour here belongs to Finder and to
build tools that change between releases, so every claim carries a stack and a date.
Do not treat an unmeasured cell as "works".

Measured **2026-11-30** on one machine: Apple Silicon (arm64), **macOS 26.6.2**. Method: build a DMG
with the diagnostic background (`scripts/diagnostic_background.py`), mount it, capture the Finder
window by window ID, and measure pixels with `scripts/verify_render.py`. Anyone can repeat or extend
this with the same two scripts (see "Add your own measurement").

## Build tools — does the background render?

| Tool / version | Filesystem built | Background renders | Notes |
|---|---|---|---|
| electron-builder **26.18.0** | HFS+ (default; `dmg.filesystem` sets APFS) | **Yes** | `@2x` sibling → TIFF, retina in use |
| electron-builder 26.5.0 – 26.17.x | not checked | **Yes** | sampled 26.5.0, 26.6.0, 26.8.2, 26.13.0 |
| electron-builder 26.0.0 – 26.4.1 | not checked | **No — plain window** | sampled 26.0.0, 26.4.0, 26.4.1. The "arm64 → APFS" log line is **not** printed in this range, so do not use it as the tell |
| electron-builder 25.1.8 | APFS | **No — plain window** | logs "Detected arm64 process, HFS+ is unavailable. Creating dmg with APFS" |
| electron-builder 24.13.3 | APFS | **No — plain window** | same log line; `fix_dmg_background.sh` repaired it (renders, retina in use) |
| dmgbuild 2.0.0 | HFS+ and APFS | Yes (both) | auto-builds a TIFF if `name@2x.png` sits beside `name.png` |
| `hdiutil` + Finder-written alias (this skill's fix) | HFS+ and APFS | Yes (both) | PNG → 1x; TIFF → retina |

The bisect assumes the fix is monotonic: 26.4.1 is the last version sampled as broken and 26.5.0
the first sampled as rendering; versions in between were not individually tested.
`hdiutil create -fs HFS+` **does** work on Apple Silicon (verified), contrary to what the 24.x/25.x
log line implies.

## Finder behaviour

| Observation | Result (macOS 26.6.2) |
|---|---|
| Title bar height | **32pt**: 348 of a 380pt window is visible; the image is cropped at the bottom |
| Window size when a background is set | = image size in electron-builder 26.18.0 (source: `dmgUtil.js`); `window.*` config ignored. 24.13.3 honoured the configured height |
| Icon coordinates | relative to the top of the *visible* area (icon centre y=225 measured at 224.5pt) |
| Label colour with a background picture | **near-black in Light and Dark**, on backgrounds of luma 40, 90, 150, 200, 235 and a split 40\|235 |
| Label colour with no background | white in Dark Mode (default system window) |
| Multi-representation TIFF | **renders**, retina-crisp (HFS+ and APFS, Finder- and tool-written alias) |
| PNG only | renders at 1x, upscaled (soft) on retina |
| Reading `background picture` back via AppleScript | always errors — cannot be used as a check |
| Size of the alias in `.DS_Store` | **not a reliable signal** — 304–348 B generated, 596–860 B Finder-written, varying by tool and layout |

## Not measured — unknown, not "works"

- **macOS earlier than 26.** Label colour in Dark Mode (the white-labels belief), the title-bar height
  (older releases used a thinner bar), and whether TIFF retina renders are all open.
- Intel Macs; x86_64 and GitHub-hosted CI runners.
- **Tauri** and **create-dmg** (the config in `build-tools.md` is carried over, not re-tested).
- Whether the 26.5.0 change is the only relevant change; the changelog was not read.
- Notarisation/stapling interaction with the repack step in `fix_dmg_background.sh`.
- Increase Contrast / Reduce Transparency accessibility settings.

## Add your own measurement

On any macOS / tool combination, build with the diagnostic background, then:

```
scripts/capture_window.sh dist/App.dmg out.png
```
```
python3 scripts/verify_render.py out.png build/diag/background.png --retina build/diag/background@2x.png --note "toolname version"
```
```
scripts/capture_window.sh dist/App.dmg out-light.png --appearance light
```

Paste the printed `summary:` line(s) here under a dated heading. Example from this record:

```
summary: macOS 26.6.2 arm64 | electron-builder 26.18.0 | render=yes | titleBar=32pt | retina=2x representation in use | labels=near-black
```

If `titleBar` differs from 32 on your macOS, set `window.titleBar` in `dmg.json` and regenerate.
