# Power

## Topology (per half)
```
USB-C VBUS ─► ME4075 ──► BAT node ═ Q1 (reverse-polarity P-FET) ═ F1 ═ LiFePO4 10440 ═ GND
                           └─► CH592X VDD33 (direct, no LDO)
```
- No LDO: LiFePO4 is 2.5–3.65 V, inside CH592 1.7–3.6 V (4.2 V abs max). Removes LDO quiescent current and lets the internal VBAT ADC channel read the cell (no divider pin).
- Charger feeds the cell directly; chip sits on the same node.
- No power switch: firmware shutdown mode (0.3 µA, wake on key) is "off". Off-drain ≈ 0.3 µA + trackpad suspend 0.4 µA + ME4075 1 µA (2 max) reverse leak ≈ 1.7 µA = decades. Suspend the trackpad first: left in LP it draws 25–48 µA.

## Why LiFePO4, not LiPo
LiPo 4.2 V > CH592 max → needs LDO → battery read needs an ADC divider pin (none left). LiFePO4 also far safer under hands. Cost: ~30% less energy per volume.

## Cell
**LiFePO4 10440 (AAA size), Soshine 280 mAh**, bare, one per half, in two AAA spring clips. Chosen for price and because it can be bought in small quantities (user decision); no flat LiFePO4 pouch was found at retail. Never fit a normal 1.5 V AAA or a 3.7 V Li-ion 10440: the charger and thresholds are for LiFePO4 only.

| Cell | Capacity | Size mm | Notes |
|---|---|---|---|
| **Soshine 10440** (pick) | 280 mAh | Ø10.5×44.5 | Bare, AliExpress. See § Protection |
| LTOPOW LFP602037 | 300 mAh | 6×20×37 | With PCM, flat. Quote only, MOQ 5, courier. Previous pick; needs the old, flat battery tray (git history) |
| 14250 | 170 mAh | Ø14×26.5 | Taller than the keycaps, less runtime |

Clips: MYOUNG MY-AAA-19-J (−, spring) + MY-AAA-20-J (+). Solder wires to the clips with the cell OUT. Never solder to the cell: the heat can damage it or make it vent.

## Protection (bare cell, on the PCB)
```
cell + ─ J4.1 ─ F1 ─ VCELL ─ Q1 ─ BAT
cell − ─ J4.2 ─ GND
```
| Part / layer | Job |
|---|---|
| Charger ME4075 | overcharge: CV 3.6 V ±1% is the only limit (cell max 3.65 V) |
| Firmware | over-discharge: battery monitor interrupt → shutdown at ~2.9 V (`firmware.md` § power). Only limit below that |
| F1 PTC 0805, 200 mA hold / 500 mA trip | overcurrent / short: hold below the cell's 1C (0.28 A), passes the 98 mA charge |
| Q1 HL2305 | cell inserted backwards: no current into the board |

Protection IC removed 2026-12-23 (user decision): HY2112-AB + FS8205A + 2× 470 Ω + 100 nF. Saves 5 parts / 4 part types per board and its 3–6 µA constant drain. Accepted risks:
- Charger failing high would overcharge the cell; nothing else stops it. LiFePO4 is the most tolerant lithium chemistry, but don't leave a half charging unattended for days.
- A firmware hang with the radio on drains the cell below 2.5 V and can ruin it (not a fire risk for LiFePO4). Firmware should run the watchdog so a hang resets into the cutoff check. The ME4075 trickle-charges below 2.4 V; a cell that sat near 0 V should be replaced, not recharged.
- Not covered: the clips, wires and the CELL_P track (J4 → F1, ~29 mm on B.Cu under solder mask) in front of F1. Insulate clips and wires, keep them short, never let them touch.

Battery %: LiFePO4 is flat ~3.2–3.3 V most of its range → voltage only gives a reliable low-battery warning. Percent = firmware charge estimate from activity. Full-charge reset point without a CHRG pin: USB present and VBAT ≥ ~3.55 V (CV phase) → mark 100%. (A CHRG status pin was considered for the 2 spare left pins; user chose 2 extra keys.)

