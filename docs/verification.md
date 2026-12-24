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
| ME4075AM5G: 3.6 V CV ±1% (3.564–3.636), I=1000/R_PROG (10 k → 100 mA ±10%), CHRG → GND if unused, BAT leak 1 µA (2 max) with VCC = 0, stable without output cap when a cell is connected, VCC 4.0–6.5 V, pins 1 CHRG 2 GND 3 BAT 4 VCC 5 PROG | ME4075 datasheet V01 (C558564) |
| LCSC parts C42442063, C558564, C141794 (was C49158130), C2856827 exist; imported to KiCad lib | LCSC/JLC, easyeda2kicad |
| Pinout + pads of U1, U2, Q1, Y1, L1, J1, J3 and the key sockets match their datasheets; U1 circuit matches the CH592 EVT schematic | part-by-part audit 2026-12-23 |
| Gerbers + drills, probed without KiCad: 194 pad contacts, 44 nets, no open, no short but the antenna's own DC path to GND | script, 2026-12-23 |
| Trackpad supply: IQS572 abs max 4.0 V, so the charger's 3.636 V worst case is safe | IQS5xx-B000 §10.1 |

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
| 7 | Soshine 10440: real capacity, charge rating ≥0.35C (Soshine page: fast charge up to 0.56 A), length/diameter; AAA clip fit in the pocket | measure on arrival |
| 8 | Host controller accepts 7.5 ms in practice | `btmon` |
| 9 | USB plug-in transient at ME4075 VCC stays < 6.5 V (C4 + R6 1.5 Ω; ≤ 5.9 V calculated) | bench (hot-plug, scope VCC) |
| 10 | ~~JLC basic/extended status + stock~~ checked 2026-12-11 via pcbparts (all in stock; see bom.md). Recheck at order time | `jlc_stock_check` |
| 12 | Antenna match on 1.6 mm FR4 with trackpad + case (TI reference board is thinner) | NanoVNA; trim tip / C7 |
| 13 | Kailh PG1350 socket fit in `SW_Choc_v1_Hotswap_Reversible` (checked against drawing KH-PS-1702-35: 3.0 mm holes, 5.0 mm apart, 2.6 mm pads, contacts end 0.4 mm inside the pads) | print `layout-1to1` / one test board before ordering 36 sockets' worth |
| 14 | Trackpad suspend/resume over I2C, NRST recovery | bench |
| 16 | FFC C7543471 (50 mm, same-side contacts): reaches the module ZIF with the half-twist / U-bend on the mirrored half, slack folds in the bay without lifting the trackpad; which face the module ZIF contacts are on | first assembled half; fallback opposite-side Kinghelm C5124653 (120 mm, low stock) |
| 17 | F1 (200 mA hold) never trips during the 98 mA charge or BLE peaks at warm ambient; HL2305 blocks a reversed cell (meter: no current with the supply reversed) | bench supply in place of the cell, 40 °C |
| 15 | Firmware cutoff at ~2.9 V actually shuts down (battery monitor IRQ), and watchdog reset re-checks it; ME4075 stops at ≤3.636 V | bench supply in place of the cell, swept down and up |
| 18 | Case snaps: PCB hooks hold while pulling switches, springs survive repeated use, hooks print without support, lid and cover click without rattle | one test print (left frame, lid, cover) before the final set |
| 11 | ME4075 3.6 V CV ±1% (max 3.636 V) vs CH592 3.6 V operating max | expected fine (abs max 4.2 V); observe on bench |

## Prototype test list
PB22 bootloader entry · SWD on J2 with the case on, both halves · USB enumerate with cell ~3.2 V · `btmon` interval · current: idle/typing/trackpad · temperature soak · split link loss/retry rate · pairing (SC passkey) on Linux/Windows/macOS.
