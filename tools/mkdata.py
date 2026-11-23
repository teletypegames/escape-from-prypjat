#!/usr/bin/env python3
"""Turns the ASCII sources in data/ into ACME data.

  data/tiles.txt    -> gen_gfx.asm      charset, metatiles (chars, colour, flags)
  data/sprites.txt  -> gen_gfx.asm      hero frames, right- and left-facing
  data/screens.txt  -> gen_screens.asm  screen headers, links, doors, RLE maps

Prints the size of every screen, so the memory budget on the wiki can be
checked against real data.

Usage: python3 tools/mkdata.py [--quiet]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLS, ROWS = 20, 11
TILE_CHAR0 = 64
BLANK_CHAR = 32
FLAGS = {"-": 0, "solid": 1, "platform": 2, "ladder": 4, "door": 8}
RUN_FLAG = 0x80
MAX_RUN = 0x7F + 2


def read(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as handle:
        return [line.rstrip("\n") for line in handle]


def blocks(lines, marker):
    current = None
    for line in lines:
        if line.startswith("#") and current is None:
            continue
        if line.startswith(marker):
            if current:
                yield current
            current = [line.split()]
            current[0] = line
        elif current is not None and line.strip() and not line.startswith("# "):
            current.append(line)
    if current:
        yield current


def bits(rows, x0, y0, width, height):
    out = []
    for y in range(y0, y0 + height):
        value = 0
        for x in range(x0, x0 + width):
            value = (value << 1) | (1 if rows[y][x] == "#" else 0)
        out.append(value)
    return out


def char_bytes(rows, cx, cy):
    return tuple(bits(rows, cx * 8, cy * 8, 8, 8))


def parse_tiles():
    tiles = []
    for block in blocks(read("tiles.txt"), "@"):
        head = block[0].split()
        art = block[1:]
        if head[0] == "@tile":
            _, key, name, colour, flags = head
            tiles.append((key, name, int(colour), FLAGS[flags], art))
        elif head[0] == "@block":
            _, keys, name, colour, flags = head
            for row, line in enumerate(keys.split("/")):
                for col, key in enumerate(line):
                    part = [r[col * 16:col * 16 + 16] for r in art[row * 16:row * 16 + 16]]
                    tiles.append((key, f"{name}{row}{col}", int(colour), FLAGS[flags], part))
    for key, name, _, _, art in tiles:
        if len(art) != 16 or any(len(r) != 16 for r in art):
            sys.exit(f"tile {name}: needs 16 rows of 16 pixels")
    return tiles


def build_charset(tiles):
    chars = {}
    order = []
    tile_chars = []
    for _, _, _, _, art in tiles:
        quad = []
        for cy in range(2):
            for cx in range(2):
                pattern = char_bytes(art, cx, cy)
                if not any(pattern):
                    quad.append(BLANK_CHAR)
                    continue
                if pattern not in chars:
                    chars[pattern] = TILE_CHAR0 + len(order)
                    order.append(pattern)
                quad.append(chars[pattern])
        tile_chars.append(quad)
    if TILE_CHAR0 + len(order) > 256:
        sys.exit(f"charset full: {len(order)} tile chars")
    return order, tile_chars


def parse_sprites():
    frames = []
    for block in blocks(read("sprites.txt"), "@sprite"):
        art = block[1:]
        if len(art) != 21 or any(len(r) != 24 for r in art):
            sys.exit(f"{block[0]}: needs 21 rows of 24 pixels")
        frames.append(art)
    return frames


def sprite_bytes(art):
    out = []
    for row in art:
        value = int("".join("1" if c == "#" else "0" for c in row), 2)
        out += [(value >> 16) & 255, (value >> 8) & 255, value & 255]
    return out + [0]


def screen_codes(text, width):
    out = []
    for ch in text.upper().ljust(width)[:width]:
        if "A" <= ch <= "Z":
            out.append(ord(ch) - 64)
        elif ch in "0123456789 .-!?:":
            out.append(ord(ch))
        else:
            out.append(32)
    return out


def parse_screens(keys):
    screens = []
    for block in blocks(read("screens.txt"), "@screen"):
        head = block[0]
        match = re.match(r'@screen (\S+) "([^"]*)" (.*)', head)
        if not match:
            sys.exit(f"bad screen header: {head}")
        sid, name, links = match.groups()
        link = dict(part.split("=") for part in links.split())
        rows = [line for line in block[1:] if not line.startswith("door ")]
        doors = [line.split() for line in block[1:] if line.startswith("door ")]
        if len(rows) != ROWS or any(len(r) != COLS for r in rows):
            sys.exit(f"screen {sid}: needs {ROWS} rows of {COLS} tiles")
        for row in rows:
            for key in row:
                if key not in keys:
                    sys.exit(f"screen {sid}: unknown tile {key!r}")
        screens.append({"id": sid, "name": name, "link": link, "rows": rows,
                        "doors": [(int(d[1]), d[3], int(d[4])) for d in doors]})
    return screens


def rle(values):
    out = []
    i = 0
    while i < len(values):
        run = 1
        while i + run < len(values) and values[i + run] == values[i] and run < MAX_RUN:
            run += 1
        if run >= 2:
            out += [RUN_FLAG | (run - 2), values[i]]
        else:
            out.append(values[i])
        i += run
    return out


def asm_bytes(values, per_line=16):
    lines = []
    for i in range(0, len(values), per_line):
        lines.append("    !byte " + ", ".join(f"${v:02x}" for v in values[i:i + per_line]))
    return lines


def main():
    quiet = "--quiet" in sys.argv
    tiles = parse_tiles()
    keys = {t[0]: i for i, t in enumerate(tiles)}
    order, tile_chars = build_charset(tiles)
    frames = parse_sprites()
    screens = parse_screens(keys)
    index = {s["id"]: i for i, s in enumerate(screens)}

    gfx = ["; generated by tools/mkdata.py from data/tiles.txt and data/sprites.txt", ""]
    gfx += [f"TILE_COUNT = {len(tiles)}", f"TILE_CHARS = {len(order)}", f"HERO_FRAMES = {len(frames)}", ""]
    for i, (key, name, _, _, _) in enumerate(tiles):
        gfx.append(f"T_{name.upper()} = {i}")
    gfx += ["", "tile_charset:"]
    for pattern in order:
        gfx += asm_bytes(list(pattern), 8)
    for label, part in (("tile_tl", 0), ("tile_tr", 1), ("tile_bl", 2), ("tile_br", 3)):
        gfx += [f"{label}:"] + asm_bytes([q[part] for q in tile_chars])
    gfx += ["tile_colour:"] + asm_bytes([t[2] for t in tiles])
    gfx += ["tile_flags:"] + asm_bytes([t[3] for t in tiles])
    gfx += ["", "; right-facing frames, then the same mirrored", "hero_sprites:"]
    for art in frames:
        gfx += asm_bytes(sprite_bytes(art))
    for art in frames:
        gfx += asm_bytes(sprite_bytes([row[::-1] for row in art]))

    scr = ["; generated by tools/mkdata.py from data/screens.txt", ""]
    scr.append(f"SCREEN_COUNT = {len(screens)}")
    for s in screens:
        scr.append(f"S_{s['id']} = {index[s['id']]}")
    scr += ["", "screen_lo:"]
    scr += ["    !byte " + ", ".join(f"<screen_{s['id']}" for s in screens)]
    scr += ["screen_hi:"]
    scr += ["    !byte " + ", ".join(f">screen_{s['id']}" for s in screens)]
    scr += ["screen_names:"]
    for s in screens:
        scr += asm_bytes(screen_codes(s["name"], 12), 12)
    sizes = []
    for s in screens:
        link = [index[s["link"][k]] if s["link"].get(k, "-") != "-" else 0xFF for k in ("left", "right", "up", "down")]
        door = [len(s["doors"])]
        for col, target, tcol in s["doors"]:
            door += [col, index[target], tcol]
        cells = [keys[key] for row in s["rows"] for key in row]
        packed = rle(cells)
        data = link + door + packed
        sizes.append((s["id"], len(data)))
        scr += [f"screen_{s['id']}:"] + asm_bytes(data)

    with open(os.path.join(ROOT, "gen_gfx.asm"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(gfx) + "\n")
    with open(os.path.join(ROOT, "gen_screens.asm"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(scr) + "\n")

    if not quiet:
        total = sum(size for _, size in sizes)
        print(f"tiles: {len(tiles)} metatiles, {len(order)} chars ({len(order) * 8} bytes)")
        print(f"sprites: {len(frames)} frames x 2 directions ({len(frames) * 128} bytes)")
        for sid, size in sizes:
            print(f"screen {sid:4s} {size:4d} bytes")
        print(f"screens: {len(sizes)}, {total} bytes, average {total / len(sizes):.0f} bytes")


if __name__ == "__main__":
    main()
