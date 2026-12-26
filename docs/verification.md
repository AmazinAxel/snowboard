# Verification status

## Confirmed (documents/source)
| Fact | Source |
|---|---|
| CH592X: 24 GPIO (list in `pinout.md`), all wake-capable; PB10/11 USB; PB14/15 I2C = TIO/TCK; PB22 default download pin; PB23 reset off by default | CH592 datasheet V1.7, wchisp PR #122 |
| Required external parts: caps VDCID/VDCIA, VDD33, VINTA; 10 µH for DC-DC; 32 MHz crystal (no load caps, internal); ANT direct | datasheet pin table, clock chapter |
| Currents: sleep 0.8–2.5 µA, shutdown 0.3–1.3 µA, RX 3.5/7.5 mA; LSE +0.2 µA vs LSI | datasheet |
| Wake = TSUHSE (80/200/500 µs) + ~300 µs | datasheet Table 20-8 |
| LSI accuracy 0.04/0.2% (0–60 °C) after calibration | datasheet Table 20-6 |
| 32 kHz crystal: crystal-only on PA10/PA11, no bypass mode | datasheet §6.4.2, R8_CK32K_CONFIG |
| Internal VBAT ADC channel 0x0E; battery monitor | datasheet |
| VDD 1.7–3.6 V, abs max 4.2 V | datasheet Tables 20-1/20-2 |
| Internal pull-up 25–90 µA (too weak for I2C) | datasheet |
| AES-128 hw; config bits `CFG_*` | datasheet |
| `timeUs` semantics | disassembly of `LIBCH59xBLE.a` (`ll_connect.o`) |
| LE SC, MITM passkey, keysize, bond mgmt APIs | `CH59xBLE_LIB.h` |
| RF_PHY API + auto-ack; BLE/RF coexistence (time-shared) | `CH59xBLE_LIB.h`, WCH-community blogs |
| RF_FAST lib incompatible with BLE lib | `llvm-nm` (duplicate TMOS) |
| Linux accepts 7.5 ms (min ≥ 6) | kernel `hci_check_conn_params` |
| TPS43 pinout v1.06, NRST internal pull-up, 1.65–3.6 V, ZIF | Azoteq datasheets |
| IQS5xx currents table | IQS5xx-B000 datasheet |
| CN3058E: 3.6 V CV (3.55–3.65), I = 1218/RISET (±15%), trickle < 2.5 V, TEMP window 45–80% VIN ±2.5% (GND = disabled), BAT leak ≤ 3 µA with VIN = 0, VIN 3.8–6 V, pins 1 TEMP 2 ISET 3 GND 4 VIN 5 BAT 6 DONE 7 CHRG 8 FB | CN3058E datasheet rev 1.2 (C112011) |
| HY2112-AB: 3.75 V ±25 mV / 3.60 V, 2.10 / 2.30 V, 100 mV ±15 overcurrent, 0.85 V short; delays 1.3 s / 145 ms / 12 ms / 0.3 ms; 3 µA typ, 6 max, ≤ 0.1 µA after an over-discharge trip; pins 1 OD 2 CS 3 OC 4 NC 5 VDD 6 VSS | HY2112 datasheet V08 (C168763) |
| FH2112CB: same pinout and thresholds as HY2112-AB, overcurrent 200 mV ±15, delays 1.2 s / 140 ms / 12 ms / 0.4 ms, 3 µA typ, 6 max | FH2112 datasheet V2.0 (C2929063) |
| LN61CN2402: 2.4 V ±2% falling, +2–8% hysteresis (rising 2.40–2.64 V), open drain, 2 µA typ, ~3 max, 8 V abs max; pins 1 OUT 2 GND 3 VIN | LN61C datasheet rev 1.1 (C141418) |
| Two protection stages + lockout: no single failure passes current into or out of the cell; wake, reversed and dead cell cases (`power.md` § Protection) | ngspice 2026-12-24, behavioral chip models, level-1 FETs: checks the circuit idea, not the real chips. Hardware: #15, #17, #19 |
| LCSC parts C42442063, C112011, C141794 (was C49158130), C2856827 exist; imported to KiCad lib | LCSC/JLC, easyeda2kicad |
| Pinout + pads of U1, U2, Q1, Y1, L1, J1, J3 and the key sockets match their datasheets; U1 circuit matches the CH592 EVT schematic | part-by-part audit 2026-12-23, before the CN3058E and the protection parts were merged in |
| Gerbers + drills, probed without KiCad: 270 pad contacts, 64 nets (incl. 1-pad nets), no open, no short but the antenna's own DC path to GND | script on the exported `gerbers.zip`, 2026-12-24, final parts |
| Trackpad supply: IQS572 abs max 4.0 V, so the charger's 3.65 V worst case is safe | IQS5xx-B000 §10.1 |

