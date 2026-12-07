; -----------------------------------------------------------
; defs.asm - hardware registers, constants, zero page
; included first by main.asm
; -----------------------------------------------------------

; ---- hardware registers ----
CPUPORT = $01            ; 6510 port: ROM/RAM banking
SPRX0   = $d000          ; sprite 0 x
SPRY0   = $d001          ; sprite 0 y
SPRMSB  = $d010          ; 9th x bit of each sprite
RASTER  = $d012          ; current raster line
SCRCTL  = $d011          ; control 1: raster bit 8, y-scroll
SPR_EN  = $d015          ; sprite enable bits
SCRCTL2 = $d016          ; control 2: multicolor mode, x-scroll
VMCSB   = $d018          ; screen + charset base inside the VIC bank
IRQFLAG = $d019          ; VIC interrupt flags (write 1 to ack)
IRQMASK = $d01a          ; VIC interrupt enable
SPRMCEN = $d01c          ; sprite multicolor enable
BORDER  = $d020          ; border color
BG      = $d021          ; background color
BGMC1   = $d022          ; char multicolor 1
BGMC2   = $d023          ; char multicolor 2
SPRMC1  = $d025          ; sprite multicolor 1
SPRMC2  = $d026          ; sprite multicolor 2
SPRCOL  = $d027          ; sprite colors, 8 registers
CIA1_ICR = $dc0d         ; CIA1 interrupt control
IRQVEC  = $0314          ; KERNAL IRQ vector (KERNAL in)
COLRAM  = $d800          ; color RAM
CIA1_PA = $dc00          ; joystick 2 (active low)
CIA2_PA = $dd00          ; VIC bank in bits 0-1 (inverted)

; ---- memory map ----
; BASIC is banked out, the KERNAL stays in for disk loads.
; The VIC looks at bank 3 ($c000-$ffff); it sees the RAM under
; the I/O area and the KERNAL, so the sprites live there.
;   $0801-$bfff  the program and its data
;   $c000-$c3ff  screen
;   $c800-$cfff  upper charset: ROM font (0-63), the area's sky
;                and skyline chars (64-), full block (255)
;   $d000-$d7ff  lower charset: the area's ground chars, a blank
;                at 32 for the last row
;   $d800-$e5ff  sprites (blocks 96-): hero, driver
; The screen switches from the upper to the lower charset at
; character row SPLIT_ROW (raster IRQ, gfx.asm).
SCREEN    = $c000
CHARSET   = $c800
CHARSET2  = $d000
SPRPTR    = SCREEN + $3f8
SPRITES   = $d800
SPR_BASE  = (SPRITES - $c000) / 64
CHAR_BLOCK = 255         ; the full block of the HUD bar
VMCSB_TOP = %00000010    ; screen at +$0000, charset at +$0800
VMCSB_BOTTOM = %00000100 ; screen at +$0000, charset at +$1000
SPLIT_ROW = 13
FIRST_LINE = $33         ; raster line of character row 0 (y-scroll 3)

; ---- sprites (lower numbers are drawn in front) ----
; A character is three sprites: a hires skin layer over the upper
; multicolor sprite (rows 0-20), and the lower one (rows 21-31).
SP_HERO_SKIN = 0
SP_HERO_UPPER = 1
SP_HERO_LOWER = 2
SP_DRIVER_SKIN = 3
SP_DRIVER_UPPER = 4
SP_DRIVER_LOWER = 5
SPR_MC_MASK = (1 << SP_HERO_UPPER) | (1 << SP_HERO_LOWER) | (1 << SP_DRIVER_UPPER) | (1 << SP_DRIVER_LOWER)
UPPER_H    = 21          ; rows of the upper sprite
DRIVER_X   = 196         ; screen pixels
DRIVER_Y   = 144

CPU_NORMAL = $36         ; BASIC out, KERNAL + I/O in
CPU_CHARROM = $33        ; the char ROM at $d000 for the CPU
CPU_ALLRAM = $34         ; RAM everywhere (I/O out)

