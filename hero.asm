; -----------------------------------------------------------
; hero.asm - the hero: walking, jumping, ladders, doors and
; the screen edges
;
; hero_x/hero_y is the top left corner of his 24x21 sprite box
; in screen pixels; his body is the columns PROBE_L..PROBE_R,
; his feet the last row. Up climbs a ladder, opens a door, or
; jumps, in this order; down climbs down a ladder.
; -----------------------------------------------------------

!zone hero_init
hero_init:
        lda #<START_X
        sta hero_xl
        lda #>START_X
        sta hero_xh
        lda #START_Y
        sta hero_y
        lda #0
        sta hero_vy
        sta hero_dir
        sta anim
        lda #ST_GROUND
        sta hero_state
        rts

!zone hero_update
hero_update:
        lda #0
        sta moved
        lda hero_state
        cmp #ST_CLIMB
        bne +
        jmp climb_update
+       jsr walk
        jsr try_up_down
        lda hero_state
        cmp #ST_GROUND
        bne +
        jsr stairs_follow
        bcs .stairs
        jsr check_support
.stairs:
        jmp hero_animate
+       cmp #ST_AIR
        bne +
        jsr fall
+       jmp hero_animate

; ---- px = hero_x + A ----
!zone probe_x
probe_x:
        clc
        adc hero_xl
        sta px_l
        lda hero_xh
        adc #0
        sta px_h
        rts

; ---- py = hero_y + A ----
!zone probe_y
probe_y:
        clc
        adc hero_y
        sta py
        rts

; ---- left/right, with walls and the screen edges ----
!zone walk
walk:
        lda joy
        and #J_LEFT
        beq .right
        lda #1
        sta hero_dir
        lda hero_xh
        ora hero_xl
        bne .left_step
        ldx room_left
        cpx #$ff
        beq .done
        stx room
        jsr room_enter
        lda #<EDGE_RIGHT
        sta hero_xl
        lda #>EDGE_RIGHT
        sta hero_xh
        rts
.left_step:
        lda #PROBE_L - 1
        jsr probe_x
        jsr wall_at
        bcs .done
        lda hero_xl
        bne +
        dec hero_xh
+       dec hero_xl
        inc moved
.done:  rts
.right: lda joy
        and #J_RIGHT
        beq .done
        lda #0
        sta hero_dir
        lda hero_xh
        beq .right_step
        lda hero_xl
        cmp #<EDGE_RIGHT
        bcc .right_step
        ldx room_right
        cpx #$ff
        beq .done
        stx room
        jsr room_enter
        lda #0
        sta hero_xl
        sta hero_xh
        rts
.right_step:
        lda #PROBE_R + 1
        jsr probe_x
        jsr wall_at
        bcs .done
        inc hero_xl
        bne +
        inc hero_xh
+       inc moved
        rts

; ---- C = a solid tile at px beside the body ----
!zone wall_at
wall_at:
        lda #3
        jsr probe_y
        jsr tile_at
        and #F_SOLID
        bne .wall
        lda #HERO_H - 3
        jsr probe_y
        jsr tile_at
        and #F_SOLID
        bne .wall
        clc
        rts
.wall:  sec
        rts

; ---- up: ladder, door or jump; down: onto a ladder ----
!zone try_up_down
try_up_down:
        lda #PROBE_C
        jsr probe_x
        lda joy
        and #J_UP
        beq .down
        lda #PROBE_MID
        jsr probe_y
        jsr tile_at
        and #F_LADDER
        beq .door
        jmp start_climb
.door:  lda hero_state
        cmp #ST_GROUND
        bne .rts
        lda joy_new
        and #J_UP
        beq .rts
        lda #PROBE_DOOR
        jsr probe_y
        jsr tile_at
        and #F_DOOR
        beq .jump
        jmp enter_door
.jump:  lda #(-JUMP_SPEED) & $ff
        sta hero_vy
        lda #ST_AIR
        sta hero_state
        rts
.down:  lda joy
        and #J_DOWN
        beq .rts
        lda hero_state
        cmp #ST_GROUND
        bne .rts
        lda #HERO_H
        jsr probe_y
        jsr tile_at
        and #F_LADDER
        beq .rts
        jsr start_climb
        inc hero_y
.rts:   rts

; ---- onto the ladder under px: centre the body on it ----
!zone start_climb
start_climb:
        lda #ST_CLIMB
        sta hero_state
        lda #0
        sta hero_vy
        lda px_l
        and #$f0
        sec
        sbc #PROBE_C - 8
        sta hero_xl
        lda px_h
        sbc #0
        sta hero_xh
        rts

