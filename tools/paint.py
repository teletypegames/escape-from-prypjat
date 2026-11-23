#!/usr/bin/env python3
"""Paints every screen of Escape from Prypjat and turns the paintings into
C64 data: a multicolor charset an area, the char map of every screen, the
row colours (raster splits) of every area, and the multicolor sprites.

  data/screens.txt (collision layer, props, actors) -> paintings
  paintings -> fitted to the VIC-II (tools/c64img.py) -> charset per area,
  reduced to CHAR_LIMIT patterns by merging the rarest into their nearest
  -> gen_gfx.asm, previews in shots/paint_<screen>.png

Usage: python3 tools/paint.py [--quiet]
Needs Pillow and numpy (local tool; the generated asm is committed).
"""
import math
import os
import random
import sys

import numpy as np
from PIL import ImageDraw

import c64img as c64
import mkdata
import sprites
from mockup import (BLACK, WHITE, RED, PURPLE, GREEN, BLUE, YELLOW, ORANGE, BROWN, PINK,
                    DGREY, GREY, LGREY, gradient, hud_text)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPLIT_ROW = 13
HALVES = {"top": (2, SPLIT_ROW - 1), "bottom": (SPLIT_ROW, 23)}
LIMITS = {"top": 190, "bottom": 250}
IMPORTANT = []
IMPORTANT_WEIGHT = 80
CHAR0 = 64
PLAY_TOP = 16


def texture(d, box, variants, rnd, keep=None):
    """Fills box (cell aligned) cell by cell with one of variants (4x8 lists
    of palette indices, None = leave the pixel)."""
    x0, y0, x1, y1 = box
    for cy in range(y0, y1 + 1, 8):
        for cx in range(x0, x1 + 1, 4):
            v = rnd.choice(variants)
            for y in range(8):
                for x in range(4):
                    c = v[y][x]
                    if c is not None and cx + x <= x1 and cy + y <= y1:
                        d.point((cx + x, cy + y), c)


def make_variants(rnd, count, fn):
    out = []
    for _ in range(count):
        out.append([[fn(x, y, rnd) for x in range(4)] for y in range(8)])
    return out


NONE = 255
DARKER = {WHITE: LGREY, LGREY: GREY, GREY: DGREY, DGREY: BLACK, BLACK: BLACK, GREEN: DGREY,
          RED: BROWN, BROWN: BLACK, YELLOW: ORANGE, ORANGE: RED, PINK: RED, PURPLE: BLUE,
          BLUE: BLACK, 3: BLUE, 13: GREEN, 14: BLUE}


def layer():
    """A transparent drawing layer for one object (NONE = nothing)."""
    lay = c64.new_canvas(BLACK)
    lay.paste(NONE, (0, 0, c64.W, c64.H))
    return lay, ImageDraw.Draw(lay)


def bbox_of(lay):
    lp = lay.load()
    xs = [x for y in range(c64.H) for x in range(c64.W) if lp[x, y] != NONE]
    ys = [y for y in range(c64.H) for x in range(c64.W) if lp[x, y] != NONE]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def composite(base, lay, shadow=(0, 0), length=1, outline=True, floor=0, ground=None):
    """Puts the object of lay onto base: first its shadow (the object's
    shape moved by shadow, length steps, darkening what is below y floor),
    then the object, then a black outline around it. ground (y0, y1, x0,
    x1) adds a contact shadow band on the ground under the object."""
    bp, lp = base.load(), lay.load()
    mask = {(x, y) for y in range(c64.H) for x in range(c64.W) if lp[x, y] != NONE}
    if not mask:
        return
    shaded = set()
    dx, dy = shadow
    if dx or dy:
        for x, y in mask:
            for k in range(1, length + 1):
                sx, sy = x + dx * k, y + dy * k
                if 0 <= sx < c64.W and 0 <= sy < c64.H and sy >= floor and (sx, sy) not in mask:
                    shaded.add((sx, sy))
    if ground:
        y0, y1, x0, x1 = ground
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if 0 <= x < c64.W and (x, y) not in mask:
                    shaded.add((x, y))
    for x, y in shaded:
        bp[x, y] = DARKER.get(bp[x, y], BLACK)
    for x, y in mask:
        bp[x, y] = lp[x, y]
    if outline:
        for x, y in mask:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < c64.W and 0 <= ny < c64.H and (nx, ny) not in mask:
                    bp[nx, ny] = BLACK


def tile_xy(col, row):
    return col * 8, PLAY_TOP + row * 16


def at(scr, col, row):
    if 0 <= row < 11 and 0 <= col < 20:
        return scr["rows"][row][col]
    return None


# ---------------------------------------------------------------- street
STREET_SKY = [BLACK, BLACK, BLUE, BLUE, PURPLE, PURPLE, RED, RED, ORANGE, ORANGE, ORANGE]
STREET_ROWS = ([(BLACK, DGREY, GREY)] * 2 + [(bg, GREY, DGREY) for bg in STREET_SKY]
               + [(BLACK, GREY, DGREY)] * 9 + [(DGREY, BLACK, LGREY)] * 2 + [(BLACK, DGREY, GREY)])


