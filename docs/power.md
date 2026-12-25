# Power

## Topology (per half)
```
USB-C VBUS ─► CN3058E ──► BAT node ═ Q1 (reversed-cell P-FET) ═ F1 (PTC) ═ LiFePO4 10440 ═ Q2 ═ Q4 (two cutoff stages) ═ GND
                 ▲ NTC       └─► CH592X VDD33 (direct, no LDO)
```
- No LDO: LiFePO4 is 2.5–3.65 V, inside CH592 1.7–3.6 V (4.2 V abs max). Removes LDO quiescent current and lets the internal VBAT ADC channel read the cell (no divider pin).
- Charger feeds the cell directly; chip sits on the same node.
- No power switch: firmware shutdown mode (0.3 µA, wake on key) is "off". Off-drain ≈ 0.3 µA + trackpad suspend 0.4 µA + U3, U4 3 µA each (6 max) + U5 2 µA (3 max) + CN3058E ≤3 µA reverse leak ≈ 12 µA → ~2 years on a full cell; then the protection cuts off and draws ≤0.2 µA. Suspend the trackpad first: left in LP it draws 25–48 µA.

## Why LiFePO4, not LiPo
LiPo 4.2 V > CH592 max → needs LDO → battery read needs an ADC divider pin (none left). LiFePO4 also far safer under hands. Cost: ~30% less energy per volume.

## Cell
**LiFePO4 10440 (AAA size) with factory-welded solder tabs**, one per half, wired straight to J4 (no clips). Listed 350 mAh; all math below assumes 280 mAh until measured. Chosen for price and because it can be bought in small quantities (user decision); no flat LiFePO4 pouch was found at retail. Never fit a normal 1.5 V AAA or a 3.7 V Li-ion 10440: the charger and thresholds are for LiFePO4 only.

| Cell | Capacity | Size mm | Notes |
|---|---|---|---|
| **Tabbed 10440** (pick) | 350 listed (≤300 realistic) | Ø10.5×44.5 + tabs | AliExpress, $9.46 / 2. Seller flagged by AliHelper: verify capacity |
| Soshine 10440 | 280 mAh | Ø10.5×44.5 | Bare; previous pick, needed AAA clips (git history) |
| LTOPOW LFP602037 | 300 mAh | 6×20×37 | With PCM, flat. Quote only, MOQ 5, courier. Previous pick; needs the old, flat battery tray (git history) |
| 14250 | 170 mAh | Ø14×26.5 | Taller than the keycaps, less runtime |

Solder wires to the welded tabs only, fast, with a hot iron; never to the can (heat can damage the cell or make it vent). Never short the tabs or wires: nothing protects the stretch in front of F1/Q2. Swapping a cell = desolder.

## Protection (bare cell, on the PCB)
Safety outranks cost and part count here, and nothing may depend on the user or on firmware (user decisions 2026-12-23/24). Every cutoff is hardware, and any ONE failed part leaves a working cutoff. `check_layout.py` fails if any of this wiring changes.
```
cell + ─ F2 (at the tab) ─ J4.1 ─ F1 ─ VCELL ─ Q1 ─ BAT
cell − ─ J4.2 (CELL_N, NOT GND) ─ Q2 ─ CELL_M ─ Q4 ─ GND
           U3 (HY2112-AB) drives Q2, U4 (FH2112CB) drives Q4; both powered straight from the cell (R6/C8, R15/C9)
           U5 (2.4 V detector) ─ Q3 ─ gate of Q1
```
| Fault | 1st cutoff | 2nd | 3rd |
|---|---|---|---|
| Overcharge | CN3058E CV 3.6 V (3.55–3.65) | U3 + Q2 at 3.75 V ±25 mV | U4 + Q4 at 3.75 V ±25 mV |
| Over-discharge | U3 + Q2 at 2.10 V ±50 mV | U4 + Q4 at 2.10 V ±50 mV | firmware ~2.9 V, a bonus on top (not written yet) |
| Short / overcurrent behind J4 | U3: 100 mV across Q2 + Q4 ≈ 1 A in 12 ms, hard short in 0.3 ms | U4: 200 mV, 12 ms / 0.4 ms | F1 PTC, 200 mA hold / 500 mA trip |
| Charging too cold / hot | CN3058E TEMP window ~5–45 °C | – | – |
| Cell reversed | Q1 off, with or without USB | – | – |
| Cell run down below ~1.8 V | U5 keeps Q1 off: no charge current (≤0.3 mA through R10) | – | – |

