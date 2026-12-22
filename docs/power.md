# Power

## Topology (per half)
```
USB-C VBUS ─► CN3058E ─► BAT node ═ Q1 (reverse-polarity P-FET) ═ F1 ═ LiFePO4 10440 ═ Q2 + U3 (protection) ═ GND
                           └─► CH592X VDD33 (direct, no LDO)
```
- No LDO: LiFePO4 is 2.5–3.65 V, inside CH592 1.7–3.6 V (4.2 V abs max). Removes LDO quiescent current and lets the internal VBAT ADC channel read the cell (no divider pin).
- Charger feeds the cell directly; chip sits on the same node.
- No power switch: firmware shutdown mode (0.3 µA, wake on key) is "off". Off-drain ≈ 0.3 µA + trackpad suspend 0.4 µA + CN3058E ≤3 µA reverse leak + HY2112 3 µA (6 max) = years. Suspend the trackpad first: left in LP it draws 25–48 µA.

## Why LiFePO4, not LiPo
LiPo 4.2 V > CH592 max → needs LDO → battery read needs an ADC divider pin (none left). LiFePO4 also far safer under hands. Cost: ~30% less energy per volume.

## Cell
**LiFePO4 10440 (AAA size), Soshine 280 mAh**, bare, one per half, in two AAA spring clips. Chosen for price and because it can be bought in small quantities (user decision); no flat LiFePO4 pouch was found at retail. Never fit a normal 1.5 V AAA or a 3.7 V Li-ion 10440: the charger and thresholds are for LiFePO4 only.

| Cell | Capacity | Size mm | Notes |
|---|---|---|---|
| **Soshine 10440** (pick) | 280 mAh | Ø10.5×44.5 | Bare, AliExpress. Needs the on-board protection below |
| LTOPOW LFP602037 | 300 mAh | 6×20×37 | With PCM, flat. Quote only, MOQ 5, courier. Previous pick; needs the old, flat battery tray (git history) |
| 14250 | 170 mAh | Ø14×26.5 | Taller than the keycaps, less runtime |

Clips: MYOUNG MY-AAA-19-J (−, spring) + MY-AAA-20-J (+). Solder wires to the clips with the cell OUT. Never solder to the cell: the heat can damage it or make it vent.

## Protection (bare cell, on the PCB)
```
cell + ─ J4.1 ─ F1 ─ VCELL ─ Q1 ─ BAT
cell − ─ J4.2 (CELL_N, NOT GND) ─ Q2 (two FETs) ─ GND
                U3 watches the cell and drives Q2
```
| Part | Job |
|---|---|
| U3 HY2112-AB | overcharge 3.75 V (release 3.60), over-discharge 2.10 V (release 2.30), overcurrent 100 mV across Q2 ≈ 2 A, short circuit. 3 µA typ, 6 max |
| Q2 FS8205A | dual N-FET, common drain, ~50 mΩ total |
| F1 PTC 0805, 500 mA hold / 1 A trip | second, independent limit; also covers a failed U3/Q2 |
| Q1 AO3401A | cell inserted backwards: no current into the board (U3 sees it through 470 Ω, ~7 mA at most) |
| R6, R7 470 Ω, C6 100 nF | datasheet ranges 100–470 Ω, 300 Ω–2 kΩ, 0.01–1 µF: one resistor value serves both |

- Not covered: the clips and wires in front of F1. Insulate both, keep them short, never let them touch.
- After inserting a cell, or after an over-discharge trip, U3 may keep the output off until a charger is seen: plug in USB once. Bench-check.
- Layers of over-discharge protection: firmware shutdown at ~2.9 V (battery monitor interrupt) first, U3 at 2.10 V last. Variant HB (2.50 V / 3.65 V) would fit better but was out of stock.
- Never tie CELL_N to GND (probe clips included): that bypasses the protection.

Battery %: LiFePO4 is flat ~3.2–3.3 V most of its range → voltage only gives a reliable low-battery warning. Percent = firmware charge estimate from activity. Full-charge reset point without a CHRG pin: USB present and VBAT ≥ ~3.55 V (CV phase) → mark 100%. (A CHRG status pin was considered for the 2 spare left pins; user chose 2 extra keys.)

## Charger: CN3058E
LCSC `C112011`, SOP-8-EP (needs exposed-pad footprint), Extended, ~$0.12, 1 A max.
- CV 3.6 V ±1.5% (FB tied to BAT). Fully charged cell can sit marginally above CH592's 3.6 V operating max (well under 4.2 V abs max); cell settles to ~3.3 V after charge.
- I_CH = 1218 V / RISET. RISET = 8.2 k → ~150 mA ≈ 0.53C on 280 mAh, ~2–2.5 h. (5.1 k → ~240 mA = 0.86C: too hard on an unspecified cell.)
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
| Off (shutdown) | ~6.7 µA | ~6.7 µA |

No-crystal (LSI) penalty on left: +3–6 µA idle typical, +10–15 µA worst-case drift, +~1 µA calibration (crystal itself would cost +0.2 µA).

HY2112 adds ~3 µA to every row (included in Off only).

## Battery life (estimate, 280 mAh, ~235 mAh usable)
| Half | Typical day | Heavy day | Runtime |
|---|---|---|---|
| Left | 3 h typing + 10 min pad ≈2.7 mAh | 6 h + 20 min ≈4.2 mAh | ~2–3 months (LP 160 ms; ~3–5 without the pad) |
| Right | 30 min trackpad ≈3 mAh | 1 h ≈4.5 mAh | ~2–3 months |

Both halves are trackpad-bound. Levers: trackpad suspend (0.4 µA, `trackpad.md`) after a few idle minutes, woken by the next keypress; LP rate 160 ms (25 µA, first touch ≤160 ms), tracking 15 ms (−30%), smaller sensor (IQS525 class ≈ half), larger cell (re-check RISET and case).
