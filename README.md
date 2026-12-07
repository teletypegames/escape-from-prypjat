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
make data     # regenerate gen_screens.asm (python3)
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
| `data/screens.txt` | the screens: 20x11 collision tiles, links, doors, props, actors |
| `tools/mkdata.py` | collision layer -> `gen_screens.asm` |
| `areas.asm` | tables of the areas and the sprites; pulls in their Paint exports |
| `assets_src/*.aseprite` | WarpEngine Paint sources: an area a screen set (a frame per screen), the sprites |
| `gfx/*.asm` | their Paint exports (`warpengine-paint export`), never edited by hand |

The generated `gen_screens.asm` is committed, because the CI builder image has
no Python. Graphics changes go in only after a screenshot (`make shots`) was
approved.

## Graphics

Multicolor character mode. An area (street, panel house) has two charsets: the
upper one for the sky and skyline (rows 2-12), the lower one for the ground
(rows 13-23); a raster IRQ switches between them and sets the background and
both multicolours of every character row, so the sky is a dithered gradient.
Each character has one colour of its own (0-7). An area fits in 190 upper and
250 lower characters. Objects (props, the building, the Zsuk, flights of
stairs, landings, doors) have a black outline and a shadow: outdoors cast to
the lower right (the sun sets in the west) plus a contact shadow on the road,
indoors straight down from the bulb.
Characters are 24x32 pixels, three sprites each: an upper and a lower
multicolor sprite (each with its own colour: jacket and jeans, leather
jacket and trousers) and a hires skin layer over the upper one for the face
and hands, with a black outline around each figure and a ground shadow under
the feet. The Zsuk is painted into the background of U03.

The areas (`area_street`, `area_panel`: a screen set, one frame a screen,
160x200 at 2:1) and the sprites (`hero_*`, `driver_*`) are indexed
`.aseprite` files in `assets_src/`, exported by WarpEngine Paint into `gfx/`
(`warpengine-paint export`; `warpengine-paint check` must pass, the CI runs
it too). An area's `we.paint.json` entry holds its bands (rows 0-1 for the
HUD, the upper charset from code 64 for rows 2-12, the lower one for rows
13-24) and the background, $D022 and $D023 of every character row; the
export writes the charsets, the colour of every character, the row table
and the char map of every screen. Screens of one area share its charsets:
a new screen is a new frame.

A screen is stored as its collision layer (four links, doors, RLE metatiles,
about 60 bytes) and its char map (RLE, 600-800 bytes).
