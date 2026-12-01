---
name: dmg-background
description: Design, build and verify a styled macOS DMG install window — the background artwork, icon positions and Applications drop target a user sees when opening a .dmg. Includes a starter generator, a label-contrast checker, a window-capture verifier that proves the background actually rendered, and a fix for electron-builder versions that silently produce a plain window. Use whenever packaging or releasing a macOS app, configuring a dmg block or bundle target (electron-builder, Tauri, create-dmg, dmgbuild, hdiutil), making installer or disk-image artwork, or debugging a DMG background that is missing, grey, blurry, clipped, or has unreadable icon labels. Reach for it proactively when a Mac app is about to ship — the bare Finder default reads as unfinished.
---

# Styled macOS DMG backgrounds

The install window is the first thing a user sees. A styled one needs no installer framework:
a background image in a hidden folder inside the volume, icon positions stored in `.DS_Store`,
and a symlink to `/Applications`. Build tools assemble all three from a config block. Most of the
work is the artwork — and **verification**, because every failure here is silent.

## The one rule: measure, don't inspect

When a DMG background fails, there is no error. The PNG is right, `.DS_Store` looks perfect, the
build succeeds, and the window opens plain. Byte-level checks (alias size, `.DS_Store` contents)
have proved unreliable — a working fix once failed such a check. **Only a screenshot of the
mounted window tells the truth**, so the workflow ends with `capture_window.sh` +
`verify_render.py`, which measure render, title-bar height, retina use and label colour.

Behaviour varies by macOS version and build-tool version. `references/compatibility.md` records
what has been **measured** (macOS 26.6.2 arm64 only) and what has not. Treat anything unmeasured
as unknown, and run the diagnostic (step 6) on the macOS you care about.

## Geometry — `dmg.json`

Every script reads one `dmg.json` (copy `dmg.example.json`). Defaults:

| | |
|---|---|
| Window width | 540pt |
| Visible height | 380pt |
| Title bar | 32pt (measured on macOS 26; older releases unverified) |
| **Image size** | **540 × 412** = width × (visible + title bar) |
| Icons | size 100; app at (140, 225), Applications at (400, 225) |

The model, confirmed by measurement: **the window is as tall as the image, and the title bar covers
the top of the window, so the bottom 32pt of the image is never seen.** The image is anchored to the
top of the visible area, and icon coordinates are measured from it. Consequences:

- Make the image `width × (visible + titleBar)`; a mismatch pads the window with dead white space.
- **Nothing important in the bottom 32pt.** Continue the floor colour down into it — on a release
  with a thinner title bar a sliver of it shows, so it must look like more floor.
- Icons occupy x 90–190 and 350–450; the only free span between them is **x 190–350**.

## Label legibility — the constraint that kills most designs

Finder draws icon labels in its own colour; the artwork cannot change it.

- **macOS 26.6.2 (measured):** near-black in *both* appearances whenever a background picture is
  set, on every background tested. A dark field under the labels is illegible in both modes.
- **Older macOS (unverified):** believed to switch to white in Dark Mode.

So the default is to stay legible for **both** (`"labels": {"text": ["dark","white"]}`): a flat grey
behind the labels of **sRGB 104–148**, best ≈126, giving ~4.1:1 for each. No grey reaches 4.5:1 for
both. Set `["dark"]` only if you target macOS 26+ exclusively; the grey can then go lighter
(≥133 for 4.5:1). `scripts/check_background.py` computes WCAG contrast on the *worst* pixels behind
the label rows (which span two lines — long names wrap), not the average.

A dark-brand app therefore needs a mid-grey **shelf** behind the icons; a light-brand app, a darker
one. Decide where it goes first, then compose around it (`references/artwork.md`).

## Workflow

**0. Setup.** `pip3 install pillow`, then `cp dmg.example.json dmg.json` and edit it. All scripts
run from the directory holding `dmg.json` (or pass `--config`).

