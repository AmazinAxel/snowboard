# Power

## Topology (per half)
```
USB-C VBUS ─► CN3058E ──► BAT node ═ Q1 (reversed-cell P-FET) ═ F1 (PTC) ═ LiFePO4 10440 ═ Q2 (HY2112 cutoff) ═ GND
                 ▲ NTC       └─► CH592X VDD33 (direct, no LDO)
```
- No LDO: LiFePO4 is 2.5–3.65 V, inside CH592 1.7–3.6 V (4.2 V abs max). Removes LDO quiescent current and lets the internal VBAT ADC channel read the cell (no divider pin).
- Charger feeds the cell directly; chip sits on the same node.
- No power switch: firmware shutdown mode (0.3 µA, wake on key) is "off". Off-drain ≈ 0.3 µA + trackpad suspend 0.4 µA + HY2112 3 µA (6 max) + CN3058E ≤3 µA reverse leak ≈ 7 µA = years. Suspend the trackpad first: left in LP it draws 25–48 µA.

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
Safety outranks cost and part count here (user decision 2026-12-23, reverses the same-day removal of the protection IC). `check_layout.py` fails if any of this wiring changes.
```
cell + ─ J4.1 ─ F1 ─ VCELL ─ Q1 ─ BAT
cell − ─ J4.2 (CELL_N, NOT GND) ─ Q2 (two FETs) ─ GND
                U3 watches the cell and drives Q2; Q3 + R9 + R10 drive Q1
```
| Fault | Layer 1 | Layer 2 |
|---|---|---|
| Overcharge | CN3058E CV 3.6 V (3.55–3.65) | U3 HY2112-AB cuts off at 3.75 V ±25 mV, independent of the charger |
| Over-discharge | firmware shutdown at ~2.9 V (not written yet) | U3 cuts off at 2.10 V, then draws ≤0.1 µA |
| Short / overcurrent behind J4 | U3: 100 mV across Q2 ≈ 2 A in 12 ms, hard short in 0.3 ms | F1 PTC 0805, 200 mA hold / 500 mA trip |
| Charging too cold / hot | CN3058E TEMP window: ~5–45 °C | – |
| Cell reversed | Q1 off, with or without USB | meter check before soldering (`pcb.md` § Hand assembly) |
| Dead cell (~0 V) | Q3 stays off → never fast-charged (simulated: 27 µA) | replace, don't recharge |

- **U3 HY2112-AB** (SOT-23-6) + **Q2 FS8205A** (dual N-FET, ~50 mΩ), R6 = R7 = 470 Ω, C8 = 100 nF (datasheet ranges 100–470 Ω, 300 Ω–2 kΩ, 0.01–1 µF). Variant HB (3.65 / 2.50 V) would fit better, not in JLC stock (2026-12-23); BB/CB only have higher current limits.
- After a U3 trip (or on first connection) the output may stay off until USB is plugged in once.
- CELL_P shorting to GND is seen by U3, even in front of F1. Only a direct + to − short at the cell, wires or J4 is not covered: insulate all of it (`pcb.md` § Hand assembly). The two tracks run with a ground strip between them. Never tie CELL_N to GND (probe clips included): that bypasses U3.
- **Reversed-cell gate.** Q1 used to have its gate on GND: with USB in, the charger's 3.6 V turned it on and pushed the trickle current through a reversed cell. Now Q3 (AO3400A, gate on VCELL) pulls Q1's gate low only while the cell is the right way round; otherwise R9 (100 k) holds it at VBUS = off. R10 (100 k, BAT → VCELL) lifts VCELL after a U3 trip, or USB could not revive the cell. On battery VBUS is dead, so it costs nothing. ngspice, 9 cases: 0 mA from the charger into a reversed cell (cell first or USB first); normal and tripped cells charge.
- A reversed cell still drains itself through U3's input (~5 mA, R6): take it off soon and discard it if it fell below 2 V.

**Not covered, no circuit can:** a cell with an internal defect, crushed, punctured or overheated by the iron; shorts at the cell itself. Also: no charge timer (don't leave it charging unattended for days); R13 reads the board edge 3 mm from the cell, not the can; R13 or TEMP shorted to GND disables the temperature window (open = no charge, safe). LiFePO4 makes a fire unlikely, not impossible.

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
| Off (shutdown) | ~7 µA | ~7 µA |

No-crystal (LSI) penalty on left: +3–6 µA idle typical, +10–15 µA worst-case drift, +~1 µA calibration (crystal itself would cost +0.2 µA).


## Battery life (estimate, 280 mAh, ~235 mAh usable)
| Half | Typical day | Heavy day | Runtime |
|---|---|---|---|
| Left | 3 h typing + 10 min pad ≈2.7 mAh | 6 h + 20 min ≈4.2 mAh | ~2–3 months (LP 160 ms; ~3–5 without the pad) |
| Right | 30 min trackpad ≈3 mAh | 1 h ≈4.5 mAh | ~2–3 months |

Both halves are trackpad-bound. Levers: trackpad suspend (0.4 µA, `trackpad.md`) after a few idle minutes, woken by the next keypress; LP rate 160 ms (25 µA, first touch ≤160 ms), tracking 15 ms (−30%), smaller sensor (IQS525 class ≈ half), larger cell (re-check RISET and case).
