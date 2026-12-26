# BoM

Rule: minimize distinct part types (minimum orders + JLC extended fees cost more than units). Values merged: 5.1 k wherever possible (charge current = 2× 5.1 k in series), 100 k, 470 Ω; caps 4.7 µF, 2.2 µF, 100 nF. Battery safety parts are exempt from the rule (`power.md` § Protection).

## Per half
| # | Part | LCSC | Left | Right | Notes |
|---|---|---|---|---|---|
| 1 | CH592X | C42442063 | 1 | 1 | Extended |
| 2 | 32 MHz crystal 3225, 12 pF, ±10 ppm, ±30 ppm over temperature, ESR 30 Ω max (YJX TAXM32M4RFBCCT2T) | C141794 | 1 | 1 | ~$0.08. WCH asks for ±10 ppm, 12 pF, 30 Ω (PCB notes 2B). Same pads + pinout (1/3 crystal, 2/4 GND) as C49158130 / C9009 (both 40 Ω) |
| 3 | 10 µH shielded wire-wound inductor 1008 (Sunltech SLW252012P100MST, Isat 1.35 A, 500 mΩ) | C207871 | 1 | 1 | DC-DC; omitting = RX 7.5 mA, ~−40% battery. Shielded: less switching field into the crystal/antenna next to it; ~$0.03. Was C54620320 (0805 unshielded), before that C1046 (15 mA multilayer signal inductor, 1.15 Ω: wrong for DC-DC) |
| 4 | 4.7 µF 0603 16 V X5R (CCTC TCC0603X5R475K160CT) | C380325 | 4 | 4 | VDCID, VDD33, charger VIN, charger BAT. ~$0.01; replaced Samsung C19666 (same spec, ~2× price) |
| 5 | 2.2 µF 0603 16 V (CL10A225KO8NNNC) | C23630 | 2 | 2 | VINTA (C2), VDCIA (C6) |
| 6 | 5.1 k 0603 1% | C23186 | 8 | 8 | 2× CC, 2× I2C pull-ups, 2× in series = charger RISET (R1 + R8, 10.2 k, ~119 mA), 1× temperature divider (R11), 1× lockout detector supply (R17) |
| 6a | 1.5 Ω 0603 1% (UNI-ROYAL 0603WAF150KT5E) | C22769 | 1 | 1 | R14, in series with C4: USB plug-in damping (`power.md`). Extended, <$0.01 |
| 7 | CN3058E LiFePO4 charger with temperature input, SOP-8 + exposed pad | C112011 | 1 | 1 | Extended, ~$0.24. Replaced ME4075AM5G (C558564: no temperature input) |
| 7a | HY2112-AB LiFePO4 protection IC, SOT-23-6 | C168763 | 1 | 1 | Extended, ~$0.13. U3 |
| 7b | FS8205A dual N-FET, SOT-23-6 | C2830320 | 2 | 2 | Extended, ~$0.05. Q2, Q4 |
| 7h | FH2112CB LiFePO4 protection IC, SOT-23-6 | C2929063 | 1 | 1 | Extended, ~$0.05. U4, second stage: other maker than U3 on purpose, never replace by a second HY2112 |
| 7i | LN61CN2402MR-G 2.4 V open-drain detector, SOT-23 | C141418 | 1 | 1 | Extended, ~$0.05. U5, dead-cell lockout. "CN" = open drain, not "CC" |
| 7j | 10 k 0603 1% | C25804 | 1 | 1 | Basic. R10 |
| 7c | AO3400A N-FET, SOT-23 | C20917 | 1 | 1 | Basic, ~$0.08. Q3, reversed-cell gate |
| 7d | NTC 10 k B3950 1% 0603 (APV ANTC1608-103F3950FB) | C52155406 | 1 | 1 | Extended, ~$0.02. R13, looks like a capacitor: keep it in its bag. Was Sunlord C279936 (same R25, B and tolerances): JLC-only, not sold by LCSC |
| 7e | 100 k 0603 1% | C25803 | 3 | 3 | Basic. R9, R12, R18 |
| 7f | 470 Ω 0603 1% | C23179 | 4 | 4 | Basic. R6, R7, R15, R16 |
| 7g | 100 nF 0603 50 V X7R | C14663 | 3 | 3 | Basic. C8, C9, C10 |
| 8 | USB-C 16P mid-mount (HCTL HC-TYPE C-16P-MM2.4-5A-01, 2.4 mm sink = centered on the board) | C5345942 | 1 | 1 | same pads + notch as the MM0.54 (C5345941) |
| 8a | USBLC6-2SC6 ESD array for D+, D−, VBUS, SOT-23-6 (TECH PUBLIC, marking UL26) | C2827654 | 1 | 1 | Extended, ~$0.045. U6. Any USBLC6-2SC6 fits (same pinout) |
| 9 | ZIF 6P 0.5 mm dual-contact (FPC-05FB-6PH20) | C2856827 | 1 | 1 | ~$0.17 |
| 10 | FFC 6P 0.5 mm, 50 mm, same-side contacts, stiffened ends (hanxia HX FFC-0.5-6P-50mm) | C7543471 | 1 | 1 | ~$0.05, buy spares. One type for both halves (dual-contact J3); the mirrored half gets its reversed order from the fold (`trackpad.md`). 50 mm = shortest stocked: slack folds into the bay |
| 11 | TPS43-201A-S | Mouser | 1 | 1 | buy spare (NRFND) |
| 12 | LiFePO4 10440 (AAA size) with solder tabs | AliExpress | 1 | 1 | `power.md`. Not a 1.5 V AAA, not 3.7 V Li-ion. Wired to J4, no clips |
| 12b | HL2305 P-FET, SOT-23 (53 mΩ max at −2.5 V) | C28646261 | 1 | 1 | Preferred (no fee), ~$0.05; reverse-polarity protection. Same G/S/D pinout as the AO3401A (C15127) it replaced |
| 12e | PTC fuse 0805, 200 mA hold / 500 mA trip, 30 V (JK-SMD0805-020-30) | C516070 | 1 | 1 | Extended, ~$0.03. F1. Hold below the cell's 1C (0.28 A); 0.5–4.5 Ω. Replaced 500 mA-hold C269104 (held above 1C) |
| 12f | Axial fuse 1 A fast, Ø2.8 × 7.1 max (Littelfuse 0251001.NRT1L) | C178926 | 1 | 1 | ~$0.24. F2, in the + wire at the cell tab, not on the board |
| 12g | Clear acrylic conformal coating, Kapton tape, heat-shrink 3–4 mm | – | | | battery safety, `pcb.md` § Hand assembly |
| 13 | Choc v1 hotswap socket (PG1350) | – | 18 | 18 | hand-soldered |
| 14 | Kailh Choc v1 Ambients silent | lowprokb.ca | 18 | 18 | |
| – | PCB | JLC | 1 | 1 | same design |
Hand-soldered parts per half: 42 + 18 sockets + battery wires. Distinct board part types: 23. Buy from LCSC (its minimum quantities apply); PCBs from JLC, bare.

