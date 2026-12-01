#!/usr/bin/env python3
"""Validate a DMG background before it costs you a build.

    python3 check_background.py build/background.png [--config dmg.json]

Checks, in order: the file is really a PNG; its size equals the window (image) size;
a @2x sibling, if present, is exactly double; and the icon label rows stay legible
for every label colour listed in dmg.json "labels.text" (default: near-black AND
white, because Finder's choice varies by macOS version).

Contrast is WCAG, measured on the WORST pixel behind the labels (5th/95th
percentile), not the average — a mean hides a bright speck behind a letter. Label
rows span two text lines because long app names wrap.

Needs Pillow:  pip3 install pillow
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _color
import geometry

FAIL, WARN = 3.0, 4.5  # below FAIL: unreadable; below WARN: weak (labels are small text)


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else None


def label_pixels(im, cx, top, bottom, half):
    px = im.crop((cx - half, top, cx + half, bottom)).convert("RGB")
    return list(px.get_flattened_data() if hasattr(px, "get_flattened_data") else px.getdata())


def percentile(sorted_vals, p):
    return sorted_vals[min(len(sorted_vals) - 1, max(0, int(p * len(sorted_vals))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("background")
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg = geometry.load(args.config)
    W, H = cfg["image"]["width"], cfg["image"]["height"]
    ic = cfg["icons"]
    problems, warnings = [], []

    size = png_size(args.background)
    if size is None:
        print("FAIL  format: not a PNG (a converted JPEG can carry a .png name — use `sips -s format png`)")
        return 1
    if size != (W, H):
        problems.append(f"is {size[0]}x{size[1]}; the window/image is {W}x{H} "
                        f"(visible {cfg['window']['visibleHeight']} + title bar {cfg['window']['titleBar']})")
        print(f"FAIL  size: {size[0]}x{size[1]}, expected {W}x{H}")
    else:
        print(f"ok    size: {W}x{H} PNG  (top {cfg['window']['visibleHeight']}pt visible; bottom "
              f"{cfg['window']['titleBar']}pt sits under the title bar)")

    retina = args.background.replace(".png", "@2x.png")
    if os.path.exists(retina):
        r = png_size(retina)
        if r != (W * 2, H * 2):
            problems.append(f"{os.path.basename(retina)} is {r}, expected {W * 2}x{H * 2}")
        else:
            print(f"ok    retina: {os.path.basename(retina)} is {W * 2}x{H * 2}")
    else:
        warnings.append("no @2x sibling — the background will be soft on retina displays")

    try:
        from PIL import Image
    except ImportError:
        sys.exit("needs Pillow: pip3 install pillow")
    im = Image.open(args.background)

    half = round(ic["size"] * 0.7)
    top = ic["app"]["y"] + ic["size"] // 2 + 4
    bottom = top + 36
    need = cfg["labels"]["text"]
    # With both colours required the best any flat grey can do is ~4.1:1, so don't call that weak.
    warn_at = 4.0 if {"dark", "white"} <= set(need) else WARN
    print(f"\nlabel rows y={top}-{bottom}, x ±{half}; need: {', '.join(need)}  (>= {FAIL:.1f}:1 required, {warn_at:.1f}:1 preferred)")
    for name, cx in (("app label", ic["app"]["x"]), ("Applications", ic["applications"]["x"])):
        pixels = label_pixels(im, cx, top, bottom, half)
        ls = sorted(_color.lum(p) for p in pixels)
        lo_p, hi_p = percentile(ls, 0.05), percentile(ls, 0.95)
        # contrast from luminance: (hi+.05)/(lo+.05)
        c_dark = (lo_p + 0.05) / (_color.lum(_color.DARK_LABEL) + 0.05)
        c_white = 1.05 / (hi_p + 0.05)
        for label, c in (("dark", c_dark), ("white", c_white)):
            if label not in need:
                verdict = "(not required)"
            elif c < FAIL:
                verdict = "FAIL"
                problems.append(f"{name}: {label} labels only {c:.1f}:1 — {'lighten' if label == 'dark' else 'darken'} the area behind them")
            elif c < warn_at:
                verdict = "weak"
                warnings.append(f"{name}: {label} labels {c:.1f}:1")
            else:
                verdict = "ok"
            print(f"  {name:<13} {label:<5} labels  {c:4.1f}:1  {verdict}")

    if "dark" in need and "white" in need:
        ok = [g for g in range(256) if min(_color.contrast((g,) * 3, _color.DARK_LABEL),
                                           _color.contrast((g,) * 3, _color.WHITE_LABEL)) >= FAIL]
        best = max(range(256), key=lambda g: min(_color.contrast((g,) * 3, _color.DARK_LABEL),
                                                 _color.contrast((g,) * 3, _color.WHITE_LABEL)))
        print(f"\nBoth colours required: a flat grey behind the labels needs sRGB {ok[0]}-{ok[-1]}; "
              f"best is {best} ({min(_color.contrast((best,) * 3, _color.DARK_LABEL), _color.contrast((best,) * 3, _color.WHITE_LABEL)):.1f}:1 each). "
              f"No grey reaches {WARN}:1 for both — set labels.text to [\"dark\"] if you only target macOS 26+.")

    for w in warnings:
        print(f"warn  {w}")
    if problems:
        print("\nfix before shipping:")
        print("\n".join(f"  - {p}" for p in problems))
        return 1
    print("\npasses. Still mock it up and still mount it — neither is checkable from here.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
