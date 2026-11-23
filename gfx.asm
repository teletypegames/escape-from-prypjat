; -----------------------------------------------------------
; gfx.asm - the painted screens (gen_gfx.asm from tools/paint.py)
;
; An area (street, panel house) has two multicolor charsets, the
; upper one for the character rows above SPLIT_ROW and the lower
; one below it, a colour RAM value for every char, and a row
; table: background, multicolor 1 and 2 of each of the 25 rows.
; A raster IRQ walks a schedule built from that table: at every
; row whose colours differ from the row above, and at the split,
; it rewrites $d021-$d023 at the end of the last line before the
; row (in the right border) and $d018 at the very start of the
; row's first line, before the VIC fetches its graphics.
; A char map is RLE: GFX_RUN, count, char repeats; any other
; byte is a char.
; -----------------------------------------------------------

COL_TOP    = $0400       ; colour RAM value of every upper char code
COL_BOTTOM = $0500       ; ... and of every lower char code
FRAME_LINE = 251         ; the schedule's last entry: the next frame
GFX_RUN    = $fe         ; char map RLE: GFX_RUN, count, char

; ---- load the area of 'room' unless it is loaded already ----
!zone area_load
area_load:
        ldx room
        lda screen_area,x
        cmp area
        bne +
        rts
+       sta area
        tax
        lda area_top_charset_lo,x
        sta ptr
        lda area_top_charset_hi,x
        sta ptr+1
        lda #<(CHARSET + CHAR0 * 8)
        sta ptr2
        lda #>(CHARSET + CHAR0 * 8)
        sta ptr2+1
        lda area_top_pages,x
        tax
        jsr copy_pages
        ldx #7
        lda #$ff
-       sta CHARSET + CHAR_BLOCK * 8,x
        dex
        bpl -

        ldx area
        lda area_bottom_charset_lo,x
        sta ptr
        lda area_bottom_charset_hi,x
        sta ptr+1
        lda #<CHARSET2
        sta ptr2
        lda #>CHARSET2
        sta ptr2+1
        lda area_bottom_pages,x
        tax
        sei
        lda #CPU_ALLRAM
        sta CPUPORT
        jsr copy_pages
        lda #CPU_NORMAL
        sta CPUPORT
        cli

        ldx area
        lda area_top_colour_lo,x
        sta ptr
        lda area_top_colour_hi,x
        sta ptr+1
        ldy #0
-       lda (ptr),y
        sta COL_TOP + CHAR0,y
        iny
        cpy #256 - CHAR0
        bne -
        lda area_bottom_colour_lo,x
        sta ptr
        lda area_bottom_colour_hi,x
        sta ptr+1
        ldy #0
-       lda (ptr),y
        sta COL_BOTTOM,y
        iny
        bne -
        jmp schedule_build

; ---- the raster schedule from the area's row table ----
; Entry 0.. are the rows that change something; the last entry
; (line FRAME_LINE) sets row 0 for the next frame.
!zone schedule_build
schedule_build:
        ldx area
        lda area_rows_lo,x
        sta ptr
        lda area_rows_hi,x
        sta ptr+1
        ldy #25 * 3 - 1
-       lda (ptr),y
        sta rows_buf,y
        dey
        bpl -
        sei
        ldx #0                   ; schedule entry
        ldy #3                   ; row 1 in rows_buf
        lda #1
        sta t1
.row:   lda t1
        cmp #SPLIT_ROW
        beq .take
        lda rows_buf,y
        cmp rows_buf - 3,y
        bne .take
        lda rows_buf + 1,y
        cmp rows_buf - 2,y
        bne .take
        lda rows_buf + 2,y
        cmp rows_buf - 1,y
        beq .skip
.take:  lda t1
        asl
        asl
        asl
        clc
        adc #FIRST_LINE - 3
        sta irq_lines,x
        lda rows_buf,y
        sta irq_bg,x
        lda rows_buf + 1,y
        sta irq_mc1,x
        lda rows_buf + 2,y
        sta irq_mc2,x
        lda t1
        cmp #SPLIT_ROW
        lda #VMCSB_TOP
        bcc +
        lda #VMCSB_BOTTOM
+       sta irq_mem,x
        inx
.skip:  iny
        iny
        iny
        inc t1
        lda t1
        cmp #25
        bne .row
        lda #FRAME_LINE
        sta irq_lines,x
        lda rows_buf
        sta irq_bg,x
        lda rows_buf + 1
        sta irq_mc1,x
        lda rows_buf + 2
        sta irq_mc2,x
        lda #VMCSB_TOP
        sta irq_mem,x
        stx irq_index
        lda #FRAME_LINE
        sta RASTER
        cli
        rts

; ---- start the raster IRQ (KERNAL vector, CIA IRQs off) ----
!zone irq_init
irq_init:
        sei
        lda #$7f
        sta CIA1_ICR
        lda CIA1_ICR
        lda #<irq
        sta IRQVEC
        lda #>irq
        sta IRQVEC+1
        lda SCRCTL
        and #$7f
        sta SCRCTL
        lda #FRAME_LINE
        sta RASTER
        lda #1
        sta IRQMASK
        sta IRQFLAG
        cli
        rts

