# MCU: WCH CH592X

## Choice
CH592X, LCSC/JLC `C42442063`, QFN-32-EP 4×4 mm, 0.4 mm pitch. JLC: Extended part. ~$0.50.

| Spec | Value |
|---|---|
| Core | QingKe RISC-V4C (RV32IMAC), up to ~26 MHz |
| Flash / RAM | 448 KB code + 32 KB data flash + 24 KB boot; 24 KB + 2 KB (sleep-retained) SRAM |
| GPIO | 24, all interrupt + wake capable; PB12–15 5 V tolerant |
| Radio | BLE 5.4 (all roles) + WCH proprietary 2.4G (RF_PHY), 1/2 Mbps, −95 dBm, up to ~+4.5 dBm (lib table) |
| USB | FS device + host, built-in PHY |
| Supply | 1.7–3.6 V operating, 4.2 V abs max (VDD33/VIO33) |
| Current | Sleep 0.8–2.5 µA (RAM/RTC config dependent), shutdown 0.3–1.3 µA, halt 180 µA, idle 1.1 mA, BLE RX 3.5 mA with DC-DC (7.5 mA without) |
| Other | Internal VBAT ADC channel (`RB_ADC_CH_INX` = 0x0E), battery low-voltage monitor/wake, AES-128 hw, I2C (PB14 SDA / PB15 SCL), touch-key, LCD |

Only part meeting all constraints: cheapest with USB + full BLE roles + enough pins for direct-pin 22 keys; lowest-power class.

## Rejected
| Part | Why not |
|---|---|
| nRF52840 / ZMK | $3–5, ZMK mature + audited open BLE stack; rejected for cost and because user wants to write firmware. Stronger on security auditability (see `security.md`). |
| CH592F (QFN28) | 20 GPIO, too few |
| CH591F/D/R | 20/12/10 GPIO, no hw I2C/touch-key, 192 KB flash |
| CH572/CH570 | 12 GPIO, RISC-V3C, 12 KB RAM; CH572 BLE 5.0 peripheral/broadcaster only (no central); CH570 no BLE |
| CH571/573 | BLE older, 18 KB RAM, higher power |
| CH582M (LQFP48) | 40 GPIO, hand-solderable, but more power, bigger, pricier |
| CH584/585, CH32V208 | overkill |
| PHY6222/6252, TLSR8250, BK3432, JieLi AC63xx | cheaper but no USB and/or closed/hard SDK |

## Package/assembly
QFN 0.4 mm + exposed pad, hand-soldered with an iron: lengthened pins + a 1.5 mm plated hole under the exposed pad (`pcb.md` § Hand assembly). No leaded CH592 variant exists.

## Config bits (user non-volatile config, via `wchisp config`)
| Bit | Default | v2 setting | Why |
|---|---|---|---|
| `CFG_RESET_EN` (3) | 0 | 0 | PB23 is a key |
| `CFG_DEBUG_EN` (4) | 1 | 1 (0 = fallback) | SWD on J2. PB14/15 are also the trackpad I2C: firmware takes them over at runtime (§ Recovery). Fresh chips fail `wchisp verify` while debug is on (wchisp #93): flash without verify. |
| `CFG_BOOT_EN` (6) | 1 | 1, always; 0 can lock the board for good | ROM USB bootloader |
| `CFG_ROM_READ` (7) | 1 (readable) | 1; 0 only for a locked-down build | 0 blocks programmer readout of keys but also turns SWD off (datasheet table 2-3 note) |
| `DOWNLOAD_CFG` | PB22 | PB22 | hold PB22 low at power-on → ROM ISP |

Warning: never run `wchisp config unprotect`: reported to leave a CH592 without a reachable bootloader (wchisp #85; it writes CH32V protection bytes). Test config changes on a spare.

## Consequences
- Two ways in, § Recovery: ROM bootloader over USB, SWD on J2.
- Debug output: USB CDC on dev builds only.

## Recovery
Nothing makes the chip unbrickable: wrong config bits or electrical damage can still kill it. Bad application firmware alone should not. Neither path is bench-tested yet (`verification.md` 3b–3d).

| Path | How | Needs |
|---|---|---|
| 1. ROM bootloader | cell out, hold the key marked BOOT (SW17, middle thumb), plug in USB, `wchisp flash` | `CFG_BOOT_EN=1` |
| 2. WCH-LinkE on J2 | DIO, CLK, GND (table below), `wlink` | `CFG_DEBUG_EN=1`, `CFG_RESET_EN=0`, `CFG_ROM_READ=1`, and firmware not holding PB14/PB15 |

J2 = four bare plated holes on a 2.54 mm grid, labeled on both faces, no part. Reachable from below with the case on, on both halves (`pcb.md` § SWD holes).

| J2 | LinkE | Chip |
|---|---|---|
| DIO | SWDIO | PB14 |
| CLK | SWCLK | PB15 |
| GND | GND | GND |
| 3V3 | 3V3, only with the cell out AND USB unplugged; otherwise leave open | BAT node |

- Unplug the trackpad FFC if SWD is unstable: the module and the 5.1 k pull-ups share both lines.
- Sharing the pins: `RB_DEBUG_EN` (bit 13 of `R16_PIN_ALTERNATE`) = 1 turns SWD off at runtime. Only on chips whose lot number has a fifth digit ≥ 1; older ones reserve the bit, and there the choice is SWD or trackpad (`CFG_DEBUG_EN` = 0, turned back on with `wchisp config enable-debug` in the bootloader).
- WCH's Link manual says SWD must first be opened with the ISP tool, the datasheet says it is on by default: check on the first chip.

Rules that keep both paths open:
1. Only `wchisp flash` in scripts and guides. No config writes, no `unprotect`.
2. Never clear `CFG_BOOT_EN`. Firmware never writes 0x78000–0x7FFFF (bootloader, InfoFlash).
3. Firmware leaves SWD on for a short window after reset before it sets `RB_DEBUG_EN`, and leaves it on while BOOT is held.
