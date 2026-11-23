; -----------------------------------------------------------
; hud.asm - the top two rows: the title, the place, and the
; dosimeter bar (10 cells, a cell 8 units of dose)
; -----------------------------------------------------------

HUD_NAME = SCREEN + 27
HUD_BAR  = SCREEN + 40 + 6
BAR_CELLS = 10

!zone hud_draw
hud_draw:
        ldx #hud_title_end - hud_title - 1
-       lda hud_title,x
        sta SCREEN + 1,x
        dex
        bpl -
        ldx #hud_dose_end - hud_dose - 1
-       lda hud_dose,x
        sta SCREEN + 41,x
        dex
        bpl -
        ldx #BAR_CELLS - 1
        lda #C_BAR
-       sta COLRAM + 46,x
        dex
        bpl -
        lda #0
        sta dose

; ---- the bar from 'dose' ----
!zone hud_bar
hud_bar:
        lda dose
        lsr
        lsr
        lsr
        sta t0
        ldx #0
-       lda #CHAR_BLOCK
        cpx t0
        bcc +
        lda #46
+       sta HUD_BAR,x
        inx
        cpx #BAR_CELLS
        bne -
        rts

; ---- the name of the current screen ----
!zone hud_place
hud_place:
        lda room
        asl
        asl
        sta t0
        asl
        adc t0
        tax
        ldy #0
-       lda screen_names,x
        sta HUD_NAME,y
        inx
        iny
        cpy #12
        bne -
        rts

hud_title:
        !scr "escape from prypjat"
hud_title_end:
hud_dose:
        !scr "doz:"
hud_dose_end:
