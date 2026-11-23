; -----------------------------------------------------------
; script.asm - a recorded joystick for the tests (acme
; -DSCRIPT=n): pairs of (frames, joystick bits), 0 ends it
; -----------------------------------------------------------

script_bits = $3d

!zone script_init
script_init:
        lda #<script_data
        sta script_lo
        lda #>script_data
        sta script_hi
        lda #0
        sta script_left
        rts

; ---- A = the scripted joystick of this frame ----
!zone script_step
script_step:
        lda script_left
        bne .same
        ldy #0
        lda (script_lo),y
        beq .end
        sta script_left
        iny
        lda (script_lo),y
        sta script_bits
        lda script_lo
        clc
        adc #2
        sta script_lo
        bcc .same
        inc script_hi
.same:  dec script_left
        lda script_bits
        rts
.end:   lda #0
        rts

; Script 1 starts on U04 at x 80: into the panel house, up the
; three ladders, out at the top into the second floor.
; Script 2 starts on U03: right along the street to U05 and a
; jump onto the low platform there.
script_data:
!if SCRIPT = 1 {
        !byte 10, J_RIGHT
        !byte 1, J_UP
        !byte 20, 0
        !byte 175, J_RIGHT
        !byte 60, J_UP
        !byte 105, J_LEFT
        !byte 1, J_LEFT | J_UP
        !byte 23, J_LEFT
        !byte 70, J_UP
        !byte 167, J_RIGHT
        !byte 120, J_UP
}
!if SCRIPT = 2 {
        !byte 255, J_RIGHT
        !byte 255, J_RIGHT
        !byte 64, J_RIGHT
        !byte 1, J_RIGHT | J_UP
        !byte 30, J_RIGHT
}
        !byte 0
