; -----------------------------------------------------------
; main.asm - ESCAPE FROM PRYPJAT for the C64
;   an action platformer in the evacuated town: the hero walks
;   the streets and climbs the houses for the parts of the
;   broken Zsuk van, while its driver waits beside it
;
; Files:
;   defs.asm         - registers, constants, zero page
;   room.asm         - screens: decode, draw, tile lookup
;   hero.asm         - the hero: joystick, physics, ladders, doors
;   hud.asm          - the top two rows: title, place, dosimeter
;   gen_gfx.asm      - tiles + sprites (tools/mkdata.py)
;   gen_screens.asm  - the screens (tools/mkdata.py)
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
        lda #START
        sta room
        jsr room_enter
        jsr hero_init
!if SCRIPT > 0 {
        jsr script_init
}

!zone main_loop
main_loop:
-       lda RASTER
        cmp #251
        bne -
        jsr read_joystick
        jsr hero_update
        jsr hero_place
        inc tick
-       lda RASTER
        cmp #251
        beq -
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
        lda #<hero_sprites
        sta ptr
        lda #>hero_sprites
        sta ptr+1
        lda #<SPRITES
        sta ptr2
        lda #>SPRITES
        sta ptr2+1
        ldx #(HERO_FRAMES * 2 * 64 + 255) / 256
        jsr copy_pages
        lda #CPU_NORMAL
        sta CPUPORT
        cli

        lda #<tile_charset
        sta ptr
        lda #>tile_charset
        sta ptr+1
        lda #<(CHARSET + 64 * 8)
        sta ptr2
        lda #>(CHARSET + 64 * 8)
        sta ptr2+1
        ldx #(TILE_CHARS * 8 + 255) / 256
        jsr copy_pages
        ldx #7
        lda #$ff
-       sta CHARSET + CHAR_BLOCK * 8,x
        dex
        bpl -

        lda CIA2_PA
        and #%11111100
        sta CIA2_PA
        lda #VMCSB_VAL
        sta VMCSB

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

        lda #1
        sta SPR_EN
        lda #0
        sta SPRMCEN
        lda #C_HERO
        sta SPRCOL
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
!source "hero.asm"
!source "hud.asm"
!source "gen_gfx.asm"
!source "gen_screens.asm"

room_map:
        !fill COLS * ROWS, 0
row20:
        !for r, 0, ROWS - 1 { !byte r * COLS }
play_row_lo:
        !for r, 0, ROWS - 1 { !byte <(SCREEN + (PLAY_ROW0 + r * 2) * 40) }
play_row_hi:
        !for r, 0, ROWS - 1 { !byte >(SCREEN + (PLAY_ROW0 + r * 2) * 40) }
program_end:
!if program_end > SCREEN { !error "the program runs into the screen" }
