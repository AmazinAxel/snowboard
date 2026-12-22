# Power

## Topology (per half)
```
USB-C VBUS ─► CN3058E ─► BAT node ═ Q1 (reverse-polarity P-FET) ═ LiFePO4 cell (with PCM)
                           └─► CH592X VDD33 (direct, no LDO)
```
- No LDO: LiFePO4 is 2.5–3.65 V, inside CH592 1.7–3.6 V (4.2 V abs max). Removes LDO quiescent current and lets the internal VBAT ADC channel read the cell (no divider pin).
- Charger feeds the cell directly; chip sits on the same node.
- No power switch: firmware shutdown mode (0.3 µA, wake on key) is "off". Off-drain ≈ 0.3 µA + trackpad suspend 0.4 µA + CN3058E ≤3 µA reverse leak = years. Suspend the trackpad first: left in LP it draws 25–48 µA.

## Why LiFePO4, not LiPo
LiPo 4.2 V > CH592 max → needs LDO → battery read needs an ADC divider pin (none left). LiFePO4 also far safer under hands. Cost: ~30% less energy per volume.

## Cell
Target ≈300 mAh, ≤6 mm thick, with PCM and JST lead.

| Cell | Capacity | Size mm | Notes |
|---|---|---|---|
| **LTOPOW LFP602037** (pick) | 300 mAh | 6×20×37 | With PCM. Narrow, fits between socket rows. Factory direct (lithium-lifepo4-battery.com). Ask for PCM + JST-SH 2-pin lead. |
| Benergy BHK503035 | 300 mAh | 5.2×30×36 | Bare. 1C std / 3C max charge, 3.65 V CV, 2.0 V cutoff, 90 mA max continuous discharge (fine; peaks ~10 mA). |
| EEMB LP472040F | 200 mAh | 5.0×20.5×42 | Bare, solder tabs, known brand. ~70% runtime. Do not use with 5.1 k RISET (1.2C). |

Not stocked at Mouser/DigiKey. Ships as dangerous goods (slow/costly). AliExpress fallback: verify "LiFePO4 3.2 V", not 3.7 V LiPo. Shenzhen Data Power: custom LFP pouch $0.90–1.50, MOQ 5.

Over-discharge: chip runs to 1.7 V, LiFePO4 is damaged below ~2.5 V. PCM cell covers it; firmware also enters shutdown at ~2.9 V via battery monitor interrupt.

Battery %: LiFePO4 is flat ~3.2–3.3 V most of its range → voltage only gives a reliable low-battery warning. Percent = firmware charge estimate from activity. Full-charge reset point without a CHRG pin: USB present and VBAT ≥ ~3.55 V (CV phase) → mark 100%. (A CHRG status pin was considered for the 2 spare left pins; user chose 2 extra keys.)

Rejected formats: LiFePO4 10440 (AAA, ~250–350 mAh) and 14250 (½AA, ~300 mAh): cylinders add ~10–14 mm bump. LiPo flat cells: see above.

## Charger: CN3058E
LCSC `C112011`, SOP-8-EP (needs exposed-pad footprint), Extended, ~$0.12, 1 A max.
- CV 3.6 V ±1.5% (FB tied to BAT). Fully charged cell can sit marginally above CH592's 3.6 V operating max (well under 4.2 V abs max); cell settles to ~3.3 V after charge.
- I_CH = 1218 V / RISET. RISET = 5.1 k → ~240 mA = 0.8C on 300 mAh (merged resistor value; confirm cell's charge rating). 8.2 k → ~150 mA if a cell needs ≤0.5C.
- TEMP pin → GND (disables NTC check). CHRG/DONE LED pins unconnected.
- C1 (VIN): datasheet "generally 1 µF"; v2 uses 4.7 µF (value merge). C2 (BAT) 4.7–10 µF required = C5 at the charger; CH592 has its own C3 (charger sits by the cell, MCU by the antenna).
- Sleep when VIN absent: BAT leak <3 µA.

Rejected: TP4054/TP4056 (4.2 V LiPo CV would kill the chip), cell PCM as charger (PCM only cuts off at extremes, no CC/CV), external charger only (user wants USB charging).

## Current estimates (assumptions, not measured)
Inputs: datasheet RX 3.5 mA, sleep ~2 µA, wake = HSE start 80–500 µs (typ 200) + ~300 µs; assumed ~1 mA during wake, ~2.1 µC per BLE event, ~0.7 µC per 200 µs RF window.

| State | Left | Right |
|---|---|---|
| Typing, 7.5 ms interval | ~375 µA (BLE ~280 + RF windows ~93) | ≤~50 µA (TX only on change) |
| Idle connected (peripheral latency, RF windows every 100 ms) | ~23 µA | few µA + trackpad LP |
| Trackpad tracking (10 ms) | ~2.73 mA (IQS572) | ~2.73 mA (IQS572) + ~0.2 mA radio |
| Trackpad resting (LP) | ~25 µA (160 ms) | ~48 µA (80 ms) |
| Off (shutdown) | ~3.3 µA | ~3.3 µA |

No-crystal (LSI) penalty on left: +3–6 µA idle typical, +10–15 µA worst-case drift, +~1 µA calibration (crystal itself would cost +0.2 µA).

## Battery life (estimate, 300 mAh, ~250 mAh usable)
| Half | Typical day | Heavy day | Runtime |
|---|---|---|---|
| Left | 3 h typing + 10 min pad ≈2.7 mAh | 6 h + 20 min ≈4.2 mAh | ~2–3 months (LP 160 ms; ~3–5 without the pad) |
| Right | 30 min trackpad ≈3 mAh | 1 h ≈4.5 mAh | ~2–3 months |

Both halves are trackpad-bound. Levers: trackpad suspend (0.4 µA, `trackpad.md`) after a few idle minutes, woken by the next keypress; LP rate 160 ms (25 µA, first touch ≤160 ms), tracking 15 ms (−30%), smaller sensor (IQS525 class ≈ half), larger cell (battery corner takes ~37 × 38 mm, roughly double capacity; re-check RISET).