; ---- through the door under px into its target screen ----
!zone enter_door
enter_door:
        lda px_h
        lsr
        lda px_l
        ror
        lsr
        lsr
        lsr
        sta t1
        ldx #0
        ldy door_count
        beq .none
-       lda doors,x
        cmp t1
        beq .found
        inx
        inx
        inx
        dey
        bne -
.none:  rts
.found: lda doors+2,x
        pha
        lda doors+1,x
        sta room
        jsr room_enter
        lda #0
        sta hero_xh
        pla
        asl
        asl
        asl
        asl
        rol hero_xh
        sec
        sbc #PROBE_C - 8
        sta hero_xl
        bcs +
        dec hero_xh
+       lda #ST_GROUND
        sta hero_state
        rts

; ---- the stair surface under (px, py): C = a stair, A = y ----
; A '/' tile's surface runs from its bottom row (left) to its
; top row (right), a '\' tile's the other way round.
!zone stair_surface
stair_surface:
        jsr tile_at
        and #F_STAIR_R | F_STAIR_L
        beq .none
        sta t0
        lda py
        sec
        sbc #PLAY_TOP
        and #$f0
        clc
        adc #PLAY_TOP
        sta t1                   ; the tile's top row
        lda px_l
        and #$0f
        ldx t0
        cpx #F_STAIR_R
        bne .left
        eor #$0f
.left:  clc
        adc t1
        sec
        rts
.none:  clc
        rts

; ---- on the ground: follow a stair under the feet ----
; Looks one row above, at and below the feet; a surface at most
; STAIR_SNAP away carries him. Near the top or the bottom edge a
; stair goes on in the screen above or below. C = on a stair.
!zone stairs_follow
stairs_follow:
        lda #PROBE_C
        jsr probe_x
        lda hero_y
        clc
        adc #HERO_H
        sta t2                   ; feet
        ldy #$ff
.try:   tya
        clc
        adc t2
        sta py
        sty stair_try
        jsr stair_surface
        ldy stair_try
        bcs .found
.again: iny
        cpy #2
        bne .try
        clc
        rts
.found: sta stair_y
        sec
        sbc t2
        bcs +
        eor #$ff
        adc #1
+       cmp #STAIR_SNAP + 1
        bcs .again
        lda stair_y
        cmp #STAIR_UP_Y
        bcs .not_up
        ldx room_up
        cpx #$ff
        beq .not_up
        stx room
        jsr room_enter
        lda stair_y
        clc
        adc #OVERLAP_Y
        sta stair_y
        jmp .stand
.not_up:
        cmp #STAIR_DOWN_Y
        bcc .stand
        ldx room_down
        cpx #$ff
        beq .stand
        stx room
        jsr room_enter
        lda stair_y
        sec
        sbc #OVERLAP_Y
        sta stair_y
.stand: lda stair_y
        sec
        sbc #HERO_H
        sta hero_y
        sec
        rts
stair_y:   !byte 0
stair_try: !byte 0

; ---- on the ground: is there still something underfoot? ----
!zone check_support
check_support:
        lda #HERO_H
        jsr probe_y
        lda #PROBE_L
        jsr probe_x
        jsr supports
        bcs .ok
        lda #PROBE_R
        jsr probe_x
        jsr supports
        bcs .ok
        lda #ST_AIR
        sta hero_state
        lda #0
        sta hero_vy
.ok:    rts

; ---- in the air: gravity, the ceiling, landing ----
!zone fall
fall:
        lda hero_y
        clc
        adc #HERO_H
        sta old_feet
        lda tick
        and #1
        bne .move
        lda hero_vy
        bmi +
        cmp #MAX_FALL
        bcs .move
+       inc hero_vy
.move:  lda hero_vy
        bpl .falling
        clc
        adc hero_y
        bcs +
        lda #0
        sta hero_vy
+       sta hero_y
        lda #PROBE_C
        jsr probe_x
        lda #0
        jsr probe_y
        jsr tile_at
        and #F_SOLID
        beq .rts
        lda hero_y
        sec
        sbc #PLAY_TOP
        and #$f0
        clc
        adc #PLAY_TOP + 16
        sta hero_y
        lda #0
        sta hero_vy
.rts:   rts
.falling:
        clc
        adc hero_y
        sta hero_y
        clc
        adc #HERO_H
        sta py
        cmp #PLAY_BOTTOM + 1
        bcc .land
        ldx room_down
        cpx #$ff
        beq .land
        stx room
        jsr room_enter
        lda hero_y
        sec
        sbc #OVERLAP_Y
        sta hero_y
        rts
.land:  lda #PROBE_C
        jsr probe_x
        jsr stair_surface
        bcc .flat
        cmp old_feet
        bcc .flat
        cmp py
        beq +
        bcs .flat
