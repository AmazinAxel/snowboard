# Batch production (several keyboards at home)

Goal: build N keyboards faster per unit. Nothing here changes the board or case; it changes how they're ordered and assembled. Prices: JLC snapshot 2026-12-22, estimates, not quotes.

## Biggest wins (in order)
1. **Stencil + hot plate instead of an iron for the SMD face.** All SMD sits on one face (`pcb.md`), so it reflows on a cheap hot plate in one pass. The slow, risky step today is the 0.4 mm QFN (U1) by drag-soldering; with paste it self-aligns, and the EP gets paste through the stencil so the "fill the hole from below" step becomes a check only. Order a framework-less steel stencil with the PCBs (JLC, top paste only, ~$7, `snowboard-PasteTop.gtp` is already in `pcb/fab/jlc/gerbers.zip`). Tape 2 spare PCBs around the target as a jig, squeegee paste, place parts with tweezers, reflow. Iron only for J1 shell tabs (if they didn't wet), J4 wires, sockets.
   - `_HandSolder` pads are longer than standard; fine for paste, maybe more tombstoning on 0603 → keep paste even, place carefully.
   - Hot plate warps nothing here (no parts on the other face yet). Sockets come after, by iron.
2. **Or let JLC assemble the SMD face (Economic PCBA).** Every SMD line in `bom.md` is Economic-PCBA eligible (pcbparts, 2026-12-22). `pcb/fab/jlc/bom.csv` + `pos.csv` already come out of `fab.sh`. 14 extended part types (R14, U1, Y1, L1, U2, U3, U4, U5, U6, Q2 + Q4, F1, R13, J1, J3) at ~$3 each per order + setup ≈ $50 fixed, then ~$1–2 per board in joints. Pays off around 5+ boards versus your hours; for 10 halves ≈ $5/half extra. Exclude sockets (`SW*` have no LCSC field, KiKit already drops them). Verify the CPL rotation of U1/Y1/J1 in JLC's preview before paying. Overrides the "no PCBA" rule in `overview.md` only if you choose it.
3. **Work in stations, not boards.** Do one step on every board before the next: all U1 → meter all → all passives → all J1/J3 → flash all → sockets. Fewer tool and part swaps; a bad batch of U1 shows up before 10 boards are finished.
4. **Flash and test before sockets and case.** Board powers from USB with no cell. After SMD: `wchisp` flash (blank chip falls to boot ROM, `CLAUDE.md`), check enumeration + BAT ≈ 3.6 V. Then the battery safety tests (`verification.md` #15, #17, #19) on every board, not a sample. Short a socket's two pads with tweezers to test each key from either face. Rework is far easier with no sockets or case.

## Ordering for N keyboards (2N halves)
| Item | Per half | Buy for N = 5 | Why |
|---|---|---|---|
| 0603 R/C (6 values) | 1–4 each | 100 of each value | sub-cent; LCSC price breaks at 100; lose some to the tweezers |
| U1 CH592X | 1 | 2N + 2 | price $0.97 → $0.69 at 30+ |
| Y1, J1, J3, U2–U6, Q1–Q4 (Q2 = Q4), R13, L1, F1 | 1 | 2N + 2, round up to the next break (50 for J1/J3/U2/Q1) | 50+ breaks cut ~20% |
| PCBs | 1 | JLC 10 pcs (same price tier as 5 for ≤100×100) | one design for both halves |
| Stencil | – | 1 | reused for every board |
| Sockets, switches | 18 + 18 | 36N + spares (buy 100-packs) | per-unit drops with pack size |
Combine LCSC + JLC in one shipment (one shipping fee, one customs event).

## Printing
- Per half, sliced in PrusaSlicer with the settings below: frame 6.1 g, cover 2.1 g, lid 0.8 g PETG = 9 g, ~1 h 20 (before the closed battery bay; now ~13 g by volume with the turned trackpad bay, reslice for the time). A 1 kg spool ≈ 80 halves with failures. Filament is not the cost driver; printer time is.
- Plate several parts per print: e.g. one L + one R frame per bed (161.5 × 93 each fits a 256 mm bed side by side), lids and covers together on a second plate. Overnight batches.
- Settings matching the design: 0.4 nozzle, 0.2 mm layers including the first, all line widths 0.4, 2 walls (walls are exactly 0.8 mm), 3 top/bottom layers, Arachne, 0–15% infill (same weight, almost all wall).
- No supports, brim, raft or prime tower; single color. Frame bottom down, lid and cover top down. Bridges ~25 mm/s, fan 100%. Longest bridge: the two 32 mm roof decks of the stand bay; test-print that bay first.
- Keycaps are resin: print a full set (36) per batch, stems vertical, same orientation for all.

## Assembly jigs (print once)
- Socket-placing: none needed; the PG1350 has locating pegs. Tin one pad of all 36 sockets first, then place + reflow each, then do all second pads.
- Battery wires: cut all wires to length at once (strip + tin in one pass), heat-shrink pre-cut.

## Not worth it
- Removing any battery safety part (U3–U5, Q1–Q4, F1, R6, R7, R9–R13, R15–R18, C8–C10): ~$0.70 per half between a bare cell and a fault. `check_layout.py` fails without them.

## Rules for units given to other people
Users are never trusted with the battery (user decision 2026-12-24):
- The lid opens by hand (serviceable, user decision 2026-12-24). So the bay must be harmless when open: no bare metal, F2 fitted, wires fixed in their notches, joints under Kapton.
- Ship assembled and tested. A replacement cell goes out only as a finished pigtail (F2, insulated tabs, wires in two colors, metered), never loose. Swap: unplug USB, cut or desolder one wire at a time, never both at once. Fitted backwards = board stays dead, nothing burns; take it off again. Old cell: battery recycling.
- Tests `verification.md` #15, #17, #19, #20, #21 on every half, results written down per unit. No pass, no cell.
- Kits only with a cell that has its own protection board and a keyed plug (needs a connector instead of J4's wire pads: not designed).
- Merging C2 2.2 µF into 4.7 µF: VINTA allows max 2.2 µF with DC-DC (`pcb.md`).
- Smaller PCB: already under the 100×100 price break.
