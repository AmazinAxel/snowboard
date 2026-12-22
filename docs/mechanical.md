# Mechanical (all 3D printed, sources in `cad/v2/`)

## Case (`cad/v2/case.py`, build123d; right half = mirror)
One lean frame, 0.8 mm walls (2 lines of a 0.4 nozzle), 0.4 mm gap per side around everything that goes in (enforced by `case.py`), all corners square, no floor under the PCB (~95% of the underside clear). The PCB drops in from above onto a 1 mm ledge (45° underside; notched where sockets, USB-C, ZIF or the antenna reach it, both halves merged, so one design fits both) and four screw tabs. z = 0 is the PCB's lower face. ~9.2 cm³ plastic per half (≈12 g). Print in PETG, not PLA: the cell warms while charging and PLA softens in a hot car.

| Part | Print | Notes |
|---|---|---|
| Frame L/R | bottom down, supports only inside the stand recess | 148 × 93 × 13.3 mm; z −2.6..10.7, rim flush with the PCB top; USB gap 13.3 wide |
| Battery lid L/R | top down, support under the screw foot | two tongues into the front wall, foot under the H1 screw; top at z 10.7, below the 12.0 keycap tops; 0.4 mm above the clips |
| Cover L/R (`overlay`) | flat | square 0.8 mm slab over module and walls, flush with the outer faces, hides the module's round corners; skirts close the bay on the key side and both ends (0.4 mm above the PCB, 1.4 mm over U1); print top down; 0.4 mm shadow gap; on the module's own adhesive |

- Battery pocket: 49.8 × 12.6 mm for a 10440 in MY-AAA-19-J/20-J clips; 1.6 mm end walls take the spring push. Clip length (48 +1) is derived from the maker's pad drawing: measure real clips with a cell in before printing the final case.
- Tenting: bought adhesive stand (ezonelb N95 "butterfly", listing 43 × 31 × 4 mm, levels 5/25/35 mm), one per half, taped inside the trackpad bay; modeled 5 mm folded, sits 0.4 mm inside the bottom plane, finger notch in both end walls. ≈10° and ≈15° (estimate). The leg swings along the 43 mm side = front to back, so it leans sideways by the tent angle. Mount with the leg pivot toward the user; at 35 mm hard presses on the top inner keys may tip a half (hand estimate, test). No printed feet.
- Per half: M2×4 pan head ×3, M2×5 ×1 (H1, also holds the lid), M2 nuts ×4 (pressed in from below). Heads ≤1.6 mm tall, ≤4 mm wide.
- Assembly: nuts → loaded PCB → M2×4 at H2–H4 → clips in the pocket (0.15 mm double-sided tape, + at the outer end, marked in the floor) → solder their wires to J4 through the slot → insulate → cell → USB once → lid + M2×5 at H1 → FFC into J3 and module → tape the module onto its ledge (0.15 mm double-sided, strong) → overlay → hinge. Connect the FFC to the module before taping it down: the stand roof closes the bay from below.
- Trackpad: supported on three sides, overhangs the PCB strip by ~8 mm. Center (102.15, 17.5): 3 mm further inward than the `pcb.md` table, for the stand and the cover skirt; cover sits 0.6 mm from to the inner column's caps. Surface z ≈ 9.8.
- U1/Y1 are uncovered on the left half's top side.
- Caps: ≤17 × 16.5 mm; skirt ≥1.9 mm above the PCB at bottom-out (screw heads, U2).
- `case.py` fails on any overlap between case, PCB, parts, sockets, switches, cap travel, cell, wires, FFC, plug, screws and folded hinge, on both halves, while lowering the PCB in, and if anything hangs below the frame. After a layout change: `kpy cad/v2/board_geometry.py && python cad/v2/case.py`. Output: `cad/v2/out/` (STL, STEP, assemblies).
- Part sizes are datasheet values, not measured parts. The TPS43 rear-component area is read off a datasheet picture.
- Plastic only near the antenna: no RF blocking, ledge cut away under AE1.

## Other parts
| Part | Notes |
|---|---|
| Keycaps | Choc v1 stem (dual thin blades): resin, print stems vertical; FDM stems too weak. 17.5×17 mm pitch; caps ≤17 × 16.5 mm (§ Case). |

## Switches
Kailh Choc v1, Ambients silent (lowprokb.ca). Hotswap sockets Kailh PG1350 (Choc v1). Choc v2 not used.