+       sec
        sbc #HERO_H
        sta hero_y
        lda #ST_GROUND
        sta hero_state
        lda #0
        sta hero_vy
        rts
.flat:  lda py
        sec
        sbc #PLAY_TOP
        and #$f0
        clc
        adc #PLAY_TOP
        sta t1
        cmp old_feet
        bcc .rts
        sta py
        lda #PROBE_L
        jsr probe_x
        jsr supports
        bcs +
        lda #PROBE_R
        jsr probe_x
        jsr supports
        bcc .rts
+       lda t1
        sec
        sbc #HERO_H
        sta hero_y
        lda #ST_GROUND
        sta hero_state
        lda #0
        sta hero_vy
        rts

; ---- on a ladder: up, down, off at the sides or the ends ----
!zone climb_update
climb_update:
        lda joy
        and #J_LEFT | J_RIGHT
        beq .vertical
        lda #ST_AIR
        sta hero_state
        lda #0
        sta hero_vy
        jsr walk
        jmp hero_animate
.vertical:
        lda #PROBE_C
        jsr probe_x
        lda joy
        and #J_UP
        beq .down
        lda hero_y
        bne .up
        ldx room_up
        cpx #$ff
        bne +
        jmp .still
+       stx room
        jsr room_enter
        lda #PLAY_BOTTOM - HERO_H
        sta hero_y
        jmp .moved
.up:    dec hero_y
        lda #HERO_H - 1
        jsr probe_y
        jsr tile_at
        and #F_LADDER
        bne .moved
        lda #HERO_H
        jsr probe_y
        jsr supports
        bcc .on_ladder
        lda #ST_GROUND
        sta hero_state
        jmp .moved
.down:  lda joy
        and #J_DOWN
        beq .still
        lda hero_y
        clc
        adc #HERO_H
        cmp #PLAY_BOTTOM
        bcc .step_down
        ldx room_down
        cpx #$ff
        beq .still
        stx room
        jsr room_enter
        lda #0
        sta hero_y
        jmp .moved
.step_down:
        lda #HERO_H
        jsr probe_y
        jsr tile_at
        and #F_SOLID | F_PLATFORM
        beq +
        lda #ST_GROUND
        sta hero_state
        jmp .still
+       inc hero_y
.on_ladder:
        lda #PROBE_MID
        jsr probe_y
        jsr tile_at
        and #F_LADDER
        bne .moved
        lda #HERO_H - 1
        jsr probe_y
        jsr tile_at
        and #F_LADDER
        bne .moved
        lda #ST_AIR
        sta hero_state
        lda #0
        sta hero_vy
.moved: inc moved
.still: jmp hero_animate

; ---- the frame for the state and the steps taken ----
!zone hero_animate
hero_animate:
        lda hero_state
        cmp #ST_AIR
        bne +
        lda #FR_JUMP
        bne .set
+       ldx moved
        beq +
        inc anim
+       cmp #ST_CLIMB
        beq .climb
        lda moved
        beq .stand
        lda anim
        and #8
        beq +
        lda #FR_WALK2
        bne .set
+       lda #FR_WALK1
        bne .set
.stand: lda #FR_STAND
        beq .set
.climb: lda anim
        and #8
        beq +
        lda #FR_CLIMB2
        bne .set
+       lda #FR_CLIMB1
.set:   sta hero_frame
        rts

; ---- the sprite registers from the hero ----
!zone hero_place
hero_place:
        lda hero_xl
        clc
        adc #SPR_X0
        sta SPRX0 + SP_HERO_SKIN * 2
        sta SPRX0 + SP_HERO_UPPER * 2
        sta SPRX0 + SP_HERO_LOWER * 2
        lda hero_xh
        adc #0
        and #1
        beq +
        lda #(1 << SP_HERO_SKIN) | (1 << SP_HERO_UPPER) | (1 << SP_HERO_LOWER)
+       sta SPRMSB
        lda hero_y
        clc
        adc #SPR_Y0
        sta SPRY0 + SP_HERO_SKIN * 2
        sta SPRY0 + SP_HERO_UPPER * 2
        adc #UPPER_H
        sta SPRY0 + SP_HERO_LOWER * 2
        lda hero_dir
        beq +
        lda #HERO_FRAMES
+       clc
        adc hero_frame
        tax
        clc
        adc #SPR_BASE + SB_HERO_SKIN
        sta SPRPTR + SP_HERO_SKIN
        txa
        clc
        adc #SPR_BASE + SB_HERO_UPPER
        sta SPRPTR + SP_HERO_UPPER
        txa
        clc
        adc #SPR_BASE + SB_HERO_LOWER
        sta SPRPTR + SP_HERO_LOWER
        rts
