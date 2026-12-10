# BoM

Rule: minimize distinct part types (minimum orders + JLC extended fees cost more than units). Values merged: one resistor value (5.1 k), two cap values (4.7 µF, 2.2 µF).

## Per half
| # | Part | LCSC | Left | Right | Notes |
|---|---|---|---|---|---|
| 1 | CH592X | C42442063 | 1 | 1 | Extended |
| 2 | 32 MHz crystal 3225, 12 pF ±10 ppm (YXC X322532MOB4SI) | C9009 | 1 | 1 | Alt 2016: C2682773, NDK C1986260 (10 pF) |
| 3 | 10 µH inductor 0805 (Sunlord SDFL2012S100KTF) | C1046 | 1 | 1 | DC-DC; omitting = RX 7.5 mA, ~−40% battery |
| 4 | 4.7 µF 0402 10 V (CL05A475MP5NRNC) | C23733 | 3 | 3 | VDCID, VDD33+BAT, charger VIN |
| 5 | 2.2 µF 0402 6.3 V (CL05A225MQ5NSNC) | C12530 | 1 | 1 | VINTA |
| 6 | 5.1 k 0402 1% | C25905 | 3 | 5 | 2× CC, RISET (+2 I2C pull-ups right) |
| 7 | CN3058E | C112011 | 1 | 1 | Extended, ~$0.12 |
| 8 | USB-C 16P mid-mount (HCTL HC-TYPE C-16P-MM0.54-5A-01, sink depth unchecked) | C5345941 | 1 | 1 | candidates in `pcb.md` |
| 9 | ZIF 6P 0.5 mm dual-contact (FPC-05FB-6PH20) | C2856827 | – | 1 | ~$0.08 |
| 10 | FFC 6P 0.5 mm | – | – | 1 | |
| 11 | TPS43-201A-S | Mouser | – | 1 | buy spare (NRFND) |
| 12 | LiFePO4 ~300 mAh + PCM + JST | LTOPOW LFP602037 | 1 | 1 | `power.md` |
| 13 | Choc v1 hotswap socket (PG1350) | – | 22 | 19 | hand-soldered |
| 14 | Kailh Choc v1 Ambients silent | lowprokb.ca | 22 | 19 | |
| – | PCB | JLC | 1 | 1 | same design |
Assembled SMD placements: left 12, right 15. Distinct board part types: 9.

Not used (deliberate): diodes, ESD, LEDs, LDO, power switch, reset/boot buttons, 32 kHz crystal, crystal load caps, antenna matching, battery-sense divider.

## Cost (estimates)
| Item | ~USD |
|---|---|
| 5 PCBs + JLC assembly + ~$15–18 extended fees (CH592X, crystal, CN3058E, USB-C, ZIF, maybe inductor; basic passives no fee) | 25–35 |
| Electronics per half | ~2 |
| TPS43 | 10–15 |
| 2 cells | 5–10 |
| 41 sockets | 5–8 |
| 41 switches | 25–35 |
| **Total** | **~75–105** |
Keycaps, plates, overlay: 3D printed/resin (filament only). Self-sourcing passives from LCSC instead of JLC assembly: MOQ 50–100/line, ~$0.10–0.50 per line; use 0603/0805 if hand placing; CH592X still needs hot plate/air.
