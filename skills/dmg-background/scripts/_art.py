"""Small drawing helpers shared by make_background.py and diagnostic_background.py."""
import subprocess
import sys

FONTS = {
    False: ["/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"],
    True: ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"],
}


def need_pillow():
    try:
        import PIL  # noqa: F401
    except ImportError:
        sys.exit("needs Pillow: pip3 install pillow")


def font(size, bold=False):
    from PIL import ImageFont
    for path in FONTS[bold]:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def ramp(n, start, end, feather_in, feather_out=None):
    """0-255 alpha per pixel: fades in over [start, start+feather_in], out over [end-feather_out, end]."""
    feather_out = feather_in if feather_out is None else feather_out
    out = []
    for i in range(n):
        up = min(1.0, max(0.0, (i - start) / feather_in)) if feather_in else float(i >= start)
        down = min(1.0, max(0.0, (end - i) / feather_out)) if feather_out else float(i < end)
        out.append(round(255 * min(up, down)))
    return out


def save_retina_set(img1, img2, out_dir, name="background"):
    """Write name.png (72 dpi), name@2x.png (144 dpi) and a multi-representation name.tiff."""
    img1.save(f"{out_dir}/{name}.png", dpi=(72, 72))
    img2.save(f"{out_dir}/{name}@2x.png", dpi=(144, 144))
    # -cathidpicheck is what electron-builder itself uses; it validates the 1x/2x pair.
    subprocess.run(["tiffutil", "-cathidpicheck", f"{out_dir}/{name}.png", f"{out_dir}/{name}@2x.png",
                    "-out", f"{out_dir}/{name}.tiff"], check=True, capture_output=True)
