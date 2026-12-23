---
name: keeb-layout
description: Snowboard key geometry and switch placement (Ergogen → KiCad), reversible split-board rules, direct-pin key↔GPIO assignment. Use when changing stagger/splay/thumbs/outline, moving keys, or assigning key GPIOs.
---

# Source files
- `pcb/ergogen/config.yaml`: 18 points (left half as drawn; right = same PCB flipped). Zones: `matrix` (5 cols × 3 rows), `thumb` (3, absolute `adjust`). Battery cell = outside the PCB along the outer (pinky) edge, both halves. Geometry: docs/pcb.md § Key geometry.
- `pcb/scripts/place_keys.py` `KEYMAP`: point name → SW ref. SW1–18 = `KEY_<gpio>` (both halves), net per SW = `MCU_KEY_PINS` order in gen_schematic.py.
- Units: 17.5 × 17 mm (`kx`, `ky`); caps printed, any size, may overhang the PCB. Board ≤ 100 × 100 (JLC price).

# Loop
1. Edit config.yaml → `pcb/scripts/ergogen.sh` (bun; output gitignored).
2. `kpy pcb/scripts/place_keys.py` → render + crop (see kicad-cad skill) → Read image.
3. `pcb/scripts/check.sh` (courtyard overlaps show as DRC `courtyards_overlap`).
Points count must equal KEYMAP (script exits on mismatch). Ergogen y-up vs KiCad y-down handled in `mm()`.

# Rules (docs/pinout.md, docs/pcb.md)
- Reversible: one PCB, both halves. Footprint at a position = same net on both halves. Never add per-half jumpers.
- Direct pin, no diodes: each switch = GPIO net ↔ GND. No matrix routing tools (kbplacer assumes diodes).
- PB22 (boot) key: same physical position both halves — pick a key the user can hold while plugging in (not a thumb under the trackpad side).
- GPIO↔key assignment is free (pinout.md): choose to shorten routes from U1 — edit gen_schematic `MCU_KEY_PINS` order, regen, `build_board.py`.
- Trackpad (TPS43, 40 wide × 43 deep) overhangs the inner edge beside the inner column on both halves, ZIF beneath it. Battery bay beside the outer edge: keep free of board and parts (`CELL` in check_layout.py).
- Antenna end of board: no switches/battery near it (check_layout).
- Stagger/thumbs settled (Cheapino-derived, user-approved); change only on request.
- Ergogen footprints (ceoloide) not used: KiCad parts come from the schematic; ergogen only provides points + outline.