PCB antenna AE1 = copper (TI SWRA117D IFA), no BOM line.
JLC stock checked 2026-12-21 (pcbparts daily snapshot): all lines in stock; all parts above. Lines 7–7g checked 2026-12-23, in stock.

Not used (deliberate): diodes, LEDs, LDO, power switch, reset/boot buttons, 32 kHz crystal, crystal load caps, battery-sense divider.

## Cost (estimates)
| Item | ~USD |
|---|---|
| 5 bare PCBs + shipping | 7 (JLC quote 2026-12-23: $2 + $5 shipping) |
| Electronics per half | ~3 |
| 2× TPS43 | 10 at Mouser/DigiKey (0 stock 2026-12-22), ~29 AliExpress |
| 2 cells (10440) | 10 |
| 36 sockets | 5–8 |
| 36 switches | 23–32 |
| **Total** | **~85–115** before tax; see § Cheapest build |
Keycaps, plates, overlay: 3D printed/resin (filament only). Order spares of U1, Y1 and J1: cheap, and the likeliest to be spoiled by hand soldering.

### Cheapest build (one keyboard, shipped, sales tax included, prices seen 2026-12-21/22, not checkout quotes)
| Cart | ~USD |
|---|---|
| Typeractive: 40 Choc v1 Red/Brown + 40 sockets, free shipping over $25 | 31 |
| DigiKey: 2× TPS43 + USPS | 16 |
| JLC 5 bare PCBs + LCSC parts, combined shipment, ~35% duty (estimate) | ~36 |
| AliExpress: tabbed 10440 cells $9.46 | ~10 |
| **Total** | **~93** |
Ambients instead of Red/Brown: ~+15 and shipping. TPS43 from AliExpress instead: ~+15.
Building several: buy quantities, stencil, PCBA option in `production.md`.

## Cost review (2026-12-23)
Every line checked against LCSC alternatives (pcbparts snapshot). Applied: crystal C9009 → C141794 (ESR 30 Ω), 4.7 µF C19666 → C380325 (same footprints, ~$0.16/keyboard). Kept, cheaper exists but needs board/case change for cents: USB-C (MM0.54 C5345941 −$0.10 but off-center on the flipped half; ~$0.10 sink-1.6 types need new notch + case), ZIF (HCTL C5213748 −$0.08, different footprint). Battery safety parts (lines 7–7g) are not up for cost cutting. Already cheapest fit: CH592X, HL2305, PTC, inductor, R. LCSC parts: § LCSC minimums; shipping + duty dominate → combine with the JLC order. Biggest optional cut: TPS43 per half (~$5) + its J3/FFC/2 pull-ups (leave unpopulated).

## LCSC minimums (LCSC store, 2026-12-24)
Minimum order = order multiple. Cart for one keyboard ≈ $15.10 before shipping/duty (only ~$5.50 of it gets used); the minimums cover two keyboards except CH592X.

| Min | LCSC |
|---|---|
| 1 | C42442063 (buy 2 + spares) |
| 5 | C112011, C168763, C20917, C178926, C5345942, C2856827 |
| 10 | C141794, C2929063, C141418, C2830320, C28646261, C7543471 |
| 20 | C207871, C380325, C516070, C52155406 |
| 50 | C23630 |
| 100 | C14663, C23186, C23179, C25803, C25804, C22769 |

Cheaper unit price, rejected:
- Crystal C7420751 (TKD, −$0.17 per 10): datasheet ESR 50 Ω max at 32 MHz, WCH asks for 30 Ω.
- AO3400A clone C347475 (UMW): minimum 20 = $0.67, against $0.39 for 5 of C20917. Also a battery safety part.
