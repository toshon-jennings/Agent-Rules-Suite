# Composing the artwork

## Band structure (points, from the top of the visible area)

| Band | y | Job |
|---|---|---|
| **Field** | 0 – ~140 | Where the drama lives: wordmark, atmosphere, whatever carries the brand |
| **Shelf** | ~250 – 326 opaque, fading in from ~110 | Neutral grey. Icons and **two-line** labels sit here. Non-negotiable |
| **Floor** | ~326 – 412 | Calm. At most a quiet mark. The bottom 32pt is hidden by the title bar — continue the floor into it |

The shelf exists because of the label rule in `SKILL.md`: a flat grey of sRGB 104–148 (best ≈126)
keeps both near-black and white labels legible. For a dark brand it is a grey horizon rising out of a
dark field; for a light brand, a darker band across a light one. The field and floor carry contrast;
the shelf stays neutral.

**Give the shelf a reason to exist.** A feathered grey rectangle floating on a dark field reads as a
UI panel someone forgot to remove — the first version of `make_background.py` did exactly this. What
works:

- **A full-bleed horizon.** Let the field fade down into the grey over ~140pt with no left/right
  edges, so the band is atmosphere rather than geometry. Only the luminance *under the labels* is
  constrained, so everything else is free: the starter adds a soft light in the gap between the
  icons, clear of the label zones.
- **A native artifact of the product** — a selected line in a terminal, a highlighted table row, an
  exposed layer. Then a crisp edge is the point, not a mistake.

## The gap carries the install gesture

x 190–350 is the only free span between the icons, and it is where a stock DMG puts a generic arrow.
Put something from the product's own vocabulary that is *inherently directional* there instead:

- a light source whose beam falls rightward onto the Applications folder;
- a terminal app: a `❯` prompt followed by a block cursor stepping right and fading out;
- a pipeline or stream: items moving left to right.

If nothing in the product suggests direction, a restrained chevron trail in a brand colour is still
better than a stock one (the starter draws three, fading rightward, in the field colour).
This is the single element that makes a DMG look designed rather than templated.

## Deriving the look from what the project ships

Do not invent a visual language; pull it.

- **From a logo SVG** — embed the path data verbatim so the wordmark is the real mark. Read its
  construction: if every coordinate is a multiple of 6, the brand is on a 6px grid, and anything new
  you draw should be too. Pick a scale that keeps the grid on integer pixels.
- **From a marketing page or og-image** — grep the HTML/CSS for hex values and count them. The most
  frequent are the real palette; the long tail is incidental.
- **From the app icon** — gives the silhouette and weight of the icon that will sit on the shelf, so
  you can judge contrast before rendering.

If you need a glyph the brand has no vector for, trace it from a raster: crop, scale up, read the
letterform off the grid. Blocky and pixel-grid brands trace exactly.

## Things that reliably go wrong

- **Warm accents on the grey shelf.** Amber and similar brand colours land near the shelf's
  luminance and vanish. Anything drawn *on* the shelf must be clearly darker or lighter than it —
  compute contrast (`_color.ensure_contrast`) rather than trusting your eye on a bright display.
  Save the saturated brand colour for the dark field where it pops.
- **Random noise read as damage.** Dither, grain and dissolve want to be *ordered*. A random scatter
  along an edge reads as a torn image; an ordered 1/2 → 1/4 → 1/8 ramp reads as a deliberate fade.
- **Type in the artwork.** A wordmark in the field is fine. Keep type away from the icons — it
  collides with Finder's labels — and never put a version number in it.
- **"Drag to install"** is redundant with the layout and always looks cluttered.
- **Filling the icon columns.** Generators love to put rocks, foliage or UI chrome exactly where the
  icons land. Empty space in the left and right thirds is the requirement, not a flaw.
- **Detail in the bottom 32pt.** It is under the title bar and will never be seen.

## If you have an image generator

Ask for a **still** at **16:9**, the highest resolution offered, then crop to the image aspect
(540:412). 16:9 is wider than the target, so the crop takes from the sides and the full height — and
every band boundary — survives; a 4:3 source crops vertically and shifts the bands off the
coordinates you calibrated. Write the prompt around the band structure: dark field up top, a pale
band across the lower-middle, calm below, **empty left and right thirds** (state it as a requirement
or it will be filled), and negative-prompt text, lettering, watermarks, arrows, UI, people and heavy
texture in the lower half. Video-first generators blur anything moving — ask for a still.

Then `scripts/render_background.sh generated.png build` and `scripts/check_background.py`.

## DMG = one strong still. First run = motion.

Finder cannot animate a folder background. Put animated intros in the app's first-launch window.