## Charger: ME4075AM5G
Microne, LCSC `C558564`, SOT-23-5 (5 leads, no exposed pad: easy by iron), Extended, ~$0.07, 800 mA max, VCC 4.0–6.5 V. Replaced the CN3058E (`C112011`, SOP-8 with exposed pad, ~$0.12) 2026-12-23: smaller, cheaper, lower leak, and the 8.2 k part type went away.
- CV 3.6 V ±1% (3.564–3.636 V, fixed internally). Trickle below 2.4 V, C/10 termination, auto-recharge 120 mV below CV, thermal regulation at 130 °C junction. Fully charged cell can sit marginally above CH592's 3.6 V operating max (well under 4.2 V abs max); cell settles to ~3.3 V after charge.
- I_CH = 1000 V / R_PROG. R_PROG = R1 + R8 = 2× 5.1 k in series = 10.2 k → ~98 mA (±10%) ≈ 0.35C on 280 mAh, ~3–3.5 h. Reuses the 5.1 k part type. (One 5.1 k → ~196 mA = 0.7C: too hard on an unspecified cell.) Dissipation ≈ (5 − 3.2 V) × 98 mA ≈ 0.18 W.
- No NTC input. CHRG (open-drain LED pin) → GND, as the datasheet says when unused.
- C4 (VCC) 4.7 µF in series with R6 1.5 Ω (datasheet note 5). VCC abs max is 6.5 V; cable inductance + a bare ceramic ring to ~6.4–9.4 V at USB plug-in (calculated: 0.5–2 µH, 0.15–0.35 Ω, C derated to 2–3 µF), with R6 ≤ 5.9 V. Never fit 0 Ω. C5 (BAT) 4.7 µF at the charger: CV loop is stable without it while a cell is connected, keeps ripple down when not; CH592 has its own C3 (charger sits by the cell, MCU by the antenna).
- Sleep when VCC absent: BAT leak 1 µA typ, 2 µA max.

Rejected: TP4054/TP4056 (4.2 V LiPo CV would kill the chip), cell PCM as charger (PCM only cuts off at extremes, no CC/CV), external charger only (user wants USB charging).

## Current estimates (assumptions, not measured)
Inputs: datasheet RX 3.5 mA, sleep ~2 µA, wake = HSE start 80–500 µs (typ 200) + ~300 µs; assumed ~1 mA during wake, ~2.1 µC per BLE event, ~0.7 µC per 200 µs RF window.

| State | Left | Right |
|---|---|---|
| Typing, 7.5 ms interval | ~375 µA (BLE ~280 + RF windows ~93) | ≤~50 µA (TX only on change) |
| Idle connected (peripheral latency, RF windows every 100 ms) | ~23 µA | few µA + trackpad LP |
| Trackpad tracking (10 ms) | ~2.73 mA (IQS572) | ~2.73 mA (IQS572) + ~0.2 mA radio |
| Trackpad resting (LP) | ~25 µA (160 ms) | ~48 µA (80 ms) |
| Off (shutdown) | ~1.7 µA | ~1.7 µA |

No-crystal (LSI) penalty on left: +3–6 µA idle typical, +10–15 µA worst-case drift, +~1 µA calibration (crystal itself would cost +0.2 µA).


## Battery life (estimate, 280 mAh, ~235 mAh usable)
| Half | Typical day | Heavy day | Runtime |
|---|---|---|---|
| Left | 3 h typing + 10 min pad ≈2.7 mAh | 6 h + 20 min ≈4.2 mAh | ~2–3 months (LP 160 ms; ~3–5 without the pad) |
| Right | 30 min trackpad ≈3 mAh | 1 h ≈4.5 mAh | ~2–3 months |

Both halves are trackpad-bound. Levers: trackpad suspend (0.4 µA, `trackpad.md`) after a few idle minutes, woken by the next keypress; LP rate 160 ms (25 µA, first touch ≤160 ms), tracking 15 ms (−30%), smaller sensor (IQS525 class ≈ half), larger cell (re-check RISET and case).
