# Mechanical (all 3D printed, sources in `cad/v2/`)

## Case (`cad/v2/case.py`, build123d; right half = mirror)
One lean frame, 0.8 mm walls (2 lines of a 0.4 nozzle), 0.4 mm gap per side around everything that goes in (enforced by `case.py`), all corners square, no floor under the PCB (the battery bay has a closed one) (~97% of the underside clear). The PCB snaps onto a 1 mm ledge (45° underside; under ~52% of the edge: left out at the springs and where sockets, USB-C, ZIF or the antenna reach it, both halves merged, so one design fits both; full width or nothing, runs ≥3 mm). No screws, nuts or tape (§ Snaps). z = 0 is the PCB's lower face. ~8.6 cm³ plastic per half (≈11 g). Print in PETG, not PLA: the cell warms while charging and PLA softens in a hot car.

| Part | Print | Notes |
|---|---|---|
| Frame L/R | bottom down, no supports (`production.md` § Printing); hook undersides are 1.2 mm overhangs | 149.4 × 93 × 12.3 mm; z −2.6..9.7, rim flush with the PCB top; USB gap 13.3 wide |
| Battery lid L/R | top down | 16.6 × 49.7 mm, 0.8 mm slab resting on all four walls, flush outside; one 27 mm tongue in a blind groove of the outer wall; full-length skirt over the PCB side of the shared wall, its three hooks snap into windows it covers itself, two flaps close the wire notches; top at z 10.5, below the 12.0 keycap tops; 0.4 mm above the cell |
| Cover L/R (`overlay`) | flat | square 0.6 mm slab over module and walls, flush with the outer faces, hides the module's round corners; skirts close the bay on the key side and both ends (0.4 mm above the PCB, 1.4 mm over U1); print top down; 0.4 mm shadow gap; on the module's own adhesive; two tongues, flush in the slots of the bay's end walls, snap over the roof edge |

- Battery bay: along the outer edge, opposite the trackpad, only as long as the pocket (49.7 mm outside), flush with the frame's front, 13.4 mm wide; shares the ring's outer wall. Its own outer wall is 2.0 thick (0.8 skin + groove). Shared wall on one 11.2 mm grid: latch, wires, latch, latch; 8.1 mm from the front latch's center to the pocket's front end, 5.6 mm at the rear; the PCB hooks sit on the same grid.
- Battery pocket: 12.6 × 47.3 mm for a tabbed 10440 (44.5 body + 1.0 per end for folded tab + joint); end walls (1.2) stop it sliding, the lid keeps it down; shim with foam/tape if it rattles. Floor closed; no opening leads straight in. Dust-tight, not waterproof: ~0.4 mm gaps stay around the two wires, close them with a dab of neutral-cure silicone if needed. Measure real cells with wires on before printing the final case.
- Tenting: bought adhesive stand (ezonelb N95 "butterfly", listing 43 × 31 × 4 mm, levels 5/25/35 mm), one per half, on its own adhesive inside the trackpad bay (roof = two equal 17.4 mm decks wall to wall, straight 32 mm bridges, one 9.4 mm gap centered on the bay and in line with the FFC window, ~79% left to bond to); modeled 5 mm folded, sits 0.4 mm inside the bottom plane, finger notch in both end walls (12 mm, under the cover tongues). ≈10° and ≈15° (estimate). The leg swings along the 43 mm side = front to back, so it leans sideways by the tent angle. Mount with the leg pivot toward the user; at 35 mm hard presses on the top inner keys may tip a half (hand estimate, test). No printed feet.
- Snaps (`SNAPS` in `case.py`), all untested until the first print:
  - PCB: three fixed hooks on the outer (battery) side, five springs (3 front, 2 rear) = 15–24 mm of ring wall without ledge, clamped at both ends, bending outward. Hooks overlap the PCB 0.8 mm centered, 0.4 mm worst case. Bending strain ~2% nominal, up to ~4% on the 15 mm one (hand estimate): fine for PETG a few times, brittle for PLA.
  - In: caps off, outer edge under the fixed hooks at ~5°, slide outward, swing down, press at each hook. Out: push the front hooks outward with a nail, lift.
  - Pulling a switch pulls the PCB against the hooks: hold the PCB down next to the switch.
  - Lid: pinky caps off, pull the lower edge of the skirt toward the keys at the three hooks, lift, slide out of the groove. Cover: pull the tongues outward at their lower end.
  - H1–H4 stay in the PCB, unused: fallback if the snaps disappoint (the case then needs its screw tabs back).
- Assembly: loaded PCB snapped in → wires on the cell tabs, insulated → cell in the pocket (+ toward the user, marked in the floor) → wires to J4 through the two notches, joints ≤1.5 mm above the board → insulate → USB once → lid (tongue first, pinky caps still off) → FFC into J3 and module → cover onto the module's adhesive, centered → press the cover down until its two tongues click → stand. Connect the FFC before that: the stand closes the bay from below.
- Trackpad: supported on three sides, overhangs the PCB strip by ~8 mm. Center (102.15, 17.5): 3 mm further inward than the `pcb.md` table, for the stand and the cover skirt; cover sits 0.6 mm from to the inner column's caps. Surface z ≈ 9.8.
- U1/Y1 are uncovered on the left half's top side.
- Caps: ≤17 × 16.5 mm; skirt ≥1.9 mm above the PCB at bottom-out (hooks, U2).
- `case.py` fails on any overlap between case, PCB, parts, sockets, switches, cap travel, cell, wires, FFC, plug and folded hinge, on both halves, along the PCB, lid and cover assembly paths (springs assumed bent away), if anything hangs below the frame, and if any 0.2 mm layer of a printed part has a spot narrower than 2 lines or an upright step under 0.39 mm (`check_print`). After a layout change: `kpy cad/v2/board_geometry.py && python cad/v2/case.py`. Output: `cad/v2/out/` (STL, STEP, assemblies).
- Part sizes are datasheet values, not measured parts. The TPS43 rear-component area is read off a datasheet picture.
- Plastic only near the antenna: no RF blocking, ledge cut away under AE1.

## Other parts
| Part | Notes |
|---|---|
| Keycaps | Choc v1 stem (dual thin blades): resin, print stems vertical; FDM stems too weak. 17.5×17 mm pitch; caps ≤17 × 16.5 mm (§ Case). |

## Switches
Kailh Choc v1, Ambients silent (lowprokb.ca). Hotswap sockets Kailh PG1350 (Choc v1). Choc v2 not used.