## Unconfirmed → prototype/supplier
| # | Item | How to close |
|---|---|---|
| 1 | TPS43 ZIF pitch 0.5 mm (community) | measure received module |
| 2 | TPS43 module real currents (datasheet TBD) | meter |
| 3 | `CFG_BOOT_EN=0` blocks PB22 entry; recovery left | spare chip |
| 3b | Bootloader entry without power switch: does wake-from-shutdown (datasheet: shutdown "reset after GPIO wakes up") with PB22 held enter ROM ISP? Fallback: take the cell out and back in holding PB22  | bench |
| 3c | SWD on J2: works on a fresh chip without the ISP tool? With the trackpad and pull-ups connected? While the ROM bootloader runs? | WCH-LinkE + `wlink status`, first board |
| 3d | `RB_DEBUG_EN` hands PB14/PB15 to I2C at runtime (lot number, fifth digit ≥ 1), and `wlink` can still erase firmware that does so at once | first board, read the lot code on U1 |
| 4 | USB enumeration at LiFePO4 voltage (no USB VDD spec) | charger holds ≥3.3 V while plugged → low risk; test at 3.2 V |
| 5 | BLE stability on LSI across temperature | cold room / warm laptop, a day each |
| 6 | All current/battery estimates | PPK2 / µCurrent: idle, typing, trackpad |
| 7 | Tabbed 10440: real capacity (listed 350, doubtful), length incl. folded tabs ≤46.5, diameter ≤10.5; fit in the pocket | measure on arrival |
| 8 | Host controller accepts 7.5 ms in practice | `btmon` |
| 9 | USB plug-in transient at CN3058E VIN stays < 6.5 V (C4 + R14 1.5 Ω; ≤ 5.9 V calculated) | bench (hot-plug with the longest cable, scope VIN) |
| 10 | ~~JLC basic/extended status + stock~~ checked 2026-12-11 via pcbparts (all in stock; see bom.md). Recheck at order time | `jlc_stock_check` |
| 12 | Antenna match on 1.6 mm FR4 with trackpad + case (TI reference board is thinner) | NanoVNA; trim tip / C7 |
| 13 | Kailh PG1350 socket fit in `SW_Choc_v1_Hotswap_Reversible` (checked against drawing KH-PS-1702-35: 3.0 mm holes, 5.0 mm apart, 2.6 mm pads, contacts end 0.4 mm inside the pads) | print `layout-1to1` / one test board before ordering 36 sockets' worth |
| 14 | Trackpad suspend/resume over I2C, NRST recovery | bench |
| 16 | FFC C7543471 (50 mm, same-side contacts): reaches the module ZIF with the half-twist / U-bend on the mirrored half, slack folds in the bay without lifting the trackpad; which face the module ZIF contacts are on | first assembled half; fallback opposite-side Kinghelm C5124653 (120 mm, low stock) |
| 17 | **Every board, before a cell is fitted.** Reversed cell: supply at −3.2 V on J4 (100 mA limit), USB out, then in, then in the other order: J4 current stays < 15 mA and BAT reads 0 (USB out) / 3.6 V (USB in). F1 never trips during the 119 mA charge or BLE peaks at 40 °C | bench supply in place of the cell |
| 15 | **Every board, before a cell is fitted, each stage alone** (together, one dead stage would go unnoticed). Bridge pads CM and GND (CELL_M to GND) → tests U3; then bridge C- and CM (CELL_N to CELL_M) → tests U4. Supply on J4, meter on C+ / BAT (`pcb.md` § Test pads). Each time: sweep J4 down → output off at 2.0–2.2 V, back only after USB; up (supply can sink, or a 100 Ω load across it) → charging stops at 3.72–3.78 V. Remove the bridge, meter that both are gone. Prototype only: CN3058E stops at ≤ 3.65 V; firmware cutoff ~2.9 V; pull-down inside U3/U4 after a trip (R10 is sized for ≥100 k each) | bench supply in place of the cell |
| 21 | **Every board.** Dead-cell lockout: trip both stages, then J4 at 1.5 V with USB in → J4 current < 0.4 mA for a minute; J4 at 2.4 V → charge current starts | bench supply that can sink |
| 19 | **Every board, before a cell is fitted.** Temperature window: charge current with USB in at room temperature; stops with R13 chilled (freeze spray / ice in a bag, < 1 °C) and heated (hair dryer, > 48 °C) and returns. Short across BAT–GND with the supply at 3.2 V: output cuts off, recovers | bench supply, thermometer |
| 20 | First full charge of each cell: can temperature stays < 10 °C above room, ends at ≤ 3.65 V in < 4 h | thermometer on the can, attended |
| 18 | Case snaps: PCB hooks hold while pulling switches, springs survive repeated use, hooks print without support, lid and cover click without rattle | one test print (left frame, lid, cover) before the final set |
| 11 | CN3058E CV (max 3.65 V) vs CH592 3.6 V operating max | expected fine (abs max 4.2 V); observe on bench |

## Prototype test list
PB22 bootloader entry · SWD on J2 with the case on, both halves · USB enumerate with cell ~3.2 V · `btmon` interval · current: idle/typing/trackpad · temperature soak · split link loss/retry rate · pairing (SC passkey) on Linux/Windows/macOS.