; ---- the raster IRQ: one schedule entry a call ----
!zone irq
irq:
        lda #1
        sta IRQFLAG
        ldx irq_index
        lda irq_lines,x
        cmp #FRAME_LINE
        beq .frame
        clc
        adc #2
        sta t_line
        lda irq_bg,x
        sta v_bg
        lda irq_mc1,x
        sta v_mc1
        lda irq_mc2,x
        sta v_mc2
        lda irq_mem,x
        sta v_mem
        lda t_line
-       cmp RASTER
        bne -
        ldy #6
-       dey
        bne -
        lda v_mc1
        sta BGMC1
        lda v_mc2
        sta BGMC2
        lda v_bg
        sta BG
        lda v_mem
        sta VMCSB
        inx
        bne .next
.frame: lda irq_bg,x
        sta BG
        lda irq_mc1,x
        sta BGMC1
        lda irq_mc2,x
        sta BGMC2
        lda irq_mem,x
        sta VMCSB
        lda #1
        sta frame_flag
        ldx #0
.next:  stx irq_index
        lda irq_lines,x
        sta RASTER
        jmp $ea81

; ---- draw the painted screen of 'room' (rows 2-23) ----
!zone gfx_draw
gfx_draw:
        ldx room
        lda gfx_lo,x
        sta ptr
        lda gfx_hi,x
        sta ptr+1
        lda #<(SCREEN + PLAY_ROW0 * 40)
        sta ptr2
        lda #>(SCREEN + PLAY_ROW0 * 40)
        sta ptr2+1
        lda #<(ROWS * 2 * 40)
        sta t1
        lda #>(ROWS * 2 * 40)
        sta t2
.next:  ldy #0
        lda (ptr),y
        jsr .advance
        cmp #GFX_RUN
        bne .one
        lda (ptr),y
        jsr .advance
        sta t0
        lda (ptr),y
        jsr .advance
-       jsr .put
        dec t0
        bne -
        beq .check
.one:   jsr .put
.check: lda t1
        ora t2
        bne .next

        lda #PLAY_ROW0
        sta t1
.row:   ldx t1
        lda screen_row_lo,x
        sta ptr
        sta ptr2
        lda screen_row_hi,x
        sta ptr+1
        clc
        adc #>(COLRAM - SCREEN)
        sta ptr2+1
        ldy #39
        cpx #SPLIT_ROW
        bcs .lower
-       lda (ptr),y
        tax
        lda COL_TOP,x
        sta (ptr2),y
        dey
        bpl -
        bmi .done
.lower:
-       lda (ptr),y
        tax
        lda COL_BOTTOM,x
        sta (ptr2),y
        dey
        bpl -
.done:  inc t1
        lda t1
        cmp #PLAY_ROW0 + ROWS * 2
        bne .row
        rts

.advance:
        inc ptr
        bne +
        inc ptr+1
+       rts

; store A at (ptr2), step on, count t1/t2 down; keeps A
.put:   ldy #0
        sta (ptr2),y
        inc ptr2
        bne +
        inc ptr2+1
+       ldy t1
        bne +
        dec t2
+       dec t1
        rts

; ---- the actors of 'room': the Zsuk and its driver ----
!zone actors_place
actors_place:
        ldx room
        lda screen_actors,x
        sta t0
        lda #(1 << SP_HERO_SKIN) | (1 << SP_HERO_BODY)
        sta t1
        lda t0
        and #A_ZSUK
        beq .driver
        lda t1
        ora #$f0
        sta t1
        ldx #3
-       txa
        clc
        adc #SPR_BASE + SB_ZSUK
        sta SPRPTR + SP_ZSUK,x
        lda #ZSUK_OWN
        sta SPRCOL + SP_ZSUK,x
        dex
        bpl -
        lda #ZSUK_X + SPR_X0
        sta SPRX0 + SP_ZSUK * 2
        sta SPRX0 + (SP_ZSUK + 2) * 2
        lda #ZSUK_X + SPR_X0 + 24
        sta SPRX0 + (SP_ZSUK + 1) * 2
        sta SPRX0 + (SP_ZSUK + 3) * 2
        lda #ZSUK_Y + SPR_Y0
        sta SPRX0 + SP_ZSUK * 2 + 1
        sta SPRX0 + (SP_ZSUK + 1) * 2 + 1
        lda #ZSUK_Y + SPR_Y0 + 21
        sta SPRX0 + (SP_ZSUK + 2) * 2 + 1
        sta SPRX0 + (SP_ZSUK + 3) * 2 + 1
.driver:
        lda t0
        and #A_DRIVER
        beq .done
        lda t1
        ora #(1 << SP_DRIVER_SKIN) | (1 << SP_DRIVER_BODY)
        sta t1
        lda #SPR_BASE + SB_DRIVER_SKIN
        sta SPRPTR + SP_DRIVER_SKIN
        lda #SPR_BASE + SB_DRIVER_BODY
        sta SPRPTR + SP_DRIVER_BODY
        lda #SKIN
        sta SPRCOL + SP_DRIVER_SKIN
        lda #DRIVER_OWN
        sta SPRCOL + SP_DRIVER_BODY
        lda #DRIVER_X + SPR_X0
        sta SPRX0 + SP_DRIVER_SKIN * 2
        sta SPRX0 + SP_DRIVER_BODY * 2
        lda #DRIVER_Y + SPR_Y0
        sta SPRX0 + SP_DRIVER_SKIN * 2 + 1
        sta SPRX0 + SP_DRIVER_BODY * 2 + 1
.done:  lda t1
        sta SPR_EN
        rts