def street_sky(d):
    for i, bg in enumerate(STREET_SKY):
        nxt = STREET_SKY[i + 1] if i + 1 < len(STREET_SKY) else YELLOW
        y0 = PLAY_TOP + i * 8
        d.rectangle((0, y0, 159, y0 + 7), bg)
        if nxt != bg:
            partner = nxt if nxt < 8 else YELLOW
            gradient(d, 0, 159, y0 + 2, y0 + 7, bg, partner)


def street_skyline(d, rnd):
    x = 0
    while x < 160:
        w = rnd.choice((8, 8, 12))
        top = rnd.choice((64, 68, 72, 76, 80, 84))
        d.rectangle((x, top, x + w - 1, 104), DGREY)
        d.line((x + w - 1, top, x + w - 1, 104), BLACK)
        for wy in range(top + 4, 104, 4):
            for wx in range(x + 1, x + w - 2, 2):
                d.point((wx, wy), BLACK)
        if rnd.random() < 0.3:
            d.line((x + 2, top - 4, x + 2, top - 1), DGREY)
        x += w + rnd.choice((4, 4, 8))


def street_wheel(d, cx):
    cy, ry, rx = 66, 30, 15
    for a in range(0, 360, 3):
        r = math.radians(a)
        d.point((round(cx + rx * math.cos(r)), round(cy + ry * math.sin(r))), BLACK)
    for a in range(0, 360, 30):
        r = math.radians(a)
        gx, gy = round(cx + rx * math.cos(r)), round(cy + ry * math.sin(r))
        d.line((cx, cy, gx, gy), BLACK)
        d.rectangle((gx - 1, gy + 1, gx + 1, gy + 4), BLACK)
    for dx in (-9, -10, 9, 10):
        d.line((cx, cy, cx + dx, 104), BLACK)


