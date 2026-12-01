#!/usr/bin/env python3
"""Show what the DMG window will look like, without building a DMG.

    python3 mockup.py build/background.png --app-icon path/to/icon.icns [--label "My App"] [-o mock.png]

Composites a title bar (so you see the bottom of the image disappear under it), the real
app icon, the real Applications folder icon, and filename labels in BOTH colours Finder
may use: near-black (macOS 26, any appearance) and white (older macOS in Dark Mode,
unverified). Two seconds here saves a full app build.

Needs Pillow:  pip3 install pillow
"""
import argparse
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _art
import _color
import geometry

APPS_ICON = "/System/Library/CoreServices/CoreTypes.bundle/Contents/Resources/ApplicationsFolderIcon.icns"
BARS = {"dark": (236, 236, 238), "white": (44, 44, 47)}  # title bar fill per panel


def load_icon(path, size, tmp):
    """Accept .icns, .app, or any raster; return an RGBA image at `size`."""
    from PIL import Image
    if path.endswith(".app"):
        res = os.path.join(path, "Contents", "Resources")
        icns = [f for f in os.listdir(res) if f.endswith(".icns")] if os.path.isdir(res) else []
        if not icns:
            sys.exit(f"no .icns inside {path}")
        path = os.path.join(res, icns[0])
    if path.endswith(".icns"):
        png = os.path.join(tmp, "icon.png")
        subprocess.run(["sips", "-s", "format", "png", path, "--out", png], check=True, capture_output=True)
        path = png
    return Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("background")
    ap.add_argument("--app-icon", required=True, help=".icns, .app, or a PNG")
    ap.add_argument("--label", default="Your App")
    ap.add_argument("--config")
    ap.add_argument("-o", "--out", default="dmg-mockup.png")
    a = ap.parse_args()
    _art.need_pillow()
    from PIL import Image, ImageDraw

    cfg = geometry.load(a.config)
    ic, win = cfg["icons"], cfg["window"]
    S = 2  # draw at 2x so the mockup is crisp
    bg_path = a.background.replace(".png", "@2x.png")
    bg = Image.open(bg_path if os.path.exists(bg_path) else a.background).convert("RGB")
    bg = bg.resize((win["width"] * S, cfg["image"]["height"] * S))
    f = _art.font(12 * S)

    with tempfile.TemporaryDirectory() as tmp:
        app = load_icon(a.app_icon, ic["size"] * S, tmp)
        apps = load_icon(APPS_ICON, ic["size"] * S, tmp)
        panels = []
        for ink in ("dark", "white"):
            win_img = Image.new("RGB", (win["width"] * S, (win["titleBar"] + win["visibleHeight"]) * S), BARS[ink])
            win_img.paste(bg.crop((0, 0, win["width"] * S, win["visibleHeight"] * S)), (0, win["titleBar"] * S))
            d = ImageDraw.Draw(win_img)
            for i, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
                d.ellipse([(14 + i * 20) * S, 10 * S, (14 + i * 20 + 12) * S, 22 * S], fill=c)
            colour = _color.DARK_LABEL if ink == "dark" else _color.WHITE_LABEL
            for pos, icon, text in ((ic["app"], app, a.label), (ic["applications"], apps, "Applications")):
                x = (pos["x"] - ic["size"] // 2) * S
                y = (pos["y"] - ic["size"] // 2 + win["titleBar"]) * S
                win_img.paste(icon, (x, y), icon)
                d.text((pos["x"] * S - d.textlength(text, font=f) / 2, y + (ic["size"] + 6) * S), text, font=f, fill=colour)
            panels.append(win_img)

        gap = 16 * S
        out = Image.new("RGB", (panels[0].width * 2 + gap, panels[0].height), (120, 120, 120))
        out.paste(panels[0], (0, 0))
        out.paste(panels[1], (panels[0].width + gap, 0))
        out.save(a.out)

    print(f"wrote {a.out}")
    print("Left: near-black labels (macOS 26, any appearance). Right: white labels (older macOS, Dark Mode — unverified).")
    print(f"Everything below y={win['visibleHeight']}pt of the image is hidden by the title bar. "
          "Check: both label sets legible, icon columns clear, nothing important near the bottom.")


if __name__ == "__main__":
    main()
