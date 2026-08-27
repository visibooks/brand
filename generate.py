#!/usr/bin/env python3
"""Generate every VisiBooks raster asset from the canonical mark geometry.

Usage: python3 generate.py <visi-root>   (needs Pillow)
Writes into visibooks/{native,site,app,aur} under the given root.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

# Canonical geometry on a 100x117 box (see mark.svg)
MARK = [
    [(25, 0), (50.5, 0), (50.5, 117), (0, 117), (0, 29)],
    [(55.5, 0), (100, 0), (100, 91), (71, 117), (55.5, 117)],
]
# Optical small-size variant (<= 32px targets)
MARK_SMALL = [
    [(27, 0), (48, 0), (48, 117), (0, 117), (0, 31)],
    [(57, 0), (100, 0), (100, 88), (69, 117), (57, 117)],
]
SS = 4  # supersampling factor


def draw_mark(draw, polys, ox, oy, scale, fill):
    for poly in polys:
        draw.polygon([(ox + x * scale, oy + y * scale) for x, y in poly], fill=fill)


def mark_png(size, polys=MARK, fill=(0, 0, 0, 255)):
    """Bare mark on transparent, fit to a size x size box."""
    s = size * SS
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    scale = s / 117
    ox = (s - 100 * scale) / 2
    draw_mark(d, polys, ox, 0, scale, fill)
    return img.resize((size, size), Image.LANCZOS)


def tile_png(size, radius_frac=0.18, margin_frac=0.0, mark_frac=0.54):
    """Rounded-square tile with the mark knocked out.

    margin_frac > 0 insets the tile on a transparent canvas (macOS grid).
    """
    s = size * SS
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = s * margin_frac
    tile = s - 2 * m
    d.rounded_rectangle([m, m, s - m - 1, s - m - 1], radius=tile * radius_frac,
                        fill=(0, 0, 0, 255))
    polys = MARK_SMALL if size <= 32 else MARK
    mw = tile * mark_frac
    scale = mw / 100
    mh = 117 * scale
    draw_mark(d, polys, (s - mw) / 2, (s - mh) / 2, scale, (255, 255, 255, 255))
    return img.resize((size, size), Image.LANCZOS)


def main(root):
    root = Path(root)
    native = root / "visibooks/native/assets"
    site = root / "visibooks/site/public"
    app = root / "visibooks/app/public"
    aur = root / "visibooks/aur/visibooks-bin"

    # macOS iconset — Apple grid: tile occupies ~80.5% of canvas,
    # Apple's squircle radius ratio (~22.4% of tile) so it sits naturally
    # in the Dock next to system icons.
    iconset = native / "AppIcon.iconset"
    iconset.mkdir(parents=True, exist_ok=True)
    for pt in (16, 32, 128, 256, 512):
        for mult, suffix in ((1, ""), (2, "@2x")):
            px = pt * mult
            tile_png(px, radius_frac=0.2237, margin_frac=0.0975).save(
                iconset / f"icon_{pt}x{pt}{suffix}.png")
    print("wrote", iconset)

    # Windows ICO — full-bleed tiles, per-size frames for crispness
    frames = [tile_png(sz) for sz in (256, 128, 64, 48, 32, 24, 16)]
    frames[0].save(native / "visibooks.ico", format="ICO",
                   append_images=frames[1:],
                   sizes=[(f.width, f.height) for f in frames])
    print("wrote", native / "visibooks.ico")

    # Plain tiles
    tile_png(200).save(native / "icon-200.png")
    tile_png(512).save(native / "icon-512.png")
    tile_png(200).save(site / "icon-200.png")
    tile_png(512).save(site / "logo-512.png")
    print("wrote site/native tiles")

    # AUR hicolor icon
    tile_png(256).save(aur / "visibooks.png")
    print("wrote", aur / "visibooks.png")

    # Favicon SVG (bare mark, adapts to dark tabs) for site + web app
    favicon = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="-9 0 118 117">
  <style>path{fill:#000}@media(prefers-color-scheme:dark){path{fill:#fff}}</style>
  <path d="M27 0 L48 0 L48 117 L0 117 L0 31 Z"/>
  <path d="M57 0 L100 0 L100 88 L69 117 L57 117 Z"/>
</svg>
"""
    (site / "favicon.svg").write_text(favicon)
    (app / "favicon.svg").write_text(favicon)
    print("wrote favicons")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
