#!/usr/bin/env python3
"""Paints the art mockups of Escape from Prypjat under the C64 rules of
tools/c64img.py and writes VICE-like previews into shots/.

Usage: python3 tools/mockup.py
Prints, for each screen, how many distinct character patterns it needs (the
tile engine has room for about 190 a charset) and how many pixels the fit
had to change.
"""
import math
import os
import random

from PIL import ImageDraw

import c64img as c64

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHARGEN = "/opt/homebrew/Cellar/vice/3.10/share/vice/C64/chargen-901225-01.bin"

BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW = range(8)
ORANGE, BROWN, PINK, DGREY, GREY, LGREEN, LBLUE, LGREY = range(8, 16)


def dither(draw, box, a, b, density):
    """Ordered (Bayer 4x4) mix of b into a over box, density 0..1."""
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    x0, y0, x1, y1 = box
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            draw.point((x, y), b if bayer[y % 4][x % 4] < density * 16 else a)


def gradient(draw, x0, x1, y0, y1, a, b):
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(1, y1 - y0)
        dither(draw, (x0, y, x1, y), a, b, t)


def hud_text(text, colour):
    rom = open(CHARGEN, "rb").read()

    def paint(sp, row, col):
        for i, ch in enumerate(text.upper()):
            code = ord(ch) - 64 if "A" <= ch <= "Z" else ord(ch)
            for y in range(8):
                bits = rom[code * 8 + y]
                for x in range(8):
                    if bits & (0x80 >> x):
                        sp[(col + i) * 8 + x, row * 8 + y] = c64.PALETTE[colour]
    return paint


def sprite(art, legend):
    return [[legend.get(ch) for ch in line] for line in art]


# ---- sprites (multicolor rows are 12 wide, hires overlays 24) ----
HERO_MC = sprite([
    "....kkk.....",
    "...kkkkk....",
    "...kk.kk....",
    "....k..k....",
    ".....kk.....",
    "...bbbbbb...",
    "..bbwbbwbb..",
    "..bbwbbwbb..",
    "..b.wbbw.b..",
    "..b.bbbb.b..",
    "..k.bbbb.k..",
    "....bbbb....",
    "....bbbb....",
    "....bb.bb...",
    "....bw.wb...",
    "....bw.wb...",
    "....bw.wb...",
    "....bw.wb...",
    "....bb.bb...",
    "...kkk.kkk..",
    "...kkk.kkk..",
], {"k": BLACK, "b": BLUE, "w": LGREY})
HERO_SKIN = sprite([
    "........................",
    "........................",
    "........SSSS............",
    ".........SSSS...........",
    "..........SS............",
] + ["........................"] * 15 + [""], {"S": PINK})
HERO_HANDS = [[None] * 24 for _ in range(21)]
for y, x in ((10, 4), (10, 5), (10, 18), (10, 19)):
    HERO_HANDS[y][x] = PINK

DRIVER_MC = sprite([
    "............",
    "....kkkk....",
    "...kkkkkk...",
    "....kkkk....",
    ".....kk.....",
    "...nnnnnn...",
    "..nnnnnnnn..",
    "..nnwnnwnn..",
    "..n.nnnn.n..",
    "..n.nnnn.n..",
    "..k.nnnn.k..",
    "....kkkk....",
    "....kkkk....",
    "....kk.kk...",
    "....kk.kk...",
    "....kk.kk...",
    "....kk.kk...",
    "....kk.kk...",
    "....kk.kk...",
    "...nnn.nnn..",
    "...nnn.nnn..",
], {"k": BLACK, "n": BROWN, "w": LGREY})
DRIVER_SKIN = [[None] * 24 for _ in range(21)]
for y, xs in ((3, range(9, 14)), (4, range(10, 14)), (10, (4, 5, 18, 19))):
    for x in xs:
        DRIVER_SKIN[y][x] = PINK


