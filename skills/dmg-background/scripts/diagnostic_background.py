#!/usr/bin/env python3
"""Write a diagnostic DMG background that makes every silent failure visible.

    python3 diagnostic_background.py --out build/diag [--config dmg.json]

Ship THIS in place of your real artwork once, capture the window
(scripts/capture_window.sh), and run scripts/verify_render.py on the result. It tells you,
for the macOS and build tool in front of you: whether the background rendered at all,
how tall the title bar is, whether the retina (2x) representation was used, and which
colour Finder drew the icon labels in.

What is on it:
  coloured 6pt bands on the four edges   padding / clipping (the green bottom band is hidden by the title bar)
  20pt grid + y labels                    where the visible area really ends
  "ASSET 1x"/"ASSET 2x" marker            which representation Finder drew
  flat mid-grey patches under the labels  clean ground for measuring the label ink colour
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _art
import geometry

PATCH = (126, 126, 126)
BANDS = {"top": (220, 40, 40), "bottom": (40, 170, 60), "left": (50, 80, 220), "right": (240, 200, 30)}


def draw(cfg, s):
    from PIL import Image, ImageDraw

    W, H = cfg["image"]["width"], cfg["image"]["height"]
    im = Image.new("RGB", (W * s, H * s), (150, 150, 150))
    d = ImageDraw.Draw(im)
    f = _art.font(9 * s)
    line = max(1, s // 2) if s > 1 else 1  # 1 device pixel at 2x, 1pt at 1x: the width gives retina away
    for x in range(0, W + 1, 20):
        d.line([(x * s, 0), (x * s, H * s)], fill=(90, 90, 90) if x % 100 == 0 else (120, 120, 120), width=line)
    for y in range(0, H + 1, 20):
        d.line([(0, y * s), (W * s, y * s)], fill=(90, 90, 90) if y % 100 == 0 else (120, 120, 120), width=line)
    ic = cfg["icons"]
    top = ic["app"]["y"] + ic["size"] // 2 + 2
    for cx in (ic["app"]["x"], ic["applications"]["x"]):
        half = round(ic["size"] * 0.7)
        d.rectangle([(cx - half) * s, top * s, (cx + half) * s, (top + 40) * s], fill=PATCH)
    for y in range(40, H, 40):
        d.text((24 * s, (y - 5) * s), f"y={y}", fill=(0, 0, 0), font=f)
    vis = cfg["window"]["visibleHeight"]
    d.line([(0, vis * s), (W * s, vis * s)], fill=(200, 0, 120), width=max(1, s))
    d.text((W * s // 2 - 70 * s, (vis - 12) * s), f"visible height {vis}pt (nominal)", fill=(200, 0, 120), font=f)
    d.text((W * s // 2 - 40 * s, 30 * s), f"ASSET {s}x", fill=(0, 0, 0), font=_art.font(22 * s))
    t = 6 * s
    d.rectangle([0, 0, W * s, t], fill=BANDS["top"])
    d.rectangle([0, H * s - t, W * s, H * s], fill=BANDS["bottom"])
    d.rectangle([0, 0, t, H * s], fill=BANDS["left"])
    d.rectangle([W * s - t, 0, W * s, H * s], fill=BANDS["right"])
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="build/diag")
    ap.add_argument("--config")
    a = ap.parse_args()
    _art.need_pillow()
    cfg = geometry.load(a.config)
    os.makedirs(a.out, exist_ok=True)
    _art.save_retina_set(draw(cfg, 1), draw(cfg, 2), a.out, name="background")
    print(f"wrote {a.out}/background.png, background@2x.png, background.tiff")


if __name__ == "__main__":
    main()
