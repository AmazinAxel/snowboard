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
| `CFG_DEBUG_EN` (4) | 1 | 0 | PB14/15 are the trackpad I2C (both halves). Also fresh chips fail `wchisp verify` until debug is disabled (wchisp #93). |
| `CFG_BOOT_EN` (6) | 1 | 1 for dev; 0 only after `security.md` lockdown test | ROM USB bootloader |
| `CFG_ROM_READ` (7) | 1 (readable) | 0 for production | blocks programmer readout of keys |
| `DOWNLOAD_CFG` | PB22 | PB22 | hold PB22 low at power-on → ROM ISP |

Warning: `wchisp config unprotect` reportedly bricked a CH592 (wchisp #85). Test config changes on a spare.

## Consequences
- No SWD/WCH-LinkE debugging or recovery (debug pins reused). Recovery = PB22 boot key (ROM, firmware-independent) while `CFG_BOOT_EN=1`. Contrast v1, where WCH-LinkE was the firmware-independent path.
- Debug output: USB CDC on dev builds only.
