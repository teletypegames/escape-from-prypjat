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
from mockup import (BLACK, WHITE, RED, PURPLE, GREEN, BLUE, YELLOW, ORANGE, BROWN, PINK,
                    DGREY, GREY, LGREY, gradient, hud_text, zsuk, split_sprite,
                    DRIVER_MC, DRIVER_SKIN)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPLIT_ROW = 13
HALVES = {"top": (2, SPLIT_ROW - 1), "bottom": (SPLIT_ROW, 23)}
LIMITS = {"top": 190, "bottom": 250}
IMPORTANT = []
IMPORTANT_WEIGHT = 25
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


def street_props(d, scr, rnd):
    for prop in scr["props"]:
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
        elif name == "swing":
            for px in (x, x + 16):
                d.line((px, 176, px + 6, 150), RED)
                d.line((px + 12, 176, px + 6, 150), RED)
            d.line((x + 6, 150, x + 22, 150), RED)
            d.line((x + 12, 151, x + 12, 166), DGREY)
            d.line((x + 16, 151, x + 16, 166), DGREY)
            d.rectangle((x + 11, 166, x + 17, 167), GREY)


def paint_street(d, scr, rnd):
    street_sky(d)
    street_skyline(d, rnd)
    street_woods(d, rnd)
    street_verge_and_road(d, rnd)
    street_props(d, scr, rnd)
    street_building(d, scr, rnd)
    for r in range(11):
        for c in range(20):
            if at(scr, c, r) == "=":
                street_slab(d, *tile_xy(c, r), rnd)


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


def paint_panel(d, scr, rnd):
    panel_wall(d, rnd)
    panel_props(d, scr, rnd)
    for r in range(11):
        for c in range(20):
            if at(scr, c, r) != ".":
                panel_tile(d, scr, c, r, rnd)


THEMES = {"street": (paint_street, STREET_ROWS), "panel": (paint_panel, PANEL_ROWS)}


# ---------------------------------------------------------------- sprites
HERO_FRAMES = {
    "stand": ([
        "....kkk.....", "...kkkkk....", "...k...k....", "....k.......", ".....kk.....",
        "...bbbbbb...", "..bbbwwbbb..", "..bwbbbbwb..", "..bwbbbbwb..", "..bwbbbbwb..",
        "..k.bbbb.k..", "....bbbb....", "....kkkk....", "....bb.bb...", "....bw.wb...",
        "....bw.wb...", "....bw.wb...", "....bw.wb...", "....bb.bb...", "...kkk.kkk..",
        "...kkk.kkk..",
    ], [(2, 8, 13), (3, 9, 13), (4, 10, 12), (10, 4, 5), (10, 18, 19)]),
    "walk1": ([
        "....kkk.....", "...kkkkk....", "...k...k....", "....k.......", ".....kk.....",
        "...bbbbbb...", "..bbbwwbbb..", "..bwbbbbwb..", ".bw.bbbb.wb.", ".b..bbbb..b.",
        ".k..bbbb..k.", "....bbbb....", "....kkkk....", "...bb..bb...", "...bw..wb...",
        "..bw....wb..", "..bw....wb..", ".bw......wb.", ".bb......bb.", "kkk......kkk",
        "kkk......kkk",
    ], [(2, 8, 13), (3, 9, 13), (4, 10, 12), (10, 2, 3), (10, 20, 21)]),
    "walk2": ([
        "....kkk.....", "...kkkkk....", "...k...k....", "....k.......", ".....kk.....",
        "...bbbbbb...", "...bbwwbb...", "...bbbbwb...", "...bbbbwb...", "...wbbbbb...",
        "....kbbbk...", "....bbbb....", "....kkkk....", "....bbbb....", ".....bwb....",
        ".....bwb....", ".....bw.b...", "....bw..wb..", "....bb..bb..", "...kkk..kkk.",
        "...kkk..kkk.",
    ], [(2, 8, 13), (3, 9, 13), (4, 10, 12)]),
    "jump": ([
        "....kkk..k..", "...kkkkkbb..", "...k...kbw..", "....k..bw...", ".....kkbb...",
        "...bbbbbb...", "..bbbwwbb...", ".bwbbbbbb...", "bw..bbbb....", "k...bbbb....",
        "....bbbb....", "....bbbb....", "....kkkk....", "...bbb.bb...", "..bw..bbw...",
        "..bw...bw...", "..bb...bb...", ".kkk...kkk..", ".kkk....kk..", "............",
        "............",
    ], [(2, 8, 13), (3, 9, 13), (4, 10, 12), (0, 18, 19)]),
    "climb1": ([
        "..kk.kkk....", "..bbkkkkk...", "..bwk...k...", "..bw.k......", "..bb..kk....",
        "...bbbbbb...", "...bbwwbbb..", "...bbbbbwb..", "....bbbbwb..", "....bbbbwb..",
        "....bbbb.k..", "....bbbb....", "....kkkk....", "....bb.bb...", "....bw.wb...",
        "....bw..wb..", "...bw...wb..", "...bb...bb..", "..kkk...kkk.", "..kkk.......",
        "............",
    ], [(0, 4, 5), (2, 10, 15), (3, 11, 15), (4, 12, 14), (10, 18, 19)]),
    "climb2": ([
        "....kkk.kk..", "...kkkkkbb..", "...k...kwb..", "....k...wb..", ".....kk.bb..",
        "...bbbbbb...", "..bbbwwbb...", "..bwbbbbb...", "..bwbbbb....", "..bwbbbb....",
        "..k.bbbb....", "....bbbb....", "....kkkk....", "...bb.bb....", "...bw.wb....",
        "...bw..wb...", "...bw...wb..", "...bb...bb..", "..kkk...kkk.", "........kkk.",
        "............",
    ], [(0, 18, 19), (2, 8, 13), (3, 9, 13), (4, 10, 12), (10, 4, 5)]),
}
HERO_ORDER = ["stand", "walk1", "walk2", "jump", "climb1", "climb2"]
HERO_OWN = BLUE
SPR_MC1, SPR_MC2 = BLACK, LGREY
LEGEND = {"k": 1, "b": 2, "w": 3}


