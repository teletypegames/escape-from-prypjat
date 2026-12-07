; -----------------------------------------------------------
; main.asm - ESCAPE FROM PRYPJAT for the C64
;   an action platformer in the evacuated town: the hero walks
;   the streets and climbs the houses for the parts of the
;   broken Zsuk van, while its driver waits beside it
;
; Files:
;   defs.asm         - registers, constants, zero page
;   room.asm         - screens: links, doors, collision, tile lookup
;   gfx.asm          - painted screens: area charsets, raster splits,
;                      the driver
;   hero.asm         - the hero: joystick, physics, ladders, doors
;   hud.asm          - the top two rows: title, place, dosimeter
;   areas.asm        - char maps, character and row colours of the
;                      areas, pulling in the charsets and sprites
;   gfx/*.asm        - charsets and sprites: WarpEngine Paint exports
;                      of assets_src/*.aseprite
;   gen_screens.asm  - collision, links, doors (tools/mkdata.py)
;
; Build: make (assembles the PRG, writes the D64)
; Test switches (acme -D):
;   START=<screen>   the screen the hero starts on
;   SCRIPT=<n>       drive the joystick from script n (tests)
; -----------------------------------------------------------

!ifndef START { START = 0 }
!ifndef SCRIPT { SCRIPT = 0 }
!ifndef START_X { START_X = 80 }
!ifndef START_Y { START_Y = PLAY_BOTTOM - 16 - HERO_H }

* = $0801

; ---- BASIC stub: 10 SYS 2064 ----
!byte $0c, $08, $0a, $00, $9e
!byte $32, $30, $36, $34
!byte $00, $00, $00

* = $0810

!source "defs.asm"

!zone start
start:
        lda #CPU_NORMAL
        sta CPUPORT
        jsr init_video
        jsr hud_draw
        lda #$ff
        sta area
        jsr irq_init
        lda #START
        sta room
        jsr room_enter
        jsr hero_init
!if SCRIPT > 0 {
        jsr script_init
}

!zone main_loop
main_loop:
-       lda frame_flag
        beq -
        lda #0
        sta frame_flag
        jsr read_joystick
        jsr hero_update
        jsr hero_place
        inc tick
        jmp main_loop

; ---- joystick 2, active high, with the newly pressed bits ----
!zone read_joystick
read_joystick:
!if SCRIPT > 0 {
        jsr script_step
} else {
        lda CIA1_PA
        eor #$ff
        and #$1f
}
        sta joy
        eor joy_old
        and joy
        sta joy_new
        lda joy
        sta joy_old
        rts

; ---- VIC bank 3, charset, sprites, an empty screen ----
!zone init_video
init_video:
        lda #C_BORDER
        sta BORDER
        lda #C_BG
        sta BG
        sei
        lda #CPU_CHARROM
        sta CPUPORT
        ldx #0
-       lda $d000,x
        sta CHARSET,x
        lda $d100,x
        sta CHARSET+$100,x
        inx
        bne -
        lda #CPU_ALLRAM
        sta CPUPORT
        lda #<sprite_data
        sta ptr
        lda #>sprite_data
        sta ptr+1
        lda #<SPRITES
        sta ptr2
        lda #>SPRITES
        sta ptr2+1
        ldx #(SPRITE_BLOCKS * 64 + 255) / 256
        jsr copy_pages
        lda #CPU_NORMAL
        sta CPUPORT
        cli

        lda CIA2_PA
        and #%11111100
        sta CIA2_PA
        lda #VMCSB_TOP
        sta VMCSB
        lda #%00011000           ; multicolor chars, 40 columns
        sta SCRCTL2

        ldx #0
-       lda #32
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #C_HUD
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -

        lda #SPR_MC_MASK         ; the bodies multicolor, the skins hires
        sta SPRMCEN
        lda #SPR_MC1
        sta SPRMC1
        lda #SPR_MC2
        sta SPRMC2
        lda #SKIN
        sta SPRCOL + SP_HERO_SKIN
        sta SPRCOL + SP_DRIVER_SKIN
        lda #HERO_TOP
        sta SPRCOL + SP_HERO_UPPER
        lda #HERO_BOTTOM
        sta SPRCOL + SP_HERO_LOWER
        lda #DRIVER_TOP
        sta SPRCOL + SP_DRIVER_UPPER
        lda #DRIVER_BOTTOM
        sta SPRCOL + SP_DRIVER_LOWER
        rts

; ---- copy X pages from (ptr) to (ptr2) ----
!zone copy_pages
copy_pages:
        ldy #0
-       lda (ptr),y
        sta (ptr2),y
        iny
        bne -
        inc ptr+1
        inc ptr2+1
        dex
        bne -
        rts

!if SCRIPT > 0 {
!source "script.asm"
}
!source "room.asm"
!source "gfx.asm"
!source "hero.asm"
!source "hud.asm"
!source "areas.asm"
!source "gen_screens.asm"

room_map:
        !fill COLS * ROWS, 0
rows_buf:
        !fill 25 * 3, 0
screen_row_lo:
        !for r, 0, 24 { !byte <(SCREEN + r * 40) }
screen_row_hi:
        !for r, 0, 24 { !byte >(SCREEN + r * 40) }
row20:
        !for r, 0, ROWS - 1 { !byte r * COLS }
program_end:
!if program_end > SCREEN { !error "the program runs into the screen" }
