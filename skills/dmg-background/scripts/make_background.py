#!/usr/bin/env python3
"""Generate a starter DMG background from the "brand" block of dmg.json.

    python3 make_background.py --out build [--config dmg.json]

Writes background.png (1x), background@2x.png and background.tiff — see build-tools.md
for which of the three your build tool wants.

Composition (see references/artwork.md): a field carrying the brand, a neutral grey
SHELF behind the icons and labels, a quiet floor, and a chevron trail in the gap
between the icons. The shelf grey is chosen from `labels.text` so label contrast
holds for the colours you target. This is a starting point: replace the field and
glyph with the product's own artwork once it works.

Needs Pillow:  pip3 install pillow
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _art
import _color
import geometry

# Shelf profile (points). Fully opaque from SHELF_OPAQUE to SHELF_END - FADE_OUT, which clears
# two-line labels at y 279-315; the long fade-in is what makes it read as atmosphere.
SHELF_FADE_IN, SHELF_OPAQUE, SHELF_END, FADE_OUT = 110, 250, 372, 46
GLOW_LIFT = 14
SHELF_GREY = {"both": 126, "dark": 170, "white": 90}  # tuned with check_background.py's contrast maths


def shelf_grey(need):
    return SHELF_GREY["both"] if set(need) >= {"dark", "white"} else SHELF_GREY[need[0]]


def render(cfg, s):
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    W, H = cfg["image"]["width"] * s, cfg["image"]["height"] * s
    brand = cfg["brand"]
    field = _color.hex_rgb(brand["field"])
    accent = _color.hex_rgb(brand["accent"])
    floor = _art.mix(field, (0, 0, 0), 0.35)
    top = _art.mix(field, (255, 255, 255), 0.07)

    # Field -> floor, one colour per row, stretched across the width.
    col = Image.new("RGB", (1, H))
    rows = []
    for y in range(H):
        pt = y / s
        if pt < SHELF_FADE_IN:
            rows.append(_art.mix(top, field, pt / SHELF_FADE_IN))
        elif pt < 310:
            rows.append(field)
        else:
            rows.append(_art.mix(field, floor, min(1, (pt - 310) / 40)))
    col.putdata(rows)
    img = col.resize((W, H))

    # Shelf: a full-bleed horizon. The field fades down into neutral grey with no side edges
    # (a boxed grey panel reads as forgotten UI), fully opaque behind the labels.
    g = shelf_grey(cfg["labels"]["text"])
    v = Image.new("L", (1, H))
    v.putdata(_art.ramp(H, SHELF_FADE_IN * s, SHELF_END * s, (SHELF_OPAQUE - SHELF_FADE_IN) * s, FADE_OUT * s))
    v = v.resize((W, H))
    img.paste(Image.new("RGB", (W, H), (g, g, g)), (0, 0), v)
    # A soft light in the gap between the icons, clear of the label zones, lifts the install path.
    cx, cy = W // 2, cfg["icons"]["app"]["y"] * s
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse([cx - 70 * s, cy - 42 * s, cx + 70 * s, cy + 42 * s], fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(22 * s))
    img.paste(Image.new("RGB", (W, H), (g + GLOW_LIFT,) * 3), (0, 0), ImageChops.multiply(glow, v))

    # Wordmark in the field, kept readable against it.
    d = ImageDraw.Draw(img)
    word = _color.ensure_contrast(accent, field, 4.5)
    d.text((36 * s, 40 * s), brand["wordmark"], fill=word, font=_art.font(30 * s, bold=True))
    d.rectangle([36 * s, 86 * s, 76 * s, 89 * s], fill=word)

    # Chevron trail in the gap between the icons: reads as "drag this way".
    cy = cfg["icons"]["app"]["y"]
    gap0 = cfg["icons"]["app"]["x"] + cfg["icons"]["size"] // 2 + 22
    gap1 = cfg["icons"]["applications"]["x"] - cfg["icons"]["size"] // 2 - 22
    # Drawn in the brand's field colour so the shelf reads as a window into the same palette.
    ink = _color.ensure_contrast(field, (g + GLOW_LIFT,) * 3, 4.5)
    layer = Image.new("RGBA", (W * 4, H * 4), (0, 0, 0, 0))
    ld, k = ImageDraw.Draw(layer), 4 * s
    n = 3
    for i in range(n):
        x = gap0 + (gap1 - gap0 - 18) * i / (n - 1)
        a = round(255 * (1 - 0.22 * i))
        ld.line([(x * k, (cy - 20) * k), ((x + 18) * k, cy * k), (x * k, (cy + 20) * k)],
                fill=(*ink, a), width=round(9 * k / s), joint="curve")
    layer = layer.resize((W, H), Image.LANCZOS)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="build")
    ap.add_argument("--config")
    a = ap.parse_args()
    _art.need_pillow()
    cfg = geometry.load(a.config)
    os.makedirs(a.out, exist_ok=True)
    _art.save_retina_set(render(cfg, 1), render(cfg, 2), a.out)
    print(f"wrote {a.out}/background.png, background@2x.png, background.tiff  "
          f"({cfg['image']['width']}x{cfg['image']['height']} @1x)")


if __name__ == "__main__":
    main()
