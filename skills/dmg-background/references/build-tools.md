# Wiring the background into a build tool

Defaults from `dmg.json`: window 540 wide, image **540 × 412** (380 visible + 32 title bar), icons at
(140, 225) and (400, 225), icon size 100. **The window must be as tall as the image** — the title bar
then hides the bottom 32pt. Status of each tool is in `compatibility.md`.

## electron-builder — upgrade to ≥ 26.5.0

Versions ≤ 26.4.1 on Apple Silicon produce a plain window (see `compatibility.md`). The real fix is
`electron-builder@^26.5.0`; `fix_dmg_background.sh` is the fallback if you cannot upgrade.

```json
"dmg": {
  "background": "build/background.png",
  "iconSize": 100,
  "contents": [
    { "x": 140, "y": 225, "type": "file" },
    { "x": 400, "y": 225, "type": "link", "path": "/Applications" }
  ]
}
```

- **No `window` block.** With a `background` set, electron-builder 26.18.0 takes the window size from
  the image (`dmg-builder/out/dmgUtil.js`) and ignores `window.width/height`. Size the image.
- **Retina.** Put `background.png` (540×412) and `background@2x.png` (1080×824) side by side in the
  same folder; electron-builder runs `tiffutil -cathidpicheck` and ships the TIFF. Measured on
  macOS 26.6.2 this renders retina-crisp. Without the `@2x` file you get a soft 1x.
- `background` resolves relative to the package directory (the one holding `package.json`).
- Filesystem defaults to HFS+; `dmg.filesystem: "APFS"` changes it.
- **CI.** `electron-builder --publish always` uploads each artifact the moment it is built, so a
  post-build fix cannot run before the DMG ships. Upgrading electron-builder avoids needing one.
  If you must keep an old version, switch to `--publish never` plus an explicit upload step.

If you cannot upgrade, post-process after the build and re-verify:

```
for dmg in dist/*.dmg; do ./scripts/fix_dmg_background.sh "$dmg"; done
```

Copy the scripts into the project rather than calling them from a home-directory path.

A cheap regression guard (the failures are invisible in review) — run in CI after generating art:

```
python3 scripts/check_background.py build/background.png
```

## dmgbuild

`window_rect = ((x, y), (540, 412))`, `icon_locations`, `background = "build/background.png"`,
`filesystem = "HFS+"`. It auto-combines a `background@2x.png` sibling into a TIFF. Window size is
taken as given (not derived from the image) — set the height to the image height.

## Tauri v2 — *not re-tested*

`src-tauri/tauri.conf.json` (carried over from earlier use):

```json
"bundle": { "macOS": { "dmg": {
  "background": "icons/dmg-background.png",
  "windowSize": { "width": 540, "height": 412 },
  "appPosition": { "x": 140, "y": 225 },
  "applicationFolderPosition": { "x": 400, "y": 225 }
} } }
```

Set the window height to the image height, then **measure** (step 6 of SKILL.md) — whether Tauri
treats `windowSize` as including the title bar was not verified.

## create-dmg — *not re-tested*

```
create-dmg --volname "AppName" --background build/background.png \
  --window-size 540 412 --icon-size 100 \
  --icon "AppName.app" 140 225 --app-drop-link 400 225 \
  AppName.dmg dist/
```

It drives Finder directly, so it should not hit the alias problem. Measure the title-bar behaviour.

## No tooling — plain hdiutil

For a throwaway DMG to test artwork without a full app build:

```
mkdir -p stage/.background
```
```
cp build/background.png stage/.background/
```
```
cp -R "YourApp.app" stage/ && ln -s /Applications stage/Applications
```
```
hdiutil create -volname "YourApp" -srcfolder stage -ov -format UDZO YourApp.dmg
```

This has no `.DS_Store`, so run `scripts/fix_dmg_background.sh YourApp.dmg` to have Finder write the
window bounds, icon positions and background in one pass.