def mc_bytes(rows):
    out = []
    for row in rows:
        value = 0
        for ch in row.ljust(12, ".")[:12]:
            value = (value << 2) | LEGEND.get(ch, 0)
        out += [(value >> 16) & 255, (value >> 8) & 255, value & 255]
    return out + [0]


def hires_bytes(rows):
    out = []
    for row in rows:
        value = 0
        for on in row:
            value = (value << 1) | (1 if on else 0)
        out += [(value >> 16) & 255, (value >> 8) & 255, value & 255]
    return out + [0]


def skin_rows(spans):
    rows = [[False] * 24 for _ in range(21)]
    for y, x0, x1 in spans:
        for x in range(x0, x1 + 1):
            rows[y][x] = True
    return rows


def grid_to_mc(grid, own):
    inv = {SPR_MC1: "k", own: "b", SPR_MC2: "w"}
    return ["".join(inv.get(c, ".") if c is not None else "." for c in row) for row in grid]


def sprite_blocks():
    """Returns (block bytes in order, symbol -> first block offset)."""
    blocks, labels = [], {}
    labels["HERO_BODY"] = len(blocks)
    for flip in (False, True):
        for name in HERO_ORDER:
            rows = HERO_FRAMES[name][0]
            blocks.append(mc_bytes([r[::-1] for r in rows] if flip else rows))
    labels["HERO_SKIN"] = len(blocks)
    for flip in (False, True):
        for name in HERO_ORDER:
            rows = skin_rows(HERO_FRAMES[name][1])
            blocks.append(hires_bytes([r[::-1] for r in rows] if flip else rows))
    labels["ZSUK"] = len(blocks)
    for part in split_sprite(zsuk(), 2, 2):
        blocks.append(mc_bytes(grid_to_mc(part, GREEN)))
    labels["DRIVER_BODY"] = len(blocks)
    blocks.append(mc_bytes(grid_to_mc(DRIVER_MC, BROWN)))
    labels["DRIVER_SKIN"] = len(blocks)
    blocks.append(hires_bytes([[c is not None for c in row] for row in DRIVER_SKIN]))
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
        painter(ImageDraw.Draw(img), scr, random.Random(1000 + n))
        _, cells, _ = c64.fit(img, rows)
        cells_of[scr["id"]] = {k: v for k, v in cells.items() if 2 <= k[1] <= 23}
        weight_of[scr["id"]] = {k for k in cells if any(x0 <= k[0] * 4 + 3 and k[0] * 4 <= x1 and y0 <= k[1] * 8 + 7 and k[1] * 8 <= y1
                                                         for x0, y0, x1, y1 in IMPORTANT)}

    out = ["; generated by tools/paint.py from data/screens.txt", ""]
    out += [f"CHAR0 = {CHAR0}", f"SPR_MC1 = {SPR_MC1}", f"SPR_MC2 = {SPR_MC2}", f"HERO_OWN = {HERO_OWN}",
            f"ZSUK_OWN = {GREEN}", f"DRIVER_OWN = {BROWN}", f"SKIN = {PINK}"]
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
            sprites = [(60, 155, *hero_preview())]
            if "zsuk" in s["actors"]:
                for i, part in enumerate(split_sprite(zsuk(), 2, 2)):
                    sprites.append((104 + (i % 2) * 24, 134 + (i // 2) * 21, part, True))
            if "driver" in s["actors"]:
                sprites += [(180, 155, DRIVER_MC, True), (180, 155, DRIVER_SKIN, False)]
            name = s["name"]

            def hud(sp, name=name):
                hud_text(" escape from prypjat", WHITE)(sp, 0, 0)
                hud_text(name.lower(), LGREY)(sp, 0, 27)
                hud_text(" doz:", GREEN)(sp, 1, 0)
            c64.preview(preview, sprites, BLACK, os.path.join(ROOT, "shots", f"paint_{s['id']}.png"), hud)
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


def hero_preview():
    rows = HERO_FRAMES["stand"][0]
    inv = {"k": SPR_MC1, "b": HERO_OWN, "w": SPR_MC2}
    return [[inv.get(ch) for ch in row] for row in rows], True


if __name__ == "__main__":
    main()