**1. Find the brand — do not invent it.** Look in `assets/`, `build/`, `resources/`, `.github/`, the
app icon and any marketing page (grep it for hex colours; the most frequent are the real palette).
Put the palette in `dmg.json` → `brand`. No brand assets at all: say so and ask.

**2. Compose.** Either:
- `python3 scripts/make_background.py --out build` — a starter (field, full-bleed grey horizon,
  chevron trail in the gap, wordmark) that already satisfies the contrast rule; or
- your own art, authored at the image size, then `scripts/render_background.sh art.svg build`.

Both write `background.png` (1x), `background@2x.png` and `background.tiff`. Read
`references/artwork.md` before composing your own. Use the gap between the icons for something
inherently directional in the product's own vocabulary; a restrained brand-coloured chevron beats
a stock one. Never put the version number in the art — it goes stale every release.

**3. Check.** `python3 scripts/check_background.py build/background.png` — PNG really is a PNG,
size matches, `@2x` is exactly double, labels legible. Treat a contrast failure as a blocker.

**4. Mock it up.** `python3 scripts/mockup.py build/background.png --app-icon path/to/icon.icns`
composites the title bar, real icons and labels in *both* colours. Look at it; iterate here, not
after packaging.

**5. Wire the build tool.** `references/build-tools.md` — each tool has its own trap.

**6. Build, capture, verify.** The first time on a new macOS or tool version, build with the
*diagnostic* background in place of yours (`python3 scripts/diagnostic_background.py --out build/diag`)
so every failure is visible. Then:

```
scripts/capture_window.sh dist/App.dmg out.png
```
```
python3 scripts/verify_render.py out.png build/diag/background.png --retina build/diag/background@2x.png
```

It reports `render` (did the background appear), `title bar`, `retina` and `label ink`, plus a
one-line summary for `compatibility.md`. Add `--appearance light|dark` to the capture to test both
modes (it restores your setting). Then repeat with the real art. Needs Screen Recording and Finder
automation permission; if you cannot capture, **say so** rather than claiming it renders, and hand
the user `open dist/App.dmg`.

**7. Only if `render: NO` — fix it.** Known cause: electron-builder ≤ 26.4.1 on Apple Silicon
(upgrade to ≥ 26.5.0 first; that is the real fix). Otherwise
`scripts/fix_dmg_background.sh dist/App.dmg` makes Finder rewrite `.DS_Store`, then re-verify. It
invalidates any signature on the DMG itself, so run it before signing.

## Verify before shipping

- [ ] Captured the mounted window (not just inspected files); `render: YES`
- [ ] Title bar measured; nothing important in the hidden strip
- [ ] `retina:` reports the 2x representation in use (or you accepted a soft 1x)
- [ ] Labels legible in both colours (mockup) and in Light and Dark (capture) — `label ink` noted
- [ ] No white padding on any edge
- [ ] Dragging actually installs
- [ ] The fix, if needed, runs wherever the *shipped* DMG is built — CI that uploads in the same
      command as it packages (`--publish always`) leaves no point to post-process

When something on this list was not verified, name it. A DMG that renders plain looks identical to
one nobody checked.

## Things that cost an afternoon each

- **`sips` inherits the source format.** Converting a JPEG and naming it `.png` writes JPEG data,
  warns about the suffix, and exits 0. Pass `-s format png` and check with `file`.
- **Tools silently build a TIFF** from a `background@2x.png` sitting next to `background.png`
  (electron-builder, dmgbuild). Measured on macOS 26 this *renders* and gives crisp retina — it is
  a feature, not a trap — but know it is happening.
- **`window` size in electron-builder is ignored once a `background` is set** (≥ 26): the window is
  the image size. Size the image, not the config.
- **A `.png` name proves nothing** — `check_background.py` reads the header.
- **A sleeping display breaks window capture.** `screencapture -l` fails with "could not create
  image from window" while full-screen capture still seems fine. `capture_window.sh` wakes the
  display first; if you script your own capture, do the same (`caffeinate -u`).