; -----------------------------------------------------------
; room.asm - the screens: header, collision map, tile lookup
;
; A screen (gen_screens.asm): four links (left, right, up,
; down; $ff = none), the door count, three bytes a door (col,
; target screen, target col), then the 20x11 metatiles as RLE:
; a byte >= $80 repeats the next byte (byte - $80 + 2) times.
; -----------------------------------------------------------

; ---- load screen 'room': links, doors, map; draw it ----
!zone room_enter
room_enter:
        ldx room
        lda screen_lo,x
        sta ptr
        lda screen_hi,x
        sta ptr+1
        ldy #0
-       lda (ptr),y
        sta room_left,y
        iny
        cpy #5
        bne -
        lda door_count
        sta t0
        asl
        adc t0
        sta t0
        ldx #0
-       cpx t0
        beq +
        lda (ptr),y
        sta doors,x
        iny
        inx
        bne -
+       tya
        clc
        adc ptr
        sta ptr
        bcc +
        inc ptr+1
+       jsr room_decode
        jsr area_load
        jsr gfx_draw
        jsr actors_place
        jmp hud_place

; ---- RLE (ptr) -> room_map ----
!zone room_decode
room_decode:
        ldx #0
        ldy #0
.next:  lda (ptr),y
        iny
        bne +
        inc ptr+1
+       cmp #$80
        bcc .single
        and #$7f
        clc
        adc #2
        sta t0
        lda (ptr),y
        iny
        bne .fill
        inc ptr+1
.fill:  sta room_map,x
        inx
        dec t0
        bne .fill
        beq .check
.single:
        sta room_map,x
        inx
.check: cpx #COLS * ROWS
        bcc .next
        rts

; ---- flags of the tile under (px, py); A = flags, t0 = tile ----
; Above the play field there is nothing; below it is floor,
; unless the screen has a neighbour down there.
!zone tile_at
tile_at:
        lda py
        cmp #PLAY_TOP
        bcc .none
        cmp #PLAY_BOTTOM
        bcs .below
        sec
        sbc #PLAY_TOP
        lsr
        lsr
        lsr
        lsr
        tax
        lda px_h
        cmp #2
        bcs .none
        lsr
        lda px_l
        ror
        lsr
        lsr
        lsr
        cmp #COLS
        bcs .none
        clc
        adc row20,x
        tax
        lda room_map,x
        sta t0
        tax
        lda tile_flags,x
        rts
.below: lda room_down
        cmp #$ff
        bne .none
        lda #F_SOLID
        rts
.none:  lda #0
        sta t0
        rts

; ---- can the hero stand on the tile under (px, py)? C = yes ----
; Solid ground and platforms carry him, and so does the top
; rung of a ladder (a ladder tile with no ladder above it).
!zone supports
supports:
        jsr tile_at
        and #F_SOLID | F_PLATFORM
        bne .yes
        lda t0
        tax
        lda tile_flags,x
        and #F_LADDER
        beq .no
        lda py
        cmp #PLAY_TOP + 16
        bcc .yes
        sec
        sbc #16
        sta py
        jsr tile_at
        php
        lda py
        clc
        adc #16
        sta py
        plp
        and #F_LADDER
        bne .no
.yes:   sec
        rts
.no:    clc
        rts
