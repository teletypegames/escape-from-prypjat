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
SPR_EN  = $d015          ; sprite enable bits
VMCSB   = $d018          ; screen + charset base inside the VIC bank
SPRMCEN = $d01c          ; sprite multicolor enable
BORDER  = $d020          ; border color
BG      = $d021          ; background color
SPRCOL  = $d027          ; sprite colors, 8 registers
COLRAM  = $d800          ; color RAM
CIA1_PA = $dc00          ; joystick 2 (active low)
CIA2_PA = $dd00          ; VIC bank in bits 0-1 (inverted)

; ---- memory map ----
; BASIC is banked out, the KERNAL stays in for disk loads.
; The VIC looks at bank 3 ($c000-$ffff); it sees the RAM under
; the I/O area and the KERNAL, so the sprites live there.
;   $0801-$bfff  the program and its data
;   $c000-$c3ff  screen
;   $c800-$cfff  charset: ROM font (0-63), full block (127),
;                the tile chars from 64 up
;   $d800-       hero sprites (blocks 96-)
SCREEN    = $c000
CHARSET   = $c800
SPRPTR    = SCREEN + $3f8
SPRITES   = $d800
HERO_BLOCK = (SPRITES - $c000) / 64
CHAR_BLOCK = 127         ; the full block of the HUD bar
VMCSB_VAL = %00000010    ; screen at +$0000, charset at +$0800

CPU_NORMAL = $36         ; BASIC out, KERNAL + I/O in
CPU_CHARROM = $33        ; the char ROM at $d000 for the CPU
CPU_ALLRAM = $34         ; RAM everywhere (I/O out)

; ---- play field ----
COLS       = 20          ; metatiles a row
ROWS       = 11          ; metatile rows
PLAY_ROW0  = 2           ; screen row of metatile row 0
PLAY_TOP   = PLAY_ROW0 * 8            ; first pixel row (16)
PLAY_BOTTOM = PLAY_TOP + ROWS * 16    ; first row below (192)
HERO_H     = 21          ; sprite height
EDGE_RIGHT = 296         ; x where the right neighbour starts
SPR_X0     = 24          ; screen x 0 in sprite coordinates
SPR_Y0     = 50          ; screen y 0 in sprite coordinates
PROBE_L    = 8           ; the hero's body inside the sprite
PROBE_R    = 13
PROBE_C    = 11
JUMP_SPEED = 6           ; initial upward speed (pixels/frame)
MAX_FALL   = 4

; ---- tile flags (tile_flags) ----
F_SOLID    = 1
F_PLATFORM = 2
F_LADDER   = 4
F_DOOR     = 8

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
room_left = $28          ; links of the current screen ($ff: none)
room_right = $29
room_up   = $2a
room_down = $2b
door_count = $2c
doors     = $2d          ; col, target, target col; up to 4 doors
script_lo = $3a
script_hi = $3b
script_left = $3c
