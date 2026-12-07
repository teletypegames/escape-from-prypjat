; areas.asm - the areas (street, panel house) and the sprites: tables of
; the WarpEngine Paint exports in gfx/ (sources in assets_src/), an area a
; screen set with a frame per screen

CHAR0 = 64
SPR_MC1 = 0
SPR_MC2 = 15
SKIN = 10
HERO_TOP = 6
HERO_BOTTOM = 14
DRIVER_TOP = 9
DRIVER_BOTTOM = 11

!source "gfx/area_street.asm"
!source "gfx/area_panel.asm"

area_top_charset_lo:
    !byte <area_street_chars1, <area_panel_chars1
area_top_charset_hi:
    !byte >area_street_chars1, >area_panel_chars1
area_top_colour_lo:
    !byte <area_street_colors1, <area_panel_colors1
area_top_colour_hi:
    !byte >area_street_colors1, >area_panel_colors1
area_top_pages:
    !byte (area_street_colors1 - area_street_chars1 + 255) / 256, (area_panel_colors1 - area_panel_chars1 + 255) / 256
area_bottom_charset_lo:
    !byte <area_street_chars2, <area_panel_chars2
area_bottom_charset_hi:
    !byte >area_street_chars2, >area_panel_chars2
area_bottom_colour_lo:
    !byte <area_street_colors2, <area_panel_colors2
area_bottom_colour_hi:
    !byte >area_street_colors2, >area_panel_colors2
area_bottom_pages:
    !byte (area_street_colors2 - area_street_chars2 + 255) / 256, (area_panel_colors2 - area_panel_chars2 + 255) / 256
area_rows_lo:
    !byte <area_street_rows, <area_panel_rows
area_rows_hi:
    !byte >area_street_rows, >area_panel_rows
gfx_lo:
    !byte <area_street_map0, <area_street_map1, <area_street_map2, <area_panel_map0, <area_panel_map1
gfx_hi:
    !byte >area_street_map0, >area_street_map1, >area_street_map2, >area_panel_map0, >area_panel_map1

SB_HERO_UPPER = 0
SB_HERO_LOWER = 12
SB_HERO_SKIN = 24
SB_DRIVER_UPPER = 36
SB_DRIVER_LOWER = 38
SB_DRIVER_SKIN = 40
SPRITE_BLOCKS = 42
HERO_FRAMES = 6
sprite_data:
    !source "gfx/hero_upper.asm"
    !source "gfx/hero_lower.asm"
    !source "gfx/hero_skin.asm"
    !source "gfx/driver_upper.asm"
    !source "gfx/driver_lower.asm"
    !source "gfx/driver_skin.asm"
