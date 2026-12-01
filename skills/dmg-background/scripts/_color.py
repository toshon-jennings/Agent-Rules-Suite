"""Colour maths shared by the scripts: WCAG relative luminance and contrast."""

# Finder draws icon labels in one of these. macOS 26 (measured): near-black in both
# appearances whenever a background picture is set. Earlier releases: believed to
# switch to white in Dark Mode (UNVERIFIED) — which is why both are checked by default.
DARK_LABEL = (29, 29, 31)
WHITE_LABEL = (255, 255, 255)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(rgb):
    r, g, b = map(_lin, rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def ensure_contrast(fg, bg, target):
    """Nudge `fg` toward black or white (whichever helps more) until it clears `target` vs `bg`."""
    if contrast(fg, bg) >= target:
        return fg
    best = max(((0, 0, 0), (255, 255, 255)), key=lambda e: contrast(e, bg))
    for step in range(1, 21):
        t = step / 20
        mixed = tuple(round(f + (e - f) * t) for f, e in zip(fg, best))
        if contrast(mixed, bg) >= target:
            return mixed
    return best
