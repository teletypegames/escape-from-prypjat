# Escape from Prypjat

An action platformer for the Commodore 64, set in the evacuated town. The Zsuk
van broke down in the zone; its driver waits beside it while you search the
streets and the houses for the parts that get you out.

Project page (design, city map, memory budget):
https://wiki.teletypegames.org/projects/escape-from-prypjat

**State: prototype 0.1.** Five screens of the city map (the Zsuk, two street
screens, the panel house stairwell and its second floor), walking, jumping,
one-way platforms, ladders, doors, screen-to-screen travel and the HUD. No
enemies, parts, dosimeter or sound yet.

## Controls

Joystick in port 2: left/right walk; up climbs a ladder, opens a door or jumps
(in this order); down climbs down a ladder.

## Build

```sh
make          # escape-from-prypjat.prg and the disk escape-from-prypjat.d64
make run      # the disk in VICE (x64sc)
make shots    # screenshots of every screen and test script into shots/
make data     # regenerate gen_*.asm from data/ (python3)
```

Needs ACME and a disk tool: `cc1541` (the CI builder image) or VICE's `c1541`.
The release is the `.d64` (`.woodpecker.yaml`: `media: d64`, WarpEngine 5.8+).

## Layout

| File | |
|---|---|
| `main.asm` | start, VIC bank 3, main loop, joystick |
| `defs.asm` | registers, memory map, constants, zero page |
| `room.asm` | screens: header, RLE decode, drawing, tile lookup |
| `hero.asm` | walking, jumping, ladders, doors, screen edges |
| `hud.asm` | title, place name, dosimeter bar |
| `script.asm` | recorded joystick for the test scripts (`-DSCRIPT=n`) |
| `data/tiles.txt` | 16x16 metatiles as ASCII art, with colour and flags |
| `data/sprites.txt` | the hero's frames (mirrored by the tool) |
| `data/screens.txt` | the screens: 20x11 metatiles, links, doors |
| `tools/mkdata.py` | data/ -> `gen_gfx.asm`, `gen_screens.asm`; prints the screen sizes |

The generated `gen_*.asm` files are committed, because the CI builder image has
no Python. Graphics changes go in only after a screenshot (`make shots`) was
approved.

A screen is stored as four links, its doors and RLE-packed metatiles: the five
screens take 380 bytes, 76 on average (the budget on the wiki assumed 100-150).