def street_woods(d, rnd):
    d.rectangle((0, 104, 159, 159), BLACK)
    leaf = make_variants(rnd, 6, lambda x, y, r: (GREEN if r.random() < 0.45 else DGREY if r.random() < 0.3 else BLACK))
    dark = make_variants(rnd, 4, lambda x, y, r: (DGREY if r.random() < 0.15 else BLACK))
    for cx in range(0, 160, 4):
        crown = 104 + (int(8 * math.sin(cx / 9.0) + 6 * math.sin(cx / 4.3)) // 8) * 8 + 8
        texture(d, (cx, crown, cx + 3, crown + 7), leaf, rnd)
        texture(d, (cx, crown + 8, cx + 3, 151), dark, rnd)
    for tx in range(5, 160, 24):
        d.line((tx, 128, tx, 159), WHITE)
        for y in range(130, 160, 8):
            d.point((tx, y), BLACK)


def street_verge_and_road(d, rnd):
    weeds = make_variants(rnd, 6, lambda x, y, r: (GREEN if r.random() < 0.5 + y * 0.04 else DGREY if r.random() < 0.5 else BLACK))
    tops = make_variants(rnd, 4, lambda x, y, r: (None if y < r.randint(2, 7) else GREEN if r.random() < 0.6 else BLACK))
    texture(d, (0, 152, 159, 159), tops, rnd)
    texture(d, (0, 160, 159, 175), weeds, rnd)
    asphalt = make_variants(rnd, 4, lambda x, y, r: (LGREY if r.random() < 0.08 else BLACK if r.random() < 0.1 else DGREY))
    d.rectangle((0, 176, 159, 177), LGREY)
    d.rectangle((0, 178, 159, 178), BLACK)
    texture(d, (0, 179, 159, 191), asphalt, rnd)
    for x in range(8, 160, 24):
        d.rectangle((x, 186, x + 11, 187), YELLOW)


def street_window(d, x, y, kind, balcony):
    d.rectangle((x + 2, y + 3, x + 7, y + 10), BLACK)
    d.line((x + 2, y + 3, x + 7, y + 3), DGREY)
    if kind == 1:
        d.rectangle((x + 2, y + 4, x + 3, y + 10), RED)
        d.point((x + 4, y + 4), RED)
    elif kind == 2:
        d.line((x + 3, y + 4, x + 6, y + 9), DGREY)
        d.point((x + 6, y + 4), WHITE)
    elif kind == 3:
        d.point((x + 3, y + 5), PURPLE)
        d.point((x + 4, y + 5), PURPLE)
    if balcony:
        d.rectangle((x, y + 11, x + 11, y + 12), LGREY)
        d.rectangle((x, y + 13, x + 11, y + 13), BLACK)
        for rx in range(x, x + 12, 2):
            d.line((rx, y + 7, rx, y + 10), DGREY)
        d.line((x, y + 7, x + 11, y + 7), DGREY)


def street_building(d, scr, rnd):
    cells = [(c, r) for r in range(11) for c in range(20) if at(scr, c, r) in "BoAD"]
    if not cells:
        return
    left = min(c for c, _ in cells) * 8
    right = (max(c for c, _ in cells) + 1) * 8 - 1
    top = PLAY_TOP + min(r for _, r in cells) * 16
    bottom = 175
    depth = 12 if right + 12 < 160 else 0
    if depth:
        d.polygon(((right, top), (right + depth, top + 8), (right + depth, bottom), (right, bottom)), DGREY)
        for sy in range(top + 16, bottom - 8, 16):
            d.rectangle((right + 4, sy, right + 6, sy + 7), BLACK)
            d.rectangle((right + 8, sy + 2, right + 10, sy + 9), BLACK)
    d.rectangle((left, top, right, bottom), GREY)
    d.rectangle((left, top, right, top + 1), LGREY)
    d.rectangle((left, top + 2, right, top + 2), DGREY)
    door_cols = [c for c, r in cells if at(scr, c, r) == "D"]
    for fy in range(top + 8, bottom - 7, 16):
        d.line((left, fy, right, fy), DGREY)
        last = fy + 16 > bottom - 7
        for bx in range(left, right - 10, 12):
            if last and any(bx - 8 <= c * 8 <= bx + 12 for c in door_cols):
                continue
            street_window(d, bx, fy, rnd.randrange(4), not last and (bx // 12) % 2 == 1)
    if depth:
        d.rectangle((right - 1, top, right, bottom), LGREY)
    for c in door_cols:
        ex = c * 8
        d.rectangle((ex - 4, 152, ex + 11, 153), LGREY)
        d.rectangle((ex - 4, 154, ex + 11, 154), BLACK)
        d.rectangle((ex, 156, ex + 7, 175), BLACK)
        d.rectangle((ex + 1, 156, ex + 3, 175), RED)
        d.point((ex + 3, 166), YELLOW)
        d.rectangle((ex - 4, 174, ex + 11, 175), LGREY)
    ivy = make_variants(rnd, 4, lambda x, y, r: (GREEN if r.random() < 0.5 else BLACK if r.random() < 0.3 else None))
    for cy in range(128, 176, 8):
        width = (cy - 120) // 8 * 4
        texture(d, (left, cy, left + width - 1, cy + 7), ivy, rnd)


def street_slab(d, x, y, rnd):
    d.rectangle((x, y, x + 7, y + 1), LGREY if y >= 176 else GREY)
    d.rectangle((x, y + 2, x + 7, y + 4), DGREY)
    d.rectangle((x, y + 5, x + 7, y + 5), BLACK)
    if rnd.random() < 0.4:
        d.line((x + rnd.randint(1, 6), y + 5, x + rnd.randint(1, 6), y + 8), DGREY)


def paint_zsuk(d, x, rnd):
    """The Zsuk van, side view, front to the left: 42x40 multicolor pixels,
    standing on the road at y 176."""
    top, ground = 138, 175
    body = [(x + 4, top + 4), (x + 8, top), (x + 41, top), (x + 41, ground - 6), (x, ground - 6), (x, top + 14), (x + 2, top + 8)]
    d.polygon(body, GREEN)
    d.rectangle((x + 10, top - 3, x + 39, top - 1), BLACK)                 # roof rack
    for rx in range(x + 11, x + 40, 5):
        d.line((rx, top - 3, rx, top), BLACK)
    d.rectangle((x + 12, top - 6, x + 26, top - 4), BROWN)                 # a tied-down suitcase
    d.line((x + 41, top, x + 41, ground - 6), BLACK)
    d.line((x + 8, top, x + 40, top), GREY)                                # roof highlight
    d.polygon(((x + 3, top + 6), (x + 7, top + 2), (x + 12, top + 2), (x + 12, top + 12), (x + 2, top + 12)), BLACK)
    d.polygon(((x + 4, top + 6), (x + 7, top + 3), (x + 11, top + 3), (x + 11, top + 11), (x + 3, top + 11)), GREY)
    d.line((x + 5, top + 9, x + 9, top + 4), DGREY)                         # reflections
    d.line((x + 7, top + 10, x + 10, top + 6), DGREY)
    d.rectangle((x + 14, top + 2, x + 21, top + 11), BLACK)                # door window
    d.rectangle((x + 15, top + 3, x + 20, top + 10), GREY)
    d.line((x + 16, top + 9, x + 19, top + 4), DGREY)
    for wx in (x + 25, x + 33):                                            # rear side windows
        d.rectangle((wx, top + 2, wx + 6, top + 9), BLACK)
        d.rectangle((wx + 1, top + 3, wx + 5, top + 8), DGREY)
    d.line((x + 23, top + 1, x + 23, ground - 8), BLACK)                   # door seams
    d.line((x + 13, top + 1, x + 13, ground - 8), BLACK)
    d.rectangle((x + 20, top + 15, x + 22, top + 15), GREY)                # handle
    d.rectangle((x + 1, top + 16, x + 41, top + 17), GREY)                 # chrome strip
    d.rectangle((x + 1, top + 18, x + 41, top + 18), BLACK)
    d.rectangle((x, top + 20, x + 2, top + 22), YELLOW)                    # headlight
    d.rectangle((x - 1, ground - 7, x + 42, ground - 6), GREY)             # bumpers
    for _ in range(14):                                                    # rust and dirt
        rx, ry = rnd.randint(x + 2, x + 40), rnd.randint(top + 20, ground - 8)
        d.point((rx, ry), RED if rnd.random() < 0.5 else BLACK)
    for cx in (x + 9, x + 33):                                             # wheels
        for yy in range(ground - 12, ground + 1):
            for xx in range(cx - 7, cx + 8):
                dist = math.hypot((xx - cx) * 2, (yy - (ground - 6)) * 1.0)
                if dist < 13 and yy >= ground - 12:
                    d.point((xx, yy), BLACK)
                if dist < 7:
                    d.point((xx, yy), GREY)
                if dist < 3:
                    d.point((xx, yy), DGREY)
        d.arc((cx - 8, ground - 18, cx + 8, ground - 2), 180, 360, BLACK)


def street_props(base, scr, rnd):
    for prop in scr["props"]:
        lay, d = layer()
        name, x = prop[0], int(prop[1])
        if name == "wheel":
            street_wheel(d, x)
        if name in ("sign", "stele"):
            IMPORTANT.append((x - 10, 112, x + 70 if name == "stele" else x + 10, 160))
        if name == "sign":
            d.rectangle((x - 1, 118, x, 175), GREY)
            d.polygon(((x - 9, 132), (x + 9, 132), (x, 114)), YELLOW)
            d.polygon(((x - 7, 131), (x + 7, 131), (x, 117)), BLACK)
            d.polygon(((x - 5, 130), (x + 5, 130), (x, 120)), YELLOW)
            d.rectangle((x - 1, 125, x + 1, 127), BLACK)
        elif name == "stele":
            d.rectangle((x, 122, x + 66, 146), DGREY)
            d.rectangle((x, 122, x + 66, 123), GREY)
            d.rectangle((x, 145, x + 66, 146), BLACK)
            d.rectangle((x + 4, 146, x + 7, 159), DGREY)
            d.rectangle((x + 59, 146, x + 62, 159), DGREY)
            glyphs = {"P": ["####", "#..#", "#..#", "#..#", "#..#", "#..#"],
                      "R": ["###.", "#..#", "#..#", "###.", "#...", "#..."],
                      "I": ["#..#", "#..#", "#.##", "##.#", "#..#", "#..#"],
                      "Ya": [".###", "#..#", "#..#", ".###", ".#.#", "#..#"],
                      "T": ["####", ".##.", ".##.", ".##.", ".##.", ".##."],
                      "Sg": ["#...", "#...", "###.", "#..#", "#..#", "###."]}
            gx = x + 12
            for g in ("P", "R", "I", "P", "Ya", "T", "Sg"):
                for gy, line in enumerate(glyphs[g]):
                    for i, ch in enumerate(line):
                        if ch == "#":
                            d.rectangle((gx + i, 127 + gy * 2, gx + i, 128 + gy * 2), WHITE)
                gx += 7
        elif name == "fence":
            x1 = int(prop[2])
            for fx in range(x, x1, 6):
                d.line((fx, 150, fx, 172), DGREY)
            d.line((x, 154, x + (x1 - x) * 2 // 3, 156), DGREY)
        elif name == "lamp":
            d.rectangle((x, 120, x + 1, 175), DGREY)
            d.line((x + 1, 120, x + 8, 116), DGREY)
            d.rectangle((x + 7, 116, x + 11, 117), GREY)
        elif name == "zsuk":
            paint_zsuk(d, x, rnd)
            IMPORTANT.append((x, 136, x + 42, 176))
        elif name == "swing":
            for px in (x, x + 16):
                d.line((px, 176, px + 6, 150), RED)
                d.line((px + 12, 176, px + 6, 150), RED)
            d.line((x + 6, 150, x + 22, 150), RED)
            d.line((x + 12, 151, x + 12, 166), DGREY)
            d.line((x + 16, 151, x + 16, 166), DGREY)
            d.rectangle((x + 11, 166, x + 17, 167), GREY)
        if name == "wheel":
            composite(base, lay, outline=False)
        else:
            bbox = bbox_of(lay)
            ground = None
            if bbox and bbox[3] >= 170:
                ground = (176, 178, bbox[0] + 1, bbox[2] + 6)
            composite(base, lay, shadow=(1, 1), length=3, floor=104, ground=ground)


def paint_street(d, scr, rnd, base):
    street_sky(d)
    street_skyline(d, rnd)
    street_woods(d, rnd)
    street_verge_and_road(d, rnd)
    street_props(base, scr, rnd)
    lay, ld = layer()
    street_building(ld, scr, rnd)
    bbox = bbox_of(lay)
    composite(base, lay, shadow=(1, 1), length=2, floor=104,
              ground=(176, 179, bbox[0], bbox[2] + 8) if bbox else None)
    for r in range(11):
        for c in range(20):
            if at(scr, c, r) == "=":
                lay, ld = layer()
                street_slab(ld, *tile_xy(c, r), rnd)
                composite(base, lay, shadow=(0, 1), length=4)


# ---------------------------------------------------------------- panel house
PANEL_ROWS = [(BLACK, DGREY, GREY)] * 2 + [(GREY, DGREY, BROWN)] * 22 + [(BLACK, DGREY, GREY)]
SPRAY = {
    "c": ["#..#.", "#..#.", "#..#.", "#..#.", "#####", "....#"],
    "o": [".##.", "#..#", "#..#", "#..#", "#..#", ".##."],
    "j": ["#..#", "#..#", "#.##", "##.#", "#..#", "#..#"],
    "z": ["#.#.#", "#.#.#", ".###.", ".###.", "#.#.#", "#.#.#"],
    "i": ["#..#", "#..#", "#.##", "##.#", "#..#", "#..#"],
    "w": ["###.", "#..#", "###.", "#..#", "#..#", "###."],
    "v": ["#..#", "#..#", "#..#", "#..#", ".##.", ".##."],
    "s": ["###.", "...#", ".##.", "...#", "...#", "###."],
    "n": ["#..#", "#..#", "####", "#..#", "#..#", "#..#"],
    "a": [".##.", "#..#", "#..#", "####", "#..#", "#..#"],
    "l": ["#...", "#...", "#...", "#...", "#...", "####"],
    "e": ["####", "#...", "###.", "#...", "#...", "####"],
    "x": ["#..#", "#..#", ".##.", ".##.", "#..#", "#..#"],
    " ": ["..", "..", "..", "..", "..", ".."],
}
SPRAY_COLOURS = {"coj ziw": WHITE, "zona": RED, "love": RED, "xxx": BLUE}


def brick_variants(rnd):
    """Unplastered brick: brown bricks lit red on top, dark grey mortar,
    two courses a char row, half a brick offset."""
    out = []
    for kind in range(5):
        cell = []
        for y in range(8):
            row = []
            course = y // 4
            for x in range(4):
                if y % 4 == 3 or (x + course * 2) % 4 == 3:
                    c = DGREY
                elif y % 4 == 0 and kind != 3:
                    c = RED
                elif kind == 2 and rnd.random() < 0.3:
                    c = DGREY
                elif kind == 4 and course == 1:
                    c = DGREY
                else:
                    c = BROWN
                row.append(c)
            cell.append(row)
        out.append(cell)
    return out


def concrete_variants(rnd):
    return make_variants(rnd, 5, lambda x, y, r: (DGREY if r.random() < 0.15 else GREY))


def panel_wall(d, rnd):
    bricks = brick_variants(rnd)
    weights = [bricks[0]] * 6 + bricks[1:]
    texture(d, (0, PLAY_TOP, 159, 191), weights, rnd)


def spray(d, x, y, text, colour):
    gx = x
    for ch in text:
        glyph = SPRAY.get(ch, SPRAY[" "])
        for gy, line in enumerate(glyph):
            for i, c in enumerate(line):
                if c == "#":
                    d.rectangle((gx + i, y + gy * 2, gx + i, y + gy * 2 + 1), colour)
                    if gy == len(glyph) - 1 and (gx + i) % 3 == 0:
                        d.line((gx + i, y + gy * 2 + 2, gx + i, y + gy * 2 + 4), colour)
        gx += len(glyph[0]) + 1
    return gx


def concrete_patch(d, box, rnd):
    x0, y0, x1, y1 = box
    x0, y0 = x0 - x0 % 4, y0 - y0 % 8
    x1, y1 = x1 - x1 % 4 + 3, y1 - y1 % 8 + 7
    texture(d, (x0, y0, x1, y1), concrete_variants(rnd), rnd)
    d.rectangle((x0, y0, x1, y0), DGREY)
    d.rectangle((x0, y1, x1, y1), BLACK)
    for _ in range(3):
        sx, sy = rnd.randint(x0, x1), rnd.randint(y0, y1)
        for i in range(rnd.randint(3, 8)):
            d.point((sx + rnd.randint(-1, 1), sy + i), DGREY)


def stair_tile(d, x, y, rising_right):
    """Side view of one tile of a flight: four steps of 4 pixels, the
    concrete stringer 10 pixels under the slope, its soffit, and the
    railing with a wooden handrail 14 pixels above it."""
    for i in range(8):
        u = i * 2
        k = u // 4 if rising_right else (15 - u) // 4
        tread = y + 12 - 4 * k
        slope = y + 15 - u if rising_right else y + u
        soffit = slope + 10
        d.line((x + i, tread, x + i, soffit), GREY)
        d.point((x + i, tread), GREY)
        if (rising_right and u % 4 == 0) or (not rising_right and u % 4 == 2):
            d.line((x + i, tread, x + i, tread + 3), DGREY)
        d.point((x + i, soffit), DGREY)
        d.point((x + i, soffit + 1), BLACK)
        rail = slope - 14
        d.point((x + i, rail), BROWN)
        d.point((x + i, rail + 1), BROWN)
        if i % 3 == 0:
            d.line((x + i, rail + 2, x + i, tread - 1), DGREY)


def panel_tile(d, scr, c, r, rnd):
    key = at(scr, c, r)
    x, y = tile_xy(c, r)
    if key == "#":
        texture(d, (x, y, x + 7, y + 15), concrete_variants(rnd), rnd)
        d.line((x + 7, y, x + 7, y + 15), DGREY)
        if rnd.random() < 0.3:
            d.line((x + 1, y + rnd.randint(2, 10), x + 5, y + rnd.randint(4, 14)), BLUE if rnd.random() < 0.5 else BLACK)
    elif key == "=":
        d.rectangle((x, y, x + 7, y + 1), GREY)
        d.rectangle((x, y + 1, x + 7, y + 1), DGREY)
        d.rectangle((x, y + 2, x + 7, y + 6), GREY)
        d.rectangle((x, y + 7, x + 7, y + 7), DGREY)
        d.rectangle((x, y + 8, x + 7, y + 8), BLACK)
    elif key == "%":
        d.rectangle((x, y, x + 7, y + 1), DGREY)
        texture(d, (x, y + 2, x + 7, y + 15), concrete_variants(rnd), rnd)
    elif key in ("/", "\\"):
        stair_tile(d, x, y, key == "/")
    elif key == "A":
        d.rectangle((x - 1, y + 2, x + 8, y + 15), DGREY)
        d.rectangle((x, y + 4, x + 7, y + 15), BLACK)
        d.rectangle((x + 5, y + 6, x + 6, y + 15), YELLOW)
    elif key == "D":
        d.rectangle((x - 1, y, x - 1, y + 15), DGREY)
        d.rectangle((x + 8, y, x + 8, y + 15), DGREY)
        d.rectangle((x, y, x + 7, y + 15), BLACK)
        d.rectangle((x + 5, y, x + 6, y + 15), YELLOW)
        d.rectangle((x + 1, y + 2, x + 2, y + 15), DGREY)
    elif key in ("K", "L") and at(scr, c - 1, r) != key:
        top = key == "K"
        y0 = y + (4 if top else 0)
        d.rectangle((x - 1, y0 - 1, x + 16, y + 15), DGREY)
        d.rectangle((x, y0, x + 15, y + 15), BROWN)
        for qy in range(y0 + 1, y + 16, 4):
            for qx in range(x + 1 + (qy // 4) % 2 * 2, x + 15, 4):
                d.point((qx, qy), DGREY)
                if (qy // 4 + qx // 4) % 2 == 0:
                    d.point((qx + 1, qy + 2), YELLOW)
        d.line((x + 8, y0, x + 8, y + 15), DGREY)
        if top:
            d.rectangle((x + 6, y + 7, x + 9, y + 8), GREY)
            d.point((x + 7, y + 11), BLACK)
        else:
            d.rectangle((x + 12, y + 1, x + 13, y + 2), YELLOW)


def panel_props(d, scr, rnd):
    for prop in scr["props"]:
        name, x = prop[0], int(prop[1])
        if name == "graffiti":
            y, text = int(prop[2]), " ".join(prop[3:])
            width = sum(len(SPRAY.get(ch, SPRAY[" "])[0]) + 1 for ch in text)
            concrete_patch(d, (x - 4, y - 6, x + width + 3, y + 18), rnd)
            spray(d, x, y, text, SPRAY_COLOURS.get(text, WHITE))
            IMPORTANT.append((x - 2, y - 2, x + width, y + 16))
        elif name == "mailboxes":
            for i in range(1, 4):
                d.line((x + i, 168 + i, x + 24 + i, 168 + i), BLACK)
            d.rectangle((x, 144, x + 23, 167), DGREY)
            for my in range(146, 166, 5):
                for mx in range(x + 1, x + 23, 6):
                    d.rectangle((mx, my, mx + 4, my + 3), GREY)
                    d.line((mx + 1, my + 1, mx + 3, my + 1), BLACK)
                    if rnd.random() < 0.3:
                        d.rectangle((mx, my, mx + 4, my + 3), BLACK)
            IMPORTANT.append((x, 144, x + 23, 167))
        elif name == "bulb":
            d.line((x, PLAY_TOP, x, PLAY_TOP + 14), BLACK)
            d.rectangle((x - 1, PLAY_TOP + 15, x + 1, PLAY_TOP + 17), GREY)
            d.point((x, PLAY_TOP + 18), WHITE)


def paint_panel(d, scr, rnd, base):
    panel_wall(d, rnd)
    panel_props(d, scr, rnd)
    walls, wd = layer()
    objects, od = layer()
    for r in range(11):
        for c in range(20):
            key = at(scr, c, r)
            if key in ("#", "%"):
                panel_tile(wd, scr, c, r, rnd)
            elif key != ".":
                panel_tile(od, scr, c, r, rnd)
    composite(base, walls, outline=False)
    composite(base, objects, shadow=(1, 1), length=4)


THEMES = {"street": (paint_street, STREET_ROWS), "panel": (paint_panel, PANEL_ROWS)}


# ---------------------------------------------------------------- sprites
HERO_ORDER = ["stand", "walk1", "walk2", "jump", "climb1", "climb2"]


def sprite_blocks():
    """Returns (block bytes in order, symbol -> first block offset): the
    hero's upper, lower and skin sprites (6 frames right, then 6 left),
    then the driver's."""
    frames = sprites.parse()
    blocks, labels = [], {}
    for who, names in (("HERO", HERO_ORDER), ("DRIVER", ["stand"])):
        parts = {"UPPER": [], "LOWER": [], "SKIN": []}
        for flip in (False, True):
            for name in names:
                upper, lower, skin = sprites.blocks(frames[(who.lower(), name)], flip)
                parts["UPPER"].append(upper)
                parts["LOWER"].append(lower)
                parts["SKIN"].append(skin)
        for part, data in parts.items():
            labels[f"{who}_{part}"] = len(blocks)
            blocks += data
    return blocks, labels


# ---------------------------------------------------------------- charset
def reduce(entries, limit):
    """entries: {(pattern, own): count}. Repeatedly merges the pattern whose
    loss (uses x distance to its nearest) is the smallest into that nearest,
    until at most limit are left. Returns (kept list, mapping key -> index)."""
    keys = list(entries)
    n = len(keys)
    pats = np.array([k[0] for k in keys], dtype=np.int8)
    owns = np.array([k[1] for k in keys], dtype=np.int16)
    counts = np.array([entries[k] for k in keys], dtype=np.float64)
    diff = (pats[:, None, :] != pats[None, :, :]).sum(axis=2)
    own_px = ((pats[:, None, :] == 3) | (pats[None, :, :] == 3)).sum(axis=2)
    dist = (diff + np.where(owns[:, None] != owns[None, :], own_px, 0)).astype(np.float64)
    np.fill_diagonal(dist, np.inf)
    alive = np.ones(n, dtype=bool)
    target = np.arange(n)
    while alive.sum() > limit:
        sub_dist = np.where(alive[None, :], dist, np.inf)
        nearest = sub_dist.argmin(axis=1)
        score = np.where(alive, counts * sub_dist[np.arange(n), nearest], np.inf)
        i = int(score.argmin())
        j = int(nearest[i])
        alive[i] = False
        target[target == i] = j
        counts[j] += counts[i]
    kept = list(np.where(alive)[0])
    position = {k: m for m, k in enumerate(kept)}
    mapping = {keys[i]: position[target[i]] for i in range(n)}
    return [keys[k] for k in kept], mapping


BLANK = 32
RUN = 0xFE


def rle_escape(values):
    """RUN, count, value for 4..255 equal values; everything else literal
    (no char code is RUN)."""
    out, i = [], 0
    while i < len(values):
        run = 1
        while i + run < len(values) and values[i + run] == values[i] and run < 255:
            run += 1
        if run >= 4:
            out += [RUN, run, values[i]]
        else:
            out += values[i:i + run]
        i += run
    assert RUN not in values
    return out


def code_of(half, index):
    """Top chars follow the ROM font (CHAR0 up); bottom chars fill the whole
    second charset except the blank of the last row."""
    if half == "top":
        return CHAR0 + index
    return index if index < BLANK else index + 1


def char_bytes(pattern):
    out = []
    for y in range(8):
        value = 0
        for x in range(4):
            value = (value << 2) | pattern[y * 4 + x]
        out.append(value)
    return out


def render(cells, rows):
    img = c64.new_canvas(BLACK)
    px = img.load()
    for (cx, cy), (pattern, own) in cells.items():
        allowed = list(rows[cy]) + [own]
        for i, v in enumerate(pattern):
            px[cx * 4 + i % 4, cy * 8 + i // 4] = allowed[v]
    return img


# ---------------------------------------------------------------- output
def main():
    quiet = "--quiet" in sys.argv
    tiles = mkdata.parse_tiles()
    keys = {t[0]: i for i, t in enumerate(tiles)}
    screens = mkdata.parse_screens(keys)
    os.makedirs(os.path.join(ROOT, "shots"), exist_ok=True)

    cells_of = {}
    weight_of = {}
    for n, scr in enumerate(screens):
        painter, rows = THEMES[scr["area"]]
        img = c64.new_canvas(BLACK)
        IMPORTANT.clear()
        painter(ImageDraw.Draw(img), scr, random.Random(1000 + n), img)
        _, cells, _ = c64.fit(img, rows)
        cells_of[scr["id"]] = {k: v for k, v in cells.items() if 2 <= k[1] <= 23}
        weight_of[scr["id"]] = {k for k in cells if any(x0 <= k[0] * 4 + 3 and k[0] * 4 <= x1 and y0 <= k[1] * 8 + 7 and k[1] * 8 <= y1
                                                         for x0, y0, x1, y1 in IMPORTANT)}

    out = ["; generated by tools/paint.py from data/screens.txt", ""]
    out += [f"CHAR0 = {CHAR0}", f"SPR_MC1 = {sprites.SPR_MC1}", f"SPR_MC2 = {sprites.SPR_MC2}",
            f"SKIN = {sprites.SKIN}"]
    for who, (top, bottom) in sprites.COLOURS.items():
        out += [f"{who.upper()}_TOP = {top}", f"{who.upper()}_BOTTOM = {bottom}"]
    report = []
    for a, area in enumerate(mkdata.AREA_ORDER):
        members = [s for s in screens if s["area"] == area]
        rows = THEMES[area][1]
        out += ["", f"area_{area}_rows:"] + mkdata.asm_bytes([c for row in rows for c in row], 15)
        mapping_of = {}
        kept_of = {}
        for half, (r0, r1) in HALVES.items():
            entries = {}
            for s in members:
                for (cx, cy), key in cells_of[s["id"]].items():
                    if r0 <= cy <= r1:
                        weight = IMPORTANT_WEIGHT if (cx, cy) in weight_of[s["id"]] else 1
                        entries[key] = entries.get(key, 0) + weight
            kept, mapping = reduce(entries, LIMITS[half])
            kept_of[half], mapping_of[half] = kept, mapping
            laid = list(kept)
            if half == "bottom" and len(laid) > BLANK:
                laid.insert(BLANK, ((0,) * 32, 0))
            out += [f"area_{area}_{half}_bytes = {len(laid) * 8}", f"area_{area}_{half}_charset:"]
            for pattern, _ in laid:
                out += mkdata.asm_bytes(char_bytes(pattern), 8)
            out += [f"area_{area}_{half}_colour:"] + mkdata.asm_bytes([own | 8 for _, own in laid])
            report.append(f"area {area} {half}: {len(entries)} distinct chars -> {len(kept)}")
        for s in members:
            maps = {}
            for (cx, cy), key in cells_of[s["id"]].items():
                half = "top" if cy <= HALVES["top"][1] else "bottom"
                maps[(cx, cy)] = (half, mapping_of[half][key])
            codes = [code_of(*maps[(cx, cy)]) for cy in range(2, 24) for cx in range(40)]
            packed = rle_escape(codes)
            out += [f"gfx_{s['id']}:"] + mkdata.asm_bytes(packed)
            report.append(f"screen {s['id']:4s} {area:7s} {len(packed):5d} bytes of char map")
            preview = render({k: kept_of[h][i] for k, (h, i) in maps.items()}, rows)
            frames = sprites.parse()
            shown = [(56, 144, sprites.render(frames[("hero", "stand")], "hero"), False)]
            if "driver" in s["actors"]:
                shown.append((196, 144, sprites.render(frames[("driver", "stand")], "driver", flip=True), False))
            name = s["name"]

            def hud(sp, name=name):
                hud_text(" escape from prypjat", WHITE)(sp, 0, 0)
                hud_text(name.lower(), LGREY)(sp, 0, 27)
                hud_text(" doz:", GREEN)(sp, 1, 0)
            c64.preview(preview, shown, BLACK, os.path.join(ROOT, "shots", f"paint_{s['id']}.png"), hud)
    for half in HALVES:
        for kind in ("charset", "colour"):
            out += [f"area_{half}_{kind}_lo:", "    !byte " + ", ".join(f"<area_{a}_{half}_{kind}" for a in mkdata.AREA_ORDER)]
            out += [f"area_{half}_{kind}_hi:", "    !byte " + ", ".join(f">area_{a}_{half}_{kind}" for a in mkdata.AREA_ORDER)]
        out += [f"area_{half}_pages:", "    !byte " + ", ".join(f"(area_{a}_{half}_bytes + 255) / 256" for a in mkdata.AREA_ORDER)]
    out += ["area_rows_lo:", "    !byte " + ", ".join(f"<area_{a}_rows" for a in mkdata.AREA_ORDER)]
    out += ["area_rows_hi:", "    !byte " + ", ".join(f">area_{a}_rows" for a in mkdata.AREA_ORDER)]
    out += ["gfx_lo:", "    !byte " + ", ".join(f"<gfx_{s['id']}" for s in screens)]
    out += ["gfx_hi:", "    !byte " + ", ".join(f">gfx_{s['id']}" for s in screens)]

    blocks, labels = sprite_blocks()
    out += [""] + [f"SB_{k} = {v}" for k, v in labels.items()]
    out += [f"SPRITE_BLOCKS = {len(blocks)}", f"HERO_FRAMES = {len(HERO_ORDER)}", "sprite_data:"]
    for block in blocks:
        out += mkdata.asm_bytes(block)
    with open(os.path.join(ROOT, "gen_gfx.asm"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(out) + "\n")
    if not quiet:
        print("\n".join(report))


if __name__ == "__main__":
    main()
