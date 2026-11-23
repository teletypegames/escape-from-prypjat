#!/usr/bin/env python3
"""C64 multicolor screen model for mockups: paint at 160x200 (multicolor
pixels, palette indices), then fit every 4x8 cell to what the VIC-II can
show and render a VICE-like preview.

The model of one screen:
  * every character row has its own background, MC1 and MC2 (a raster split
    changes $d021-$d023 at the start of the row),
  * every cell adds one colour of its own, 0-7 (colour RAM in multicolor),
  * sprites are drawn on top: multicolor ones share SPR_MC1/SPR_MC2 and add
    one colour each, hires ones have one colour.

Imported by tools/mockup.py; not part of the build.
"""
from PIL import Image

PALETTE = [  # colodore
    (0x00, 0x00, 0x00), (0xff, 0xff, 0xff), (0x96, 0x28, 0x2e), (0x5b, 0xd6, 0xce),
    (0x9f, 0x2d, 0xad), (0x41, 0xb9, 0x36), (0x27, 0x24, 0xc4), (0xef, 0xf3, 0x47),
    (0x9f, 0x48, 0x15), (0x5e, 0x35, 0x00), (0xda, 0x5f, 0x66), (0x47, 0x47, 0x47),
    (0x78, 0x78, 0x78), (0x91, 0xff, 0x84), (0x68, 0x64, 0xff), (0xae, 0xae, 0xae),
]
W, H = 160, 200


def dist(a, b):
    pa, pb = PALETTE[a], PALETTE[b]
    return (pa[0] - pb[0]) ** 2 * 3 + (pa[1] - pb[1]) ** 2 * 4 + (pa[2] - pb[2]) ** 2 * 2


def new_canvas(colour=0):
    img = Image.new("P", (W, H), colour)
    flat = [c for rgb in PALETTE for c in rgb]
    img.putpalette(flat + [0] * (768 - len(flat)))
    return img


def fit(img, rows):
    """rows: 25 tuples (bg, mc1, mc2). Returns (fitted image, cells, stats)."""
    out = img.copy()
    px = img.load()
    po = out.load()
    cells = {}
    errors = 0
    for cy in range(25):
        shared = rows[cy]
        for cx in range(40):
            pixels = [px[cx * 4 + x, cy * 8 + y] for y in range(8) for x in range(4)]
            best = None
            for own in range(8):
                allowed = list(shared) + [own]
                cost = 0
                mapped = []
                for p in pixels:
                    choice = min(allowed, key=lambda c: dist(p, c))
                    cost += dist(p, choice)
                    mapped.append(allowed.index(choice))
                if best is None or cost < best[0]:
                    best = (cost, own, mapped, allowed)
            cost, own, mapped, allowed = best
            errors += sum(1 for p, m in zip(pixels, mapped) if allowed[m] != p)
            for i, m in enumerate(mapped):
                po[cx * 4 + i % 4, cy * 8 + i // 4] = allowed[m]
            cells[(cx, cy)] = (tuple(mapped), own)
    patterns = {pattern for pattern, _ in cells.values()}
    return out, cells, {"chars": len(patterns), "changed_pixels": errors}


def sprite_layer(width, height):
    return [[None] * width for _ in range(height)]


def preview(fitted, sprites, border, path, hud=None):
    """sprites: list of (x_hires, y, rows of palette index or None, multicolor)."""
    big = Image.new("RGB", (384, 272), PALETTE[border])
    src = fitted.load()
    screen = Image.new("RGB", (320, 200))
    sp = screen.load()
    for y in range(H):
        for x in range(W):
            rgb = PALETTE[src[x, y]]
            sp[x * 2, y] = rgb
            sp[x * 2 + 1, y] = rgb
    for x0, y0, rows, multicolor in sprites:
        step = 2 if multicolor else 1
        for y, row in enumerate(rows):
            for x, colour in enumerate(row):
                if colour is None:
                    continue
                for dx in range(step):
                    X, Y = x0 + x * step + dx, y0 + y
                    if 0 <= X < 320 and 0 <= Y < 200:
                        sp[X, Y] = PALETTE[colour]
    if hud:
        hud(sp)
    big.paste(screen, (32, 36))
    big = big.resize((768, 544), Image.NEAREST)
    big.save(path)