def zsuk():
    """The Zsuk van, 24x42 multicolor pixels = four sprites: green body,
    black outline and tyres, light grey glass and chrome."""
    w, h = 24, 42
    g = [[None] * w for _ in range(h)]

    def put(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            g[y][x] = c

    def box(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                put(x, y, c)
    box(4, 2, 22, 3, BLACK)              # roof rack
    for x in (6, 10, 14, 18, 22):
        put(x, 4, BLACK)
    box(2, 5, 23, 31, GREEN)             # body
    box(0, 12, 1, 31, GREEN)             # bonnet nose
    put(2, 5, None); put(2, 6, None); put(3, 5, None)
    box(1, 9, 1, 11, GREEN)
    for y in range(5, 32):               # outline
        put(23, y, BLACK)
    box(2, 4, 22, 4, BLACK)
    box(3, 7, 7, 13, LGREY)              # windscreen
    box(3, 7, 4, 13, BLACK); put(5, 7, BLACK)
    box(9, 7, 12, 12, LGREY)             # side window
    box(9, 7, 9, 12, BLACK)
    box(14, 7, 21, 11, BLACK)            # cargo window, dark
    box(15, 8, 16, 10, LGREY)
    box(13, 6, 13, 29, BLACK)            # door seam
    box(2, 17, 22, 17, LGREY)            # side stripe
    box(2, 18, 22, 18, BLACK)
    box(0, 22, 1, 23, LGREY)             # headlight
    box(0, 28, 23, 29, BLACK)            # bumper line
    box(8, 21, 10, 21, BLACK)            # handle
    for cx in (6, 18):                   # wheels
        for y in range(26, 42):
            for x in range(cx - 5, cx + 6):
                d = math.hypot((x - cx) * 2, (y - 35) * 1.0)
                if d < 11:
                    put(x, y, None if y < 29 and d > 9 else BLACK)
                if d < 5:
                    put(x, y, LGREY)
                if d < 2.5:
                    put(x, y, BLACK)
    for x in range(1, 23, 3):            # dirt on the sills
        put(x, 30, BLACK)
    return g


def split_sprite(grid, cols, rows):
    out = []
    for r in range(rows):
        for c in range(cols):
            out.append([row[c * 12:(c + 1) * 12] for row in grid[r * 21:(r + 1) * 21]])
    return out


# ---- the U03 screen: the Zsuk at the town entrance, dusk ----
def paint_u03():
    rnd = random.Random(7)
    img = c64.new_canvas(BLACK)
    d = ImageDraw.Draw(img)

    sky = [(16, 31, BLACK, BLUE), (32, 47, BLUE, PURPLE), (48, 63, PURPLE, RED),
           (64, 79, RED, ORANGE), (80, 95, ORANGE, PINK), (96, 103, PINK, YELLOW)]
    for y0, y1, a, b in sky:
        gradient(d, 0, 159, y0, y1, a, b)
    for cy, cx, length, lit, shade in ((28, 30, 44, PURPLE, BLUE), (41, 90, 60, RED, PURPLE), (47, 20, 36, RED, PURPLE),
                                       (60, 120, 50, PINK, RED), (66, 50, 70, PINK, RED), (78, 140, 34, YELLOW, ORANGE)):
        for i in range(length):
            x = cx + i - length // 2
            k = 1 - abs(i - length / 2) / (length / 2)
            thick = max(1, round(k * 4))
            for t in range(thick):
                if rnd.random() < 0.35 + 0.6 * k:
                    d.point((x, cy + t), lit if t < thick - 1 else shade)

    horizon = 104
    x = 0
    while x < 104:                       # far panel blocks
        w = rnd.randint(6, 12)
        top = rnd.randint(56, 84)
        d.rectangle((x, top, x + w, horizon), BLACK)
        if rnd.random() < 0.4:
            d.line((x + w // 2, top - 6, x + w // 2, top), BLACK)
        for wy in range(top + 3, horizon - 2, 4):
            for wx in range(x + 1, x + w, 2):
                if rnd.random() < 0.05:
                    d.point((wx, wy), RED)
        x += w + rnd.randint(1, 5)
    d.rectangle((40, 50, 52, horizon), BLACK)          # the tall block with the emblem
    d.rectangle((44, 44, 48, 50), BLACK)
    cx, cy, ry, rx = 132, 66, 30, 15                    # the Ferris wheel
    for a in range(0, 360, 3):
        r = math.radians(a)
        d.point((round(cx + rx * math.cos(r)), round(cy + ry * math.sin(r))), BLACK)
    for a in range(0, 360, 30):
        r = math.radians(a)
        d.line((cx, cy, round(cx + rx * math.cos(r)), round(cy + ry * math.sin(r))), BLACK)
        gx, gy = round(cx + rx * math.cos(r)), round(cy + ry * math.sin(r))
        d.rectangle((gx - 1, gy + 1, gx + 1, gy + 4), BLACK)
    d.line((cx, cy, cx - 9, horizon), BLACK)
    d.line((cx, cy, cx + 9, horizon), BLACK)
    d.line((cx - 1, cy, cx - 10, horizon), BLACK)
    d.line((cx + 1, cy, cx + 10, horizon), BLACK)
    d.rectangle((108, 88, 116, horizon), BLACK)         # the funfair hall
    d.rectangle((150, 80, 159, horizon), BLACK)

    d.rectangle((0, horizon, 159, 159), BLACK)          # the dark zone
    for _ in range(70):                                 # tree crowns, lit from the west
        tx, ty = rnd.randint(-5, 165), rnd.randint(100, 150)
        rad = rnd.randint(4, 9)
        d.ellipse((tx - rad, ty - rad * 1.6, tx + rad, ty + rad * 1.6), BLACK)
        for _ in range(rad * 9):
            ang = rnd.uniform(math.pi * 0.95, math.pi * 1.75)
            dist_ = rnd.uniform(0.55, 1.0)
            px = round(tx + rad * dist_ * math.cos(ang))
            py = round(ty + rad * 1.6 * dist_ * math.sin(ang))
            if py < 140:
                d.point((px, py), GREEN if dist_ > 0.75 else DGREY)
    for _ in range(25):                                 # birch trunks
        tx = rnd.randint(0, 159)
        d.line((tx, rnd.randint(120, 140), tx, 159), WHITE if rnd.random() < 0.5 else DGREY)
        for y in range(122, 160, 5):
            d.point((tx, y + rnd.randint(0, 3)), BLACK)

    d.rectangle((86, 122, 152, 146), DGREY)             # the concrete town sign
    d.rectangle((86, 122, 152, 123), GREY)
    d.rectangle((86, 145, 152, 146), BLACK)
    d.rectangle((90, 146, 93, 159), DGREY)
    d.rectangle((145, 146, 148, 159), DGREY)
    glyphs = {
        "P": ["####", "#..#", "#..#", "#..#", "#..#", "#..#"],
        "R": ["###.", "#..#", "#..#", "###.", "#...", "#..."],
        "I": ["#..#", "#..#", "#.##", "##.#", "#..#", "#..#"],
        "Ya": [".###", "#..#", "#..#", ".###", ".#.#", "#..#"],
        "T": ["####", ".##.", ".##.", ".##.", ".##.", ".##."],
        "Sg": ["#...", "#...", "###.", "#..#", "#..#", "###."],
    }
    gx = 98
    for name in ("P", "R", "I", "P", "Ya", "T", "Sg"):
        for gy, line in enumerate(glyphs[name]):
            for i, ch in enumerate(line):
                if ch == "#":
                    d.rectangle((gx + i, 127 + gy * 2, gx + i, 128 + gy * 2), WHITE)
        gx += 7

    d.rectangle((14, 118, 15, 175), GREY)               # the radiation sign
    d.polygon(((6, 132), (24, 132), (15, 114)), YELLOW)
    d.polygon(((8, 131), (22, 131), (15, 117)), BLACK)
    d.polygon(((10, 130), (20, 130), (15, 120)), YELLOW)
    d.rectangle((14, 125, 16, 127), BLACK)
    for a in (90, 210, 330):
        r = math.radians(a)
        d.point((round(15 + 2.5 * math.cos(r)), round(126 + 3 * math.sin(r))), BLACK)

    for x in range(0, 160):                             # verge: weeds and dirt
        top = 160 - rnd.randint(0, 6)
        for y in range(top, 176):
            d.point((x, y), GREEN if rnd.random() < 0.55 else (BROWN if rnd.random() < 0.6 else BLACK))
    for x in range(30, 80, 6):                          # a broken, rusty fence
        d.line((x, 150, x, 172), BROWN)
    d.line((30, 154, 62, 156), BROWN)
    d.line((66, 150, 80, 162), BROWN)

    d.rectangle((70, 120, 71, 175), DGREY)              # a bent street lamp
    d.line((71, 120, 78, 116), DGREY)
    d.rectangle((77, 116, 81, 117), GREY)
    d.rectangle((0, 176, 159, 191), DGREY)              # the road
    d.rectangle((0, 176, 159, 177), LGREY)
    d.rectangle((0, 178, 159, 178), BLACK)
    for _ in range(220):
        d.point((rnd.randint(0, 159), rnd.randint(179, 191)), GREY)
    for _ in range(6):
        x, y = rnd.randint(0, 150), rnd.randint(181, 189)
        for i in range(rnd.randint(6, 14)):
            d.point((x + i, y + rnd.randint(-1, 1)), BLACK)
            if rnd.random() < 0.3:
                d.point((x + i, y - 1), GREEN)
    for x in range(4, 160, 24):
        d.rectangle((x, 186, x + 10, 187), YELLOW)

    rows = [(BLACK, DGREY, GREY)] * 2
    rows += [(BLACK, BLUE, PURPLE), (BLUE, PURPLE, BLACK), (PURPLE, BLUE, RED), (PURPLE, RED, BLACK),
             (RED, PURPLE, ORANGE), (RED, ORANGE, BLACK), (ORANGE, PINK, BLACK), (ORANGE, PINK, BLACK),
             (PINK, ORANGE, BLACK), (PINK, ORANGE, BLACK), (PINK, BLACK, YELLOW), (BLACK, YELLOW, PINK)]
    rows += [(BLACK, DGREY, GREEN)] * 6
    rows += [(BLACK, BROWN, GREEN)] * 2
    rows += [(DGREY, BLACK, LGREY)] * 4
    rows += [(BLACK, DGREY, GREY)]
    return img, rows


# ---- the U04 screen: a panel house, its side receding, overgrown yard ----
def paint_u04():
    rnd = random.Random(11)
    img = c64.new_canvas(BLACK)
    d = ImageDraw.Draw(img)
    for y0, y1, a, b in ((16, 31, BLACK, BLUE), (32, 47, BLUE, PURPLE), (48, 63, PURPLE, RED),
                         (64, 79, RED, ORANGE), (80, 103, ORANGE, YELLOW)):
        gradient(d, 0, 159, y0, y1, a, b)
    x = 112                                             # far blocks right of the house
    while x < 160:
        w = rnd.randint(5, 10)
        top = rnd.randint(70, 92)
        d.rectangle((x, top, x + w, 110), BLACK)
        x += w + rnd.randint(1, 4)
    d.rectangle((112, 104, 159, 175), BLACK)
    for _ in range(30):                                 # trees behind the yard
        tx, ty, rad = rnd.randint(110, 165), rnd.randint(104, 140), rnd.randint(4, 8)
        d.ellipse((tx - rad, ty - rad * 1.6, tx + rad, ty + rad * 1.6), BLACK)
        for _ in range(rad * 8):
            ang = rnd.uniform(math.pi * 0.95, math.pi * 1.75)
            r = rnd.uniform(0.6, 1.0)
            d.point((round(tx + rad * r * math.cos(ang)), round(ty + rad * 1.6 * r * math.sin(ang))), GREEN)

    top, bottom, left, right, depth = 36, 175, 8, 96, 14
    d.polygon(((right, top), (right + depth, top + 8), (right + depth, bottom), (right, bottom)), DGREY)
    d.rectangle((left, top, right, bottom), GREY)
    d.rectangle((left, top - 2, right, top), LGREY)                   # parapet
    d.polygon(((right, top - 2), (right + depth, top + 6), (right + depth, top + 8), (right, top)), GREY)
    for mx in (20, 22, 70):                                           # roof masts
        d.line((mx, top - 12, mx, top - 2), BLACK)
        d.line((mx - 2, top - 10, mx + 2, top - 10), BLACK)
    floor_h = 14
    bay_w = 11
    for f in range((bottom - top) // floor_h):
        fy = top + 3 + f * floor_h
        d.line((left, fy - 3, right, fy - 3), DGREY)                   # panel seams
        for b in range(8):
            bx = left + 2 + b * bay_w
            d.line((bx - 2, fy - 3, bx - 2, fy + floor_h - 4), DGREY)
            if f == (bottom - top) // floor_h - 1 and b in (3, 4):
                continue
            kind = rnd.random()
            d.rectangle((bx + 1, fy + 1, bx + 6, fy + 8), BLACK)       # window
            d.line((bx + 1, fy + 1, bx + 6, fy + 1), DGREY)
            if kind < 0.25:                                            # a torn red curtain
                d.rectangle((bx + 1, fy + 2, bx + 2, fy + 7), RED)
                d.point((bx + 3, fy + 2), RED)
            elif kind < 0.5:                                           # broken glass
                d.line((bx + 2, fy + 2, bx + 5, fy + 6), DGREY)
                d.point((bx + 5, fy + 2), WHITE)
            else:                                                      # dusk in the glass
                d.point((bx + 2, fy + 2), ORANGE if fy < 104 else PURPLE)
                d.point((bx + 3, fy + 2), ORANGE if fy < 104 else PURPLE)
            if b % 2 == 1 and f < 8:                                   # balcony
                d.rectangle((bx - 1, fy + 8, bx + 8, fy + 9), LGREY)
                d.rectangle((bx - 1, fy + 10, bx + 8, fy + 10), BLACK)
                for rx in range(bx - 1, bx + 9, 2):
                    d.line((rx, fy + 4, rx, fy + 7), DGREY)
                d.line((bx - 1, fy + 4, bx + 8, fy + 4), DGREY)
        for sx in (right + 4, right + 9):                              # side windows
            sy = fy + round((sx - right) * 8 / depth)
            d.rectangle((sx, sy, sx + 2, sy + 6), BLACK)
    d.rectangle((right - 1, top, right, bottom), LGREY)                # lit corner

    ex = 46                                                            # the entrance
    d.rectangle((ex - 4, 150, ex + 13, 152), LGREY)                    # canopy
    d.rectangle((ex - 4, 153, ex + 13, 153), BLACK)
    d.rectangle((ex - 3, 154, ex - 2, 175), DGREY)
    d.rectangle((ex + 11, 154, ex + 12, 175), DGREY)
    d.rectangle((ex, 155, ex + 9, 175), BLACK)
    d.rectangle((ex + 1, 156, ex + 4, 175), BROWN)                     # a door left ajar
    d.point((ex + 4, 166), YELLOW)
    d.rectangle((ex - 5, 174, ex + 14, 175), LGREY)                    # step

    for _ in range(260):                                               # ivy up the wall
        vx = rnd.randint(left, left + 30)
        vy = rnd.randint(110, 175)
        if rnd.random() < (vy - 100) / 90:
            d.point((vx, vy), GREEN if rnd.random() < 0.7 else BLACK)
    for x in range(0, 160):                                            # weeds at the foot
        for y in range(170 - rnd.randint(0, 5), 176):
            if rnd.random() < 0.6 and not (ex - 5 <= x <= ex + 14):
                d.point((x, y), GREEN if rnd.random() < 0.6 else BLACK)
    for px, py in ((124, 150), (140, 150)):                            # a rusty swing frame
        d.line((px, 176, px + 6, py), RED)
        d.line((px + 12, 176, px + 6, py), RED)
    d.line((130, 150, 146, 150), RED)
    d.line((136, 151, 136, 166), DGREY)
    d.line((140, 151, 140, 166), DGREY)
    d.rectangle((135, 166, 141, 167), BROWN)

    d.rectangle((0, 176, 159, 191), DGREY)                             # cracked pavement
    d.rectangle((0, 176, 159, 177), LGREY)
    for x in range(0, 160, 10):
        d.line((x, 178, x - 2, 191), BLACK)
    for _ in range(200):
        d.point((rnd.randint(0, 159), rnd.randint(178, 191)), GREY)
    for _ in range(30):
        d.point((rnd.randint(0, 159), rnd.randint(179, 191)), GREEN)

    rows = [(BLACK, DGREY, GREY)] * 2
    sky_rows = [BLACK, BLACK, BLUE, BLUE, PURPLE, PURPLE, RED, RED, ORANGE, ORANGE, ORANGE]
    rows += [(bg, GREY, DGREY) for bg in sky_rows]
    rows += [(BLACK, GREY, DGREY)] * 7
    rows += [(BLACK, GREY, LGREY)] * 2
    rows += [(DGREY, BLACK, LGREY)] * 2
    rows += [(BLACK, DGREY, GREY)] * 2
    return img, rows


def main():
    os.makedirs(os.path.join(ROOT, "shots"), exist_ok=True)
    img, rows = paint_u03()
    fitted, _, stats = c64.fit(img, rows)
    sprites = []
    for i, part in enumerate(split_sprite(zsuk(), 2, 2)):
        sprites.append((104 + (i % 2) * 24, 134 + (i // 2) * 21, part, True))
    sprites += [(180, 155, DRIVER_MC, True), (180, 155, DRIVER_SKIN, False),
                (40, 155, HERO_MC, True), (40, 155, HERO_SKIN, False), (40, 155, HERO_HANDS, False)]

    def hud(sp):
        hud_text(" escape from prypjat", WHITE)(sp, 0, 0)
        hud_text("zsuk", LGREY)(sp, 0, 30)
        hud_text(" doz:", GREEN)(sp, 1, 0)
        for i in range(10):
            for y in range(2, 6):
                for x in range(1, 7):
                    sp[(6 + i) * 8 + x, 8 + y] = c64.PALETTE[GREEN if i < 2 else DGREY]
    path = os.path.join(ROOT, "shots", "mockup_u03.png")
    c64.preview(fitted, sprites, BLACK, path, hud)
    print(f"U03: {stats['chars']} chars, {stats['changed_pixels']} pixels refitted -> {path}")

    img, rows = paint_u04()
    fitted, _, stats = c64.fit(img, rows)
    sprites = [(96, 155, HERO_MC, True), (96, 155, HERO_SKIN, False), (96, 155, HERO_HANDS, False)]

    def hud4(sp):
        hud_text(" escape from prypjat", WHITE)(sp, 0, 0)
        hud_text("panelhazsor", LGREY)(sp, 0, 28)
        hud_text(" doz:", GREEN)(sp, 1, 0)
        for i in range(10):
            for y in range(2, 6):
                for x in range(1, 7):
                    sp[(6 + i) * 8 + x, 8 + y] = c64.PALETTE[GREEN if i < 2 else DGREY]
    path = os.path.join(ROOT, "shots", "mockup_u04.png")
    c64.preview(fitted, sprites, BLACK, path, hud4)
    print(f"U04: {stats['chars']} chars, {stats['changed_pixels']} pixels refitted -> {path}")


if __name__ == "__main__":
    main()
