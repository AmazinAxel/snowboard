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
| CN3058E: 3.6 V CV, I=1218/RISET, TEMP→GND disables, C1 ~1 µF, C2 4.7–10 µF, <3 µA sleep leak, pins | CN3058E datasheet |
| HY2112-AB thresholds, pinout (= DW01A), R/C ranges; FS8205A pinout | datasheets C168763/C168764, C2830320 |
| LCSC parts C42442063, C112011, C9009, C2856827 exist; imported to KiCad lib | LCSC/JLC, easyeda2kicad |

## Unconfirmed → prototype/supplier
| # | Item | How to close |
|---|---|---|
| 1 | TPS43 ZIF pitch 0.5 mm (community) | measure received module |
| 2 | TPS43 module real currents (datasheet TBD) | meter |
| 3 | `CFG_BOOT_EN=0` blocks PB22 entry; recovery left | spare chip |
| 3b | Bootloader entry without power switch: does wake-from-shutdown (datasheet: shutdown "reset after GPIO wakes up") with PB22 held enter ROM ISP? Fallback: take the cell out and back in holding PB22 (may need USB to wake U3) | bench |
| 4 | USB enumeration at LiFePO4 voltage (no USB VDD spec) | charger holds ≥3.3 V while plugged → low risk; test at 3.2 V |
| 5 | BLE stability on LSI across temperature | cold room / warm laptop, a day each |
| 6 | All current/battery estimates | PPK2 / µCurrent: idle, typing, trackpad |
| 7 | Soshine 10440: real capacity, charge rating ≥0.53C, length/diameter; AAA clip fit in the pocket | measure on arrival |
| 8 | Host controller accepts 7.5 ms in practice | `btmon` |
| 9 | 4.7 µF on CN3058E VIN instead of 1 µF | bench (hot-plug) |
| 10 | ~~JLC basic/extended status + stock~~ checked 2026-12-11 via pcbparts (all in stock; see bom.md). Recheck at order time | `jlc_stock_check` |
| 12 | Antenna match on 1.6 mm FR4 with trackpad + case (TI reference board is thinner) | NanoVNA; trim tip / C7 |
| 13 | Kailh PG1350 socket fit in `SW_Choc_v1_Hotswap_Reversible` | print `layout-1to1` / one test board before ordering 36 sockets' worth |
| 14 | Trackpad suspend/resume over I2C, NRST recovery | bench |
| 15 | HY2112 wakes on USB after cell insertion and after an over-discharge trip; trips at ~2.1 V and ~2 A; charging recovers through Q1 + Q2 | bench supply in place of the cell, before the first real cell |
| 11 | CN3058E 3.6 V CV ±1.5% vs CH592 3.6 V operating max | expected fine (abs max 4.2 V); observe on bench |

## Prototype test list
PB22 bootloader entry · USB enumerate with cell ~3.2 V · `btmon` interval · current: idle/typing/trackpad · temperature soak · split link loss/retry rate · pairing (SC passkey) on Linux/Windows/macOS.
