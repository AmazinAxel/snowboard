# Batch production (several keyboards at home)

Goal: build N keyboards faster per unit. Nothing here changes the board or case; it changes how they're ordered and assembled. Prices: JLC snapshot 2026-12-22, estimates, not quotes.

## Biggest wins (in order)
1. **Stencil + hot plate instead of an iron for the SMD face.** All SMD sits on one face (`pcb.md`), so it reflows on a cheap hot plate in one pass. The slow, risky step today is the 0.4 mm QFN (U1) by drag-soldering; with paste it self-aligns, and the EP gets paste through the stencil so the "fill the hole from below" step becomes a check only. Order a framework-less steel stencil with the PCBs (JLC, top paste only, ~$7, `snowboard-PasteTop.gtp` is already in `pcb/fab/jlc/gerbers.zip`). Tape 2 spare PCBs around the target as a jig, squeegee paste, place parts with tweezers, reflow. Iron only for J1 shell tabs (if they didn't wet), J4 wires, sockets.
   - `_HandSolder` pads are longer than standard; fine for paste, maybe more tombstoning on 0603 → keep paste even, place carefully.
   - Hot plate warps nothing here (no parts on the other face yet). Sockets come after, by iron.
2. **Or let JLC assemble the SMD face (Economic PCBA).** Every SMD line in `bom.md` is Economic-PCBA eligible (pcbparts, 2026-12-22). `pcb/fab/jlc/bom.csv` + `pos.csv` already come out of `fab.sh`. 9 extended part types (U1, Y1, L1, U2, U3, Q2, F1, J1, J3) at ~$3 each per order + setup ≈ $35 fixed, then ~$1–2 per board in joints. Pays off around 5+ boards versus your hours; for 10 halves ≈ $5/half extra. Exclude sockets (`SW*` have no LCSC field, KiKit already drops them). Verify the CPL rotation of U1/Y1/J1 in JLC's preview before paying. Overrides the "no PCBA" rule in `overview.md` only if you choose it.
3. **Work in stations, not boards.** Do one step on every board before the next: all U1 → meter all → all passives → all J1/J3 → flash all → sockets. Fewer tool and part swaps; a bad batch of U1 shows up before 10 boards are finished.
4. **Flash and test before sockets and case.** Board powers from USB with no cell. After SMD: `wchisp` flash (blank chip falls to boot ROM, `CLAUDE.md`), check enumeration + BAT ≈ 3.6 V. Short a socket's two pads with tweezers to test each key from either face. Rework is far easier with no sockets or case.

## Ordering for N keyboards (2N halves)
| Item | Per half | Buy for N = 5 | Why |
|---|---|---|---|
| 0603 R/C (5 values) | 1–4 each | 100 of each value | sub-cent; LCSC price breaks at 100; lose some to the tweezers |
| U1 CH592X | 1 | 2N + 2 | price $0.97 → $0.69 at 30+ |
| Y1, J1, J3, U2, Q1, L1, F1 | 1 | 2N + 2, round up to the next break (50 for J1/J3/U2/Q1) | 50+ breaks cut ~20% |
| AAA clips (19-J + 20-J) | 1 + 1 | 2N + 2 each | |
| PCBs | 1 | JLC 10 pcs (same price tier as 5 for ≤100×100) | one design for both halves |
| Stencil | – | 1 | reused for every board |
| Sockets, switches | 18 + 18 | 36N + spares (buy 100-packs) | per-unit drops with pack size |
| M2×4 / M2×5 / M2 nuts | 3 / 1 / 4 | 100-packs | cents each in bulk |
| Double-sided tape 0.15 mm | ~3 strips | one roll | |
Combine LCSC + JLC in one shipment (one shipping fee, one customs event).

## Printing
- Frames are ~12 g PETG each (`mechanical.md`); a 1 kg spool ≈ 30+ halves including lids, covers and failures. Filament is not the cost driver; printer time is.
- Plate several parts per print: e.g. one L + one R frame per bed (148 × 93 each fits a 256 mm bed side by side), lids and covers together on a second plate. Overnight batches.
- Settings matching the design: 0.4 nozzle, 2 walls (walls are exactly 0.8 mm, a third wall does nothing), 0.2 mm layers, 15% infill is irrelevant (almost all wall).
- Stand-recess support: the roof spans 31–32 mm. PETG usually bridges that with bridging fan on; test once without support. If it holds, every frame saves support removal time + plastic.
- Keycaps are resin: print a full set (36) per batch, stems vertical, same orientation for all.

## Assembly jigs (print once)
- Socket-placing: none needed; the PG1350 has locating pegs. Tin one pad of all 36 sockets first, then place + reflow each, then do all second pads.
- Nut press: an M2 screw from above pulls the nut into the trap; faster than pressing by finger.
- Clip wires: cut all wires to length at once (strip + tin in one pass), heat-shrink pre-cut.

## Not worth it
- Removing the PTC / Q1 to cut parts: safety parts for a bare cell, cents each. (The protection IC was removed 2026-12-23, `power.md` § Protection.)
- Merging C2 2.2 µF into 4.7 µF: VINTA allows max 2.2 µF with DC-DC (`pcb.md`).
- Smaller PCB: already under the 100×100 price break.
