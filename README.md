# Escape from Prypjat

An action platformer for the Commodore 64, set in the evacuated town. The Zsuk
van broke down in the zone; its driver waits beside it while you search the
streets and the houses for the parts that get you out.

Project page (design, city map, memory budget):
https://wiki.teletypegames.org/projects/escape-from-prypjat

**State: prototype.** Five screens of the city map (the Zsuk, two street
screens, and the panel house stairwell over two screens: unplastered brick,
scrawled concrete, padded flat doors, flights of stairs in side view),
painted in multicolor with raster colour splits; walking, jumping, stairs,
one-way platforms, ladders, doors, screen-to-screen travel and the HUD. No enemies, parts,
dosimeter or sound yet.

## Controls

Joystick in port 2: left/right walk (up and down stairs too); up climbs a
ladder, opens a door or jumps (in this order); down climbs down a ladder.

Stairs are the tiles `/` and `\`: the feet follow their slope. Screens above
each other overlap by one tile row (row 0 of the lower one is row 10 of the
upper one), so a flight runs on across the edge.

## Build

```sh
make          # escape-from-prypjat.prg and the disk escape-from-prypjat.d64
make run      # the disk in VICE (x64sc)
make shots    # screenshots of every screen and test script into shots/
make data     # regenerate gen_*.asm (python3; the painter also Pillow + numpy:
              #   python3 -m venv .venv && .venv/bin/pip install -r tools/requirements.txt)
```

Needs ACME and a disk tool: `cc1541` (the CI builder image) or VICE's `c1541`.
The release is the `.d64` (`.woodpecker.yaml`: `media: d64`, WarpEngine 5.8+).

## Layout

| File | |
|---|---|
| `main.asm` | start, VIC bank 3, main loop, joystick |
| `defs.asm` | registers, memory map, constants, zero page |
| `room.asm` | screens: links, doors, collision map, tile lookup |
| `gfx.asm` | painted screens: area charsets, char maps, raster splits, the Zsuk and the driver |
| `hero.asm` | walking, jumping, ladders, doors, screen edges |
| `hud.asm` | title, place name, dosimeter bar |
| `script.asm` | recorded joystick for the test scripts (`-DSCRIPT=n`) |
| `data/tiles.txt` | the collision metatiles and their flags |
| `data/sprites.txt` | the hero and the driver, frame by frame |
| `data/screens.txt` | the screens: 20x11 collision tiles, links, doors, props, actors |
| `tools/mkdata.py` | collision layer -> `gen_screens.asm` |
| `tools/paint.py` | paints every screen (area themes, tile art, props), fits it to the VIC-II, reduces each area to two charsets -> `gen_gfx.asm`, previews `shots/paint_*.png`; also the sprites |
| `tools/c64img.py` | the multicolor screen model: per-row colours, one own colour a cell |
| `tools/sprites.py` | `data/sprites.txt` -> sprite bytes, and the preview sheet |
| `tools/mockup.py` | the free-hand art mockups (`shots/mockup_*.png`) and shared drawing helpers |

The generated `gen_*.asm` files are committed, because the CI builder image has
no Python. Graphics changes go in only after a screenshot (`make shots`) was
approved.

## Graphics

Multicolor character mode. An area (street, panel house) has two charsets: the
upper one for the sky and skyline (rows 2-12), the lower one for the ground
(rows 13-23); a raster IRQ switches between them and sets the background and
both multicolours of every character row, so the sky is a dithered gradient.
Each cell adds one colour of its own (0-7). The painter draws each screen in
layers and then merges the rarest, most similar characters until an area fits
(190 upper, 250 lower); props marked important (signs, the town sign) are kept.
Objects (props, the building, the Zsuk, flights of stairs, landings, doors)
are drawn on a layer of their own and composited with a black outline and a
shadow: outdoors cast to the lower right (the sun sets in the west) plus a
contact shadow on the road, indoors straight down from the bulb.
Characters are 24x32 pixels, three sprites each: an upper and a lower
multicolor sprite (each with its own colour: jacket and jeans, leather
jacket and trousers) and a hires skin layer over the upper one for the face
and hands. They are ASCII art in `data/sprites.txt` (`tools/sprites.py`
writes an enlarged sheet, `shots/sprites.png`); the tool adds a black
outline around each figure and a ground shadow under the feet. The Zsuk is painted into the
background of U03.

A screen is stored as its collision layer (four links, doors, RLE metatiles,
about 60 bytes) and its char map (RLE, 600-800 bytes).
