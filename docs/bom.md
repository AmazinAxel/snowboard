# BoM

Rule: minimize distinct part types (minimum orders + JLC extended fees cost more than units). Values merged: 5.1 k wherever possible, plus 8.2 k (charge current) and 470 Ω (protection); caps 4.7 µF, 2.2 µF, 100 nF.

## Per half
| # | Part | LCSC | Left | Right | Notes |
|---|---|---|---|---|---|
| 1 | CH592X | C42442063 | 1 | 1 | Extended |
| 2 | 32 MHz crystal 3225, 12 pF ±10 ppm (YXC X322532MOB4SI) | C9009 | 1 | 1 | Alt 2016: C2682773, NDK C1986260 (10 pF) |
| 3 | 10 µH wire-wound inductor 0805 (AHW2012FQ100MTF, Isat 410 mA, 530 mΩ) | C54620320 | 1 | 1 | DC-DC; omitting = RX 7.5 mA, ~−40% battery. Was C1046 (15 mA multilayer signal inductor, 1.15 Ω: wrong for DC-DC) |
| 4 | 4.7 µF 0603 16 V (CL10A475KO8NNNC) | C19666 | 4 | 4 | VDCID, VDD33, charger VIN, charger BAT |
| 5 | 2.2 µF 0603 16 V (CL10A225KO8NNNC) | C23630 | 1 | 1 | VINTA |
| 6 | 5.1 k 0603 1% | C23186 | 4 | 4 | 2× CC, 2× I2C pull-ups |
| 6b | 8.2 k 0603 1% | C25981 | 1 | 1 | RISET, ~150 mA |
| 7 | CN3058E | C112011 | 1 | 1 | Extended, ~$0.12 |
| 8 | USB-C 16P mid-mount (HCTL HC-TYPE C-16P-MM2.4-5A-01, 2.4 mm sink = centered on the board) | C5345942 | 1 | 1 | same pads + notch as the MM0.54 (C5345941) |
| 9 | ZIF 6P 0.5 mm dual-contact (FPC-05FB-6PH20) | C2856827 | 1 | 1 | ~$0.08 |
| 10 | FFC 6P 0.5 mm | – | 1 | 1 | one half needs reversed conductor order (`trackpad.md`) |
| 11 | TPS43-201A-S | Mouser | 1 | 1 | buy spare (NRFND) |
| 12 | LiFePO4 10440 (AAA size) 280 mAh, bare | Soshine, AliExpress | 1 | 1 | `power.md`. Not a 1.5 V AAA, not 3.7 V Li-ion |
| 12a | AAA clips: MY-AAA-19-J (−, spring) + MY-AAA-20-J (+) | C6937104 + C6937107 | 1 + 1 | 1 + 1 | in the case, wired to J4 |
| 12b | AO3401A P-FET, SOT-23 | C15127 | 1 | 1 | Basic; reverse-polarity protection |
| 12c | HY2112-AB LiFePO4 protection, SOT-23-6 | C168763 | 1 | 1 | Extended, ~$0.13. Not -EB (3.90 V) |
| 12d | FS8205A dual N-FET, SOT-23-6 | C2830320 | 1 | 1 | Extended, ~$0.05 |
| 12e | PTC fuse 0805, 500 mA hold, 6 V (SMD0805B050TF) | C269104 | 1 | 1 | Extended, ~$0.02 |
| 12f | 470 Ω 0603 1% | C23179 | 2 | 2 | Basic |
| 12g | 100 nF 0603 50 V X7R | C14663 | 1 | 1 | Basic |
| 13 | Choc v1 hotswap socket (PG1350) | – | 18 | 18 | hand-soldered |
| 14 | Kailh Choc v1 Ambients silent | lowprokb.ca | 18 | 18 | |
| – | PCB | JLC | 1 | 1 | same design |
Hand-soldered parts per half: 23 + 18 sockets + 2 battery clips. Distinct board part types: 16. Buy from LCSC (its minimum quantities apply); PCBs from JLC, bare.

PCB antenna AE1 = copper (TI SWRA117D IFA), no BOM line.
JLC stock checked 2026-12-21 (pcbparts daily snapshot): all lines in stock; all parts above.

Not used (deliberate): diodes, ESD, LEDs, LDO, power switch, reset/boot buttons, 32 kHz crystal, crystal load caps, battery-sense divider.

## Cost (estimates)
| Item | ~USD |
|---|---|
| 5 bare PCBs + shipping | re-quote (no assembly) |
| Electronics per half (incl. protection + clips) | ~3 |
| 2× TPS43 | 10 at Mouser/DigiKey (0 stock 2026-12-22), ~29 AliExpress |
| 2 cells (10440) | 10 |
| 36 sockets | 5–8 |
| 36 switches | 23–32 |
| **Total** | **~85–115** before tax; see § Cheapest build |
Keycaps, plates, overlay: 3D printed/resin (filament only). Order spares of U1, Y1 and J1: cheap, and the likeliest to be spoiled by hand soldering.

### Cheapest build (one keyboard, shipped + 9.2% tax to 98226, prices seen 2026-12-21/22, not checkout quotes)
| Cart | ~USD |
|---|---|
| Typeractive: 40 Choc v1 Red/Brown + 40 sockets, free shipping over $25 | 31 |
| DigiKey: 2× TPS43 + USPS | 16 |
| JLC 5 bare PCBs + LCSC parts, combined shipment, ~35% duty (estimate) | ~36 |
| AliExpress: 10440 cells $9.49 shipped + M2 screws | ~13 |
| **Total** | **~96** |
Ambients instead of Red/Brown: ~+15 and shipping. TPS43 from AliExpress instead: ~+15.
Building several: buy quantities, stencil, PCBA option in `production.md`.
