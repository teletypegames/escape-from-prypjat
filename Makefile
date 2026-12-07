# -----------------------------------------
# Makefile – C64 project builder (ACME + VICE), released on a .d64
# -----------------------------------------
# make            the PRG and the disk image
# make run        start the disk in VICE (x64sc)
# make data       regenerate gen_screens.asm from data/ (python3)
# make shots      screenshots of every test script (VICE)

PROJECT  = escape-from-prypjat
DISKNAME = PRYPJAT
DISKID   = TT
PRGNAME  = prypjat

ASM    = acme
EMU    = x64sc
SRC    = main.asm
SRCS   = $(wildcard *.asm) $(wildcard gfx/*.asm)
DATA   = $(wildcard data/*.txt)
TARGET ?= $(PROJECT).prg
DISK   = $(PROJECT).d64
SHOTS  = shots

METADATA = $(firstword $(wildcard we.metadata.json metadata.json) we.metadata.json)

UNAME_S := $(shell uname -s)

# CI/CD variables
VERSION_FILE = .version

all: build

deps:
ifdef WARPENGINE_DEVCONTAINER
	@echo "In the dev container: ACME and cc65 are installed already."
else ifeq ($(UNAME_S),Darwin)
	@command -v brew >/dev/null 2>&1 || { echo "Homebrew kell ehhez. Telepitsd: https://brew.sh"; exit 1; }
	brew install acme vice
else
	@echo "A 'deps' target csak macOS-en (Darwin) automatikus. Detektalt OS: $(UNAME_S)"
	@echo "Telepitsd kezzel: acme assembler + VICE emulator (x64sc)."
	@exit 1
endif

build: $(DISK)

$(TARGET): $(SRCS)
	$(ASM) -f cbm -o $(TARGET) $(SRC)

gen_screens.asm: $(DATA) tools/mkdata.py
	@if command -v python3 >/dev/null 2>&1; then python3 tools/mkdata.py; \
	else echo "python3 missing: keeping the committed gen_screens.asm"; touch $@; fi

# The painter needs Pillow and numpy (tools/requirements.txt), so it runs on
# a desktop only; the CI keeps the committed gen_gfx.asm.
gen_gfx.asm: $(DATA) tools/paint.py tools/c64img.py tools/mockup.py tools/sprites.py
	@if python3 -c "import PIL, numpy" >/dev/null 2>&1; then python3 tools/paint.py; \
	else echo "Pillow/numpy missing: keeping the committed gen_gfx.asm"; touch $@; fi

data: gen_gfx.asm gen_screens.asm

# cc1541 in the CI builder image, c1541 (VICE) on a desktop
$(DISK): $(TARGET)
	rm -f $@
	@if command -v cc1541 >/dev/null 2>&1; then \
	  cc1541 -q -n "$(DISKNAME)" -i "$(DISKID)" -f "$(PRGNAME)" -w $(TARGET) $@; \
	else \
	  c1541 -format "$(DISKNAME),$(DISKID)" d64 $@ -write $(TARGET) "$(PRGNAME)" >/dev/null; \
	fi

run: build
	$(EMU) -autostart $(DISK)

check: build

# Each test script ends on a screenshot (shots/script<n>.png), and every
# screen gets one with the hero at the start (shots/screen<n>.png)
shots: $(SRCS)
	mkdir -p $(SHOTS)
	$(ASM) -f cbm -DSTART=1 -DSCRIPT=1 -o $(SHOTS)/script1.prg $(SRC)
	$(ASM) -f cbm -DSCRIPT=2 -o $(SHOTS)/script2.prg $(SRC)
	for n in 1 2; do \
	  $(EMU) +sound -warp -limitcycles 30000000 -exitscreenshot $(SHOTS)/script$$n.png \
	    -autostartprgmode 1 $(SHOTS)/script$$n.prg >/dev/null 2>&1 || true; \
	done
	for n in 0 1 2 3 4; do \
	  $(ASM) -f cbm -DSTART=$$n -o $(SHOTS)/screen$$n.prg $(SRC) && \
	  $(EMU) +sound -warp -limitcycles 4000000 -exitscreenshot $(SHOTS)/screen$$n.png \
	    -autostartprgmode 1 $(SHOTS)/screen$$n.prg >/dev/null 2>&1 || true; \
	done
	ls -l $(SHOTS)/*.png

clean:
	rm -rf $(TARGET) $(DISK) $(PROJECT)-* $(SHOTS) $(VERSION_FILE)

rebuild: clean build

rebuildrun: clean build run

.PHONY: all deps build data run check shots clean rebuild rebuildrun
