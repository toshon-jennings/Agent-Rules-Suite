#!/usr/bin/env python3
"""Measure what Finder actually drew, from a window capture.

    python3 verify_render.py capture.png build/background.png \
        [--retina build/background@2x.png] [--config dmg.json] [--note "dark mode, electron-builder 26.18"]

`capture.png` comes from scripts/capture_window.sh. This is the check that matters:
every way a DMG background fails, it fails silently, and the file on disk looks perfect.

It aligns a strip of the capture with the same strip of your background, searching
over title-bar heights, and reports:
  render     did the background appear at all (vs a plain system window)?
  title bar  how many points it covers -> how much of the image is visible
  retina     did Finder use the @2x representation?   (needs --retina)
  label ink  which colour Finder drew the icon labels in

Exit code 1 if the background did not render. The last line is a one-line summary to
paste into references/compatibility.md. Run it with the DIAGNOSTIC background
(scripts/diagnostic_background.py) for the most informative result.
"""
import argparse
import os
import platform
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _art
import geometry

RENDER_TOLERANCE = 12.0  # mean abs error, 0-255, for "this strip matches the artwork"


def strip_error(cap, ref, scale, x0, x1, y0, y1, t):
    """Mean abs error between ref[x0:x1, y0:y1] (points) and the capture offset down by t points."""
    from PIL import Image, ImageChops, ImageStat
    box = (round(x0 * scale), round((y0 + t) * scale), round(x1 * scale), round((y1 + t) * scale))
    # Compare in point space: shrink the (possibly 2x) capture, never blow up the 1x reference.
    got = cap.crop(box).resize((x1 - x0, y1 - y0), Image.LANCZOS)
    return sum(ImageStat.Stat(ImageChops.difference(got, ref.crop((x0, y0, x1, y1)))).mean) / 3


def ink(cap, scale, cx, top, bottom, half, t):
    px = cap.crop((round((cx - half) * scale), round((top + t) * scale),
                   round((cx + half) * scale), round((bottom + t) * scale))).convert("L")
    v = sorted(px.get_flattened_data() if hasattr(px, "get_flattened_data") else px.getdata())
    bg, lo, hi = v[len(v) // 2], v[0], v[-1]
    return ("near-black", lo, bg) if bg - lo > hi - bg else ("white", hi, bg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("capture")
    ap.add_argument("background")
    ap.add_argument("--retina")
    ap.add_argument("--config")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    _art.need_pillow()
    from PIL import Image, ImageStat

    cfg = geometry.load(a.config)
    W, H = cfg["image"]["width"], cfg["image"]["height"]
    ic = cfg["icons"]
    cap = Image.open(a.capture).convert("RGB")
    ref = Image.open(a.background).convert("RGB")
    scale = cap.width / W
    if abs(scale - round(scale)) > 0.05:
        print(f"warn  capture is {cap.width}px wide for a {W}pt window (scale {scale:.2f}) — window may not be {W}pt wide")

    x0, x1 = 4, min(60, ic["app"]["x"] - ic["size"] // 2 - 12)  # left strip, clear of the icon
    y0, y1 = 0, 200
    errs = {t: strip_error(cap, ref, scale, x0, x1, y0, y1, t) for t in range(0, 49)}
    t = min(errs, key=errs.get)
    err = errs[t]
    flat = ImageStat.Stat(ref.crop((x0, y0, x1, y1)).convert("L")).stddev[0] < 4
    # Rendered if the art matches the capture AND explains it far better than a flat colour
    # would (a plain system window is flat). Fine detail legitimately differs a little
    # between 1x and 2x anti-aliasing, so the absolute tolerance is loose.
    strip = cap.crop((round(x0 * scale), round((y0 + t) * scale), round(x1 * scale), round((y1 + t) * scale)))
    mean = ImageStat.Stat(strip).mean
    from PIL import ImageChops
    flat_err = sum(ImageStat.Stat(ImageChops.difference(strip, Image.new("RGB", strip.size, tuple(round(m) for m in mean)))).mean) / 3
    rendered = err < RENDER_TOLERANCE and (flat or err < 0.6 * flat_err)

    print(f"render     : {'YES' if rendered else 'NO — plain system window, the background was not drawn'}"
          f"  (strip error {err:.1f}/255{', art is flat so alignment is unproven' if flat else ''})")
    title = vis = None
    if rendered:
        title, vis = t, H - t
        print(f"title bar  : {t}pt  -> {vis}pt of the {H}pt image is visible "
              f"(config assumes {cfg['window']['titleBar']}pt / {cfg['window']['visibleHeight']}pt)"
              + ("  [unproven: flat art]" if flat else ""))
    else:
        t = cfg["window"]["titleBar"]

    retina = "n/a"
    if a.retina and rendered:
        ref2 = Image.open(a.retina).convert("RGB")
        if scale < 1.5:
            retina = "n/a (non-retina capture)"
        else:
            x0d, x1d, y0d, y1d = (round(v * scale) for v in (x0, x1, y0, y1))
            got = cap.crop((x0d, y0d + round(t * scale), x1d, y1d + round(t * scale)))
            from PIL import ImageChops
            e2 = sum(ImageStat.Stat(ImageChops.difference(got, ref2.crop((x0d, y0d, x1d, y1d)))).mean) / 3
            e1 = sum(ImageStat.Stat(ImageChops.difference(
                got, ref.crop((x0, y0, x1, y1)).resize(got.size, Image.BICUBIC))).mean) / 3
            retina = ("2x representation in use" if e2 + 0.5 < e1 else
                      "1x only (soft on retina)" if e1 + 0.5 < e2 else "indeterminate (art has no fine detail)")
            print(f"retina     : {retina}  (error vs 2x {e2:.1f}, vs upscaled 1x {e1:.1f})")

    half = round(ic["size"] * 0.7)
    top, bottom = ic["app"]["y"] + ic["size"] // 2 + 4, ic["app"]["y"] + ic["size"] // 2 + 40
    inks = []
    for cx in (ic["app"]["x"], ic["applications"]["x"]):
        inks.append(ink(cap, scale, cx, top, bottom, half, t))
    colour = inks[0][0] if inks[0][0] == inks[1][0] else "mixed"
    print(f"label ink  : {colour}  (luma {inks[0][1]} on {inks[0][2]}, {inks[1][1]} on {inks[1][2]})"
          + ("" if rendered else "  [no background drawn, so this is Finder's default]"))

    mac = platform.mac_ver()[0] or "macOS ?"
    print(f"\nsummary: macOS {mac} {platform.machine()} | {a.note or 'tool ?'} | render={'yes' if rendered else 'NO'} "
          f"| titleBar={title if title is not None else '?'}pt | retina={retina} | labels={colour}")
    return 0 if rendered else 1


if __name__ == "__main__":
    sys.exit(main())
