#!/usr/bin/env bash
# render_background.sh — turn your own artwork into the files a DMG background needs.
#
#   ./render_background.sh art.svg  [outdir]     # SVG, author it at the image size from dmg.json
#   ./render_background.sh art.png  [outdir]     # a raster at least 2x the image size
#
# Writes outdir/background.png (1x, 72 dpi), background@2x.png (2x, 144 dpi) and
# background.tiff (both, for tools that want one file). Size comes from dmg.json:
# image = window width x (visible height + title bar). See references/build-tools.md
# for which of the three your build tool wants. SVG rasterisers are tried in order of
# fidelity: rsvg-convert, cairosvg, ImageMagick (weakest — inspect the output).
#
# Author at the SAME aspect as the image or the raster is stretched. For a raster
# source, generate it wider than the window (16:9) and crop to the image aspect first.

set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
eval "$(python3 "$HERE/geometry.py" --shell)"

SRC="${1:?usage: $0 art.svg|art.png [outdir]}"
OUT="${2:-build}"
[ -f "$SRC" ] || { echo "no such file: $SRC" >&2; exit 1; }
mkdir -p "$OUT"

raster() { # raster <width> <height> <out.png>
  case "$SRC" in
    *.svg)
      if command -v rsvg-convert >/dev/null; then rsvg-convert -w "$1" -h "$2" -f png -o "$3" "$SRC"; VIA=rsvg-convert
      elif python3 -c "import cairosvg" 2>/dev/null; then
        python3 -c "import cairosvg,sys; cairosvg.svg2png(url=sys.argv[1], write_to=sys.argv[2], output_width=int(sys.argv[3]), output_height=int(sys.argv[4]))" "$SRC" "$3" "$1" "$2"; VIA=cairosvg
      elif command -v magick >/dev/null; then magick -background none -density 288 "$SRC" -resize "${1}x${2}!" -depth 8 "$3"; VIA="ImageMagick (weakest SVG support — inspect the result)"
      else echo "no SVG rasteriser. brew install librsvg  (or: pip3 install cairosvg)" >&2; exit 1; fi ;;
    *) # -s format png matters: sips otherwise keeps the source format under a .png name.
      sips -s format png -z "$2" "$1" "$SRC" --out "$3" >/dev/null 2>&1 || sips -s format png -z "$2" "$1" "$SRC" --out "$3" >/dev/null
      VIA=sips ;;
  esac
}

raster "$IMG_W" "$IMG_H" "$OUT/background.png"
raster "$((IMG_W * 2))" "$((IMG_H * 2))" "$OUT/background@2x.png"
sips -s dpiWidth 72 -s dpiHeight 72 "$OUT/background.png" >/dev/null 2>&1 || true
sips -s dpiWidth 144 -s dpiHeight 144 "$OUT/background@2x.png" >/dev/null 2>&1 || true
tiffutil -cathidpicheck "$OUT/background.png" "$OUT/background@2x.png" -out "$OUT/background.tiff"

echo "wrote $OUT/background.png (${IMG_W}x${IMG_H}), background@2x.png, background.tiff  via $VIA"
file "$OUT/background.png" "$OUT/background@2x.png" | cut -c1-110
echo "Next: python3 $HERE/check_background.py $OUT/background.png"
