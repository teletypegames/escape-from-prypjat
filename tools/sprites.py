#!/usr/bin/env python3
"""The characters of data/sprites.txt: parsing, the C64 sprite bytes of
every frame (upper and lower multicolor sprite, hires skin layer) and an
enlarged preview sheet (shots/sprites.png).

Usage: python3 tools/sprites.py   (writes the sheet; tools/paint.py imports it)
"""
import os

from PIL import Image

import c64img as c64

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLACK, PINK, DGREY, LGREY, BLUE, BROWN, LBLUE, GREY = 0, 10, 11, 15, 6, 9, 14, 12
SPR_MC1, SPR_MC2, SKIN = BLACK, LGREY, PINK
UPPER_ROWS = 21
COLOURS = {"hero": (BLUE, LBLUE), "driver": (BROWN, DGREY)}
MC_CODE = {"k": 1, "e": 1, "f": 1, "b": 2, "w": 3}


def parse():
    """Returns {(character, frame): 32 rows of 12 keys}, in file order."""
    frames, current = {}, None
    with open(os.path.join(ROOT, "data", "sprites.txt"), encoding="utf-8") as handle:
        for line in handle:
            line = line.rstrip("\n")
            if line.startswith("@frame"):
                _, who, name = line.split()
                current = frames.setdefault((who, name), [])
            elif current is not None and line and not line.startswith(";"):
                if len(line) != 12:
                    raise SystemExit(f"sprites.txt: {line!r} is not 12 wide")
                current.append(line)
    for key, rows in frames.items():
        if len(rows) != 32:
            raise SystemExit(f"sprites.txt: {key} has {len(rows)} rows, not 32")
    return frames


SHADOW_ROWS = 2


def outlined(rows):
    """Adds a black outline: every empty pixel beside the figure (left,
    right, above, below) turns black."""
    grid = [list(r) for r in rows]
    h, w = len(grid), len(grid[0])
    out = [list(r) for r in rows]
    for y in range(h):
        for x in range(w):
            if grid[y][x] != ".":
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and grid[ny][nx] != ".":
                    out[y][x] = "k"
                    break
    return ["".join(r) for r in out]


def shadow(rows):
    """Two rows of ground shadow under the feet (below row 31)."""
    feet = [x for x, ch in enumerate(rows[-1]) if ch != "."]
    if not feet:
        return ["." * 12] * SHADOW_ROWS
    x0, x1 = max(0, min(feet) - 1), min(11, max(feet) + 1)
    first = "".join("k" if x0 <= x <= x1 else "." for x in range(12))
    second = "".join("k" if x0 + 2 <= x <= x1 - 2 else "." for x in range(12))
    return [first, second]


def skin_bits(rows):
    """The hires skin layer: 24 pixels a row."""
    out = []
    for row in rows:
        bits = []
        for ch in row:
            bits += {"s": [1, 1], "e": [1, 0], "f": [0, 1]}.get(ch, [0, 0])
        out.append(bits)
    return out


def mc_bytes(rows):
    out = []
    for row in rows:
        value = 0
        for ch in row:
            value = (value << 2) | MC_CODE.get(ch, 0)
        out += [(value >> 16) & 255, (value >> 8) & 255, value & 255]
    return out + [0] * (63 - len(out)) + [0]


def hires_bytes(bits_rows):
    out = []
    for bits in bits_rows:
        value = 0
        for b in bits:
            value = (value << 1) | b
        out += [(value >> 16) & 255, (value >> 8) & 255, value & 255]
    return out + [0] * (63 - len(out)) + [0]


def blocks(rows, flip):
    """(upper, lower, skin) sprite bytes of a frame: outlined, with its
    ground shadow in the lower sprite's spare rows."""
    if flip:
        rows = [r[::-1].translate(str.maketrans("ef", "fe")) for r in rows]
    rows = outlined(rows)
    upper, lower = rows[:UPPER_ROWS], rows[UPPER_ROWS:] + shadow(rows)
    return mc_bytes(upper), mc_bytes(lower), hires_bytes(skin_bits(upper))


def render(rows, who, flip=False):
    """24x34 palette pixels (None = transparent) as the VIC-II shows them,
    outline and ground shadow included."""
    if flip:
        rows = [r[::-1].translate(str.maketrans("ef", "fe")) for r in rows]
    rows = outlined(rows) + shadow(outlined(rows))
    top, bottom = COLOURS[who]
    out = [[None] * 24 for _ in range(len(rows))]
    for y, row in enumerate(rows):
        own = top if y < UPPER_ROWS else bottom
        for x, ch in enumerate(row):
            colour = {"k": SPR_MC1, "e": SPR_MC1, "f": SPR_MC1, "b": own, "w": SPR_MC2}.get(ch)
            out[y][x * 2] = out[y][x * 2 + 1] = colour
    for y, bits in enumerate(skin_bits(rows[:UPPER_ROWS])):
        for x, b in enumerate(bits):
            if b:
                out[y][x] = SKIN
    return out


def sheet(frames, path, scale=6):
    keys = list(frames)
    img = Image.new("RGB", ((26 * len(keys) + 2) * scale, 36 * scale), c64.PALETTE[GREY])
    px = img.load()
    for n, key in enumerate(keys):
        grid = render(frames[key], key[0])
        for y in range(len(grid)):
            for x in range(24):
                if grid[y][x] is not None:
                    for dy in range(scale):
                        for dx in range(scale):
                            px[(2 + n * 26 + x) * scale + dx, (2 + y) * scale + dy] = c64.PALETTE[grid[y][x]]
    img.save(path)


if __name__ == "__main__":
    sheet(parse(), os.path.join(ROOT, "shots", "sprites.png"))
