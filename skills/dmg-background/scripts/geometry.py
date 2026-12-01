#!/usr/bin/env python3
"""Single source of truth for DMG geometry.

    geometry.py [--config dmg.json] --shell        # VAR=value lines, for `eval` in bash
    geometry.py [--config dmg.json] image.height   # one dotted key

Reads ./dmg.json (or --config). Missing keys fall back to the defaults below.

Model: the window is as tall as the image, and the title bar covers the top of the
window, so only `image.height - titleBar` points of the image are visible. The
visible area is anchored to the TOP of the image; the bottom `titleBar` points are
never seen. Icon coordinates are measured from the top of the visible area.
"""
import argparse
import json
import os
import shlex
import sys

DEFAULTS = {
    "window": {"width": 540, "visibleHeight": 380, "titleBar": 32},
    "icons": {"size": 100, "app": {"x": 140, "y": 225}, "applications": {"x": 400, "y": 225}},
    "labels": {"text": ["dark", "white"]},
    "brand": {"field": "#15171c", "accent": "#e8a317", "wordmark": "YourApp"},
}


def _merge(base, over):
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load(path=None):
    path = path or ("dmg.json" if os.path.exists("dmg.json") else None)
    cfg = _merge(DEFAULTS, json.load(open(path)) if path else {})
    w = cfg["window"]
    cfg["image"] = {"width": w["width"], "height": w["visibleHeight"] + w["titleBar"]}
    return cfg


def shell_vars(c):
    i = c["icons"]
    pairs = {
        "IMG_W": c["image"]["width"], "IMG_H": c["image"]["height"],
        "VIS_H": c["window"]["visibleHeight"], "TITLEBAR": c["window"]["titleBar"],
        "ICON_SIZE": i["size"], "APP_X": i["app"]["x"], "APP_Y": i["app"]["y"],
        "APPS_X": i["applications"]["x"], "APPS_Y": i["applications"]["y"],
    }
    # The output is `eval`ed by the shell scripts, and dmg.json comes from whatever
    # directory they run in — so accept only plain integers, and quote regardless.
    for k, v in pairs.items():
        if type(v) is not int:
            sys.exit(f"geometry.py: {k} must be an integer in dmg.json, got {v!r}")
    return "\n".join(f"{k}={shlex.quote(str(v))}" for k, v in pairs.items())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--shell", action="store_true")
    ap.add_argument("key", nargs="?")
    a = ap.parse_args()
    cfg = load(a.config)
    if a.shell:
        print(shell_vars(cfg))
    elif a.key:
        v = cfg
        for part in a.key.split("."):
            v = v[part]
        print(v)
    else:
        print(json.dumps(cfg, indent=2))