; ---- play field ----
COLS       = 20          ; metatiles a row
ROWS       = 11          ; metatile rows
PLAY_ROW0  = 2           ; screen row of metatile row 0
PLAY_TOP   = PLAY_ROW0 * 8            ; first pixel row (16)
PLAY_BOTTOM = PLAY_TOP + ROWS * 16    ; first row below (192)
HERO_H     = 32          ; the characters' height (two sprites)
EDGE_RIGHT = 296         ; x where the right neighbour starts
SPR_X0     = 24          ; screen x 0 in sprite coordinates
SPR_Y0     = 50          ; screen y 0 in sprite coordinates
PROBE_L    = 8           ; the hero's body inside the sprite
PROBE_R    = 17
PROBE_C    = 12
PROBE_MID  = 16          ; a row in the middle of the body
PROBE_DOOR = HERO_H - 12 ; a row where a door tile is
JUMP_SPEED = 6           ; initial upward speed (pixels/frame)
MAX_FALL   = 4

; ---- tile flags (tile_flags) ----
F_SOLID    = 1
F_PLATFORM = 2
F_LADDER   = 4
F_DOOR     = 8
F_STAIR_R  = 16          ; a stair rising to the right (/)
F_STAIR_L  = 32          ; a stair rising to the left (\)
STAIR_SNAP = 3           ; the most a stair may move the feet a frame
; Screens above each other overlap by one tile row: a point at y
; on the lower screen is at y + OVERLAP_Y on the upper one.
OVERLAP_Y  = (ROWS - 1) * 16
STAIR_UP_Y = HERO_H      ; feet above this on a stair: the screen above
STAIR_DOWN_Y = PLAY_BOTTOM - 6 ; feet below this: the screen below

; ---- joystick bits (active high after inversion) ----
J_UP    = 1
J_DOWN  = 2
J_LEFT  = 4
J_RIGHT = 8
J_FIRE  = 16

; ---- hero ----
ST_GROUND = 0
ST_AIR    = 1
ST_CLIMB  = 2
FR_STAND  = 0
FR_WALK1  = 1
FR_WALK2  = 2
FR_JUMP   = 3
FR_CLIMB1 = 4
FR_CLIMB2 = 5

; ---- colors ----
C_BORDER = 0
C_BG     = 11
C_HUD    = 1
C_BAR    = 5
C_HERO   = 1

; ---- zero page ($10-$3f: BASIC's, free with BASIC out) ----
ptr       = $fb          ; general pointer
ptr2      = $fd          ; second pointer
hero_xl   = $10          ; hero x (9 bits), left edge of the sprite box
hero_xh   = $11
hero_y    = $12          ; hero y, top of the sprite box
hero_vy   = $13          ; vertical speed, signed
hero_dir  = $14          ; 0 right, 1 left
hero_state = $15
hero_frame = $16
anim      = $17
joy       = $18          ; joystick, active high
joy_old   = $19
joy_new   = $1a          ; bits pressed this frame
room      = $1b          ; current screen
tick      = $1c
px_l      = $1d          ; probe point
px_h      = $1e
py        = $1f
t0        = $20
t1        = $21
t2        = $22
old_feet  = $23
moved     = $24
dose      = $25          ; dosimeter, 0-80 (bar of 10 chars)
t3        = $26
room_left = $28          ; links of the current screen ($ff: none)
room_right = $29
room_up   = $2a
room_down = $2b
door_count = $2c
doors     = $2d          ; col, target, target col; up to 4 doors
area      = $39          ; the loaded area ($ff: none)
script_lo = $3a
script_hi = $3b
script_left = $3c
v_bg      = $40          ; the IRQ's next values, preloaded
v_mc1     = $41
v_mc2     = $42
v_mem     = $43
t_line    = $44
irq_index = $3e          ; next entry of the raster schedule
frame_flag = $3f         ; set by the bottom IRQ once a frame
; the raster schedule of the area: lines, then the registers
irq_lines = $0340        ; 26 bytes
irq_bg    = $035a
irq_mc1   = $0374
irq_mc2   = $038e
irq_mem   = $03a8