- **Two stages, two makers** (HYCON, XIN FEI HONG): same DW01 pinout and thresholds, no shared defect. R6 = R7 = R15 = R16 = 470 Ω, C8 = C9 = 100 nF (inside both datasheets' ranges). FETs: 2× FS8205A in series, ~100 mΩ total. Both chips have VSS on CELL_N, so a trip of one never cuts the other's supply and USB wakes both.
- After a trip (or on first connection) the output may stay off until USB is plugged in once. Nothing else is asked of a user.
- **Dead-cell lockout.** U5 (LN61CN24, 2.4 V open drain) holds Q3 off while VCELL is low, so Q1 stays off. With USB in, VCELL sits ~0.7 V above a tripped cell (two FET body diodes), so cells below 1.7–2.0 V (part tolerances) stay locked out. If only one stage tripped, VCELL sits one diode (~0.35 V) above the cell: a cell at ~2.1 V wakes at once, or with worst-case tolerances after some hours on USB (R10 lifts it; the half runs from USB meanwhile). R10 still leaks ≤0.3 mA (C/1000) into a dead cell: an undamaged one can creep back over hours or days, one with an internal leak above that never does. R17 5.1 k protects U5 from a reversed cell (must stay <10 k), R18 100 k = pull-up.
- **Reversed cell.** Q3 (AO3400A) pulls Q1's gate low only with a good cell; otherwise R9 (100 k) holds it at VBUS = off. (Gate on GND, as before 2026-12-23, let the charger switch Q1 on.) R10 (10 k, BAT → VCELL) lifts VCELL after a trip, against the pull-downs inside U3/U4 (value not in the datasheets; designed for down to 100 k each). A reversed cell still drains itself through U3/U4's inputs (~10 mA): the board stays dead, remove the cell.
- **Simulated** (ngspice, 75 runs, behavioral models of the chips): normal charge; wake after a trip of one or both stages; 0–2.3 V cells; reversed cell before and after USB; charger failed to 5 V with only U3, only U4, or a shorted Q2; over-discharge with either stage dead. No single failure passed current into or out of the cell. Real chips: `verification.md` #15, #17, #19.
- **F2**, 1 A axial fuse (Littelfuse 251, melting I²t 0.256 A²s) in the + wire, soldered ≤5 mm from the cell's + tab, in heat-shrink: covers a direct + to − short of the wires or J4, which no board part can see. The stages and F1 act first on every other fault. One-shot: blown = find the short, replace the whole cell pigtail. Left uncovered: the few mm between tab and F2, so insulate them.
- CELL_P shorting to GND is seen by both stages, even in front of F1. The two tracks run with a ground strip between them; J4 has 0.5 mm clearance to everything. Never tie CELL_N or CELL_M to GND (probe clips included): that bypasses a stage or both.
- The frame is open below: a printed plate covers J4's joints, a rib on the lid separates them (`mechanical.md`). The protection parts themselves are coated (`pcb.md` § Hand assembly), so metal or a spill can't bridge CELL_N to GND.

**Not covered, no board circuit can:** a cell with an internal defect, crushed, punctured or overheated by the iron; a short between the tab and F2. The lid opens by hand on purpose (serviceable, user decision 2026-12-24), so nothing bare may be reachable inside (`production.md`). Also: no charge timer (the charger does stop at C/10); R13 reads the board edge 3 mm from the cell, not the can; R13 or TEMP shorted to GND disables the temperature window (open = no charge, safe). LiFePO4 makes a fire unlikely, not impossible.

Battery %: LiFePO4 is flat ~3.2–3.3 V most of its range → voltage only gives a reliable low-battery warning. Percent = firmware charge estimate from activity. Full-charge reset point without a CHRG pin: USB present and VBAT ≥ ~3.5 V (CV phase; CN3058E CV can be as low as 3.55 V) → mark 100%. (A CHRG status pin was considered for the 2 spare left pins; user chose 2 extra keys.)

## Charger: CN3058E
Consonance, LCSC `C112011`, SOP-8 with exposed pad, Extended, ~$0.24, 1 A max. Chosen over the ME4075AM5G (smaller, cheaper, no temperature input) for its TEMP pin.
- CV 3.6 V (3.55–3.65 V; FB tied to BAT). Trickle (C/10) below 2.5 V, C/10 termination, recharge 0.3 V below CV, thermal regulation at 135 °C junction. Can sit marginally above CH592's 3.6 V operating max (well under 4.2 V abs max); cell settles to ~3.3 V after charge.
- I_CH = 1218 V / RISET. RISET = R1 + R8 = 2× 5.1 k in series = 10.2 k → ~119 mA (±15%) ≈ 0.43C on 280 mAh, ~2.5–3 h. Dissipation ≈ (5 − 3.2 V) × 119 mA ≈ 0.21 W.
- TEMP: charges only while the pin is at 45–80% of VIN. R11 5.1 k to VBUS, R12 100 k ∥ R13 (NTC 10 k B3950 1%) to GND → 5 °C and 45 °C typ; worst case with the ±2.5% thresholds 1–9 °C and 42–48 °C (calculated). **Never tie TEMP to GND: that disables the check.** Too cold or hot = no charge, and no USB power for a board without a cell.
- CHRG, DONE unused, open. VIN 3.8–6 V. C4 (VIN) 4.7 µF right at the pin, in series with R14 1.5 Ω: VIN abs max is 6.5 V; cable inductance + a bare ceramic ring to ~6.4–9.4 V at USB plug-in (calculated: 0.5–2 µH, 0.15–0.35 Ω, C derated to 2–3 µF), with R14 ≤ 5.9 V. Never fit 0 Ω. C5 (BAT) 4.7 µF; CH592 has its own C3.
- Sleep when VIN absent: BAT leak 3 µA max.

Rejected: TP4054/TP4056 (4.2 V LiPo CV would kill the chip), cell PCM as charger (PCM only cuts off at extremes, no CC/CV), external charger only (user wants USB charging).

## Current estimates (assumptions, not measured)
Inputs: datasheet RX 3.5 mA, sleep ~2 µA, wake = HSE start 80–500 µs (typ 200) + ~300 µs; assumed ~1 mA during wake, ~2.1 µC per BLE event, ~0.7 µC per 200 µs RF window.

| State | Left | Right |
|---|---|---|
| Typing, 7.5 ms interval | ~375 µA (BLE ~280 + RF windows ~93) | ≤~50 µA (TX only on change) |
| Idle connected (peripheral latency, RF windows every 100 ms) | ~23 µA | few µA + trackpad LP |
| Trackpad tracking (10 ms) | ~2.73 mA (IQS572) | ~2.73 mA (IQS572) + ~0.2 mA radio |
| Trackpad resting (LP) | ~25 µA (160 ms) | ~48 µA (80 ms) |
| Off (shutdown) | ~12 µA | ~12 µA |

No-crystal (LSI) penalty on left: +3–6 µA idle typical, +10–15 µA worst-case drift, +~1 µA calibration (crystal itself would cost +0.2 µA).


## Battery life (estimate, 280 mAh, ~235 mAh usable)
| Half | Typical day | Heavy day | Runtime |
|---|---|---|---|
| Left | 3 h typing + 10 min pad ≈2.7 mAh | 6 h + 20 min ≈4.2 mAh | ~2–3 months (LP 160 ms; ~3–5 without the pad) |
| Right | 30 min trackpad ≈3 mAh | 1 h ≈4.5 mAh | ~2–3 months |

Both halves are trackpad-bound. Levers: trackpad suspend (0.4 µA, `trackpad.md`) after a few idle minutes, woken by the next keypress; LP rate 160 ms (25 µA, first touch ≤160 ms), tracking 15 ms (−30%), smaller sensor (IQS525 class ≈ half), larger cell (re-check RISET and case).
