# Snowboard (v2) — overview

Wireless, battery, hotswap rework of Snowlayer v1 (wired, one CH32X035, 42 keys, see `CLAUDE.md` / `README.md` on `main`).

## Goals (priority order)
1. Security: no keystroke leak or injection over either radio link.
2. Battery life: ≥3 months per charge per half (estimate, unmeasured).
3. Latency: lowest achievable over BLE (7.5 ms interval).
4. Cost + part count: fewest distinct parts; minimum orders matter more than unit price.
5. Low profile, portable, reversible PCB, no jumpers, no IO expander, diodeless.

## Why v2 reverses v1 choices
v1 rejected batteries/BT for weight, charging hassle, latency. v2 accepts them: LiFePO4 AAA-size cells are swappable, months per charge, 7.5 ms BLE ≈ v1's USB poll budget for daily use. v1 plateless/no-hotswap → v2 hotswap (user choice).

## Decisions
| Area | Decision | Doc |
|---|---|---|
| MCU | WCH CH592X (QFN32, 24 GPIO, BLE 5.4, USB FS), one per half | `mcu.md` |
| Matrix | None. Direct pin, every key = own GPIO, no diodes | `pinout.md` |
| Keys | 18 + trackpad per half = 36 keys, 2 trackpads; halves populated identically | `pinout.md` |
| Host link | BLE HID from left half; USB HID wired fallback on left | `radio.md` |
| Split link | WCH 2.4G RF_PHY (inside BLE lib), left listens in windows after BLE events, AES-128-CCM | `radio.md`, `security.md` |
| Clock | No 32 kHz crystal on either half (internal LSI); 32 MHz HSE crystal required | `radio.md` |
| Power | LiFePO4 10440 cell direct to VDD (no LDO), two independent protection stages (HY2112 + FH2112, own FET pairs), PTC fuse, reversed- and dead-cell lockout that also holds with USB in, CN3058E linear charger with NTC temperature window from USB-C VBUS | `power.md` |
| Off switch | None. Firmware shutdown (0.3 µA) | `power.md` |
| Trackpad | Azoteq TPS43-201A-S (IQS572), I2C + RDY, one per half (right: pointer; left: scroll/gestures/volume) | `trackpad.md` |
| Switches | Kailh Choc v1 (Ambients silent), Choc v1 hotswap sockets, 17.5×17 mm pitch, Cheapino-derived stagger + thumb arc | `mechanical.md` |
| PCB | One reversible PCB for both halves, all SMD on one face, hand-soldered (no PCBA) | `pcb.md` |
| Case | 3D-printed open-bottom frame (PCB underside visible), snap fit without screws, battery bay along the outer edge + lid, trackpad bay, recess for a bought tenting hinge; printed/resin keycaps; printed trackpad overlay | `mechanical.md` |
| Firmware | C on WCH EVT SDK (openwch/ch592), Makefile, no MounRiver | `firmware.md` |
| CAD | KiCad (project in `pcb/`) | `pcb.md` |

## Layout
Per half: 3×5 grid + 3 thumbs = 18 (Cheapino-style: column stagger + 0°/−10°/−23° thumb arc, shifted inward to fit 100×100 PCB) + TPS43 behind the inner thumb key, turned 23° to match it (between the halves), overhanging the inner PCB edge. Battery along the outer edge, opposite the trackpad. Former left-only 3-key block removed (unwanted). Coordinates: `pcb.md` § Key geometry.

## Repo (v2 paths; v1 paths `conifer/`, `kicad/`, `cad/*.stl`, `jlcpcb/` untouched)
| Path | What |
|---|---|
| `docs/` | this design set |
| `pcb/` | KiCad v2 project + `lib/` (LCSC imports) |
| `firmware/` | v2 firmware (empty; plan in `firmware.md`) |
| `cad/v2/` | case: `case.py` + `out/` (STL, STEP) |

## Docs
`mcu.md` · `pinout.md` · `power.md` · `radio.md` · `trackpad.md` · `security.md` · `pcb.md` · `bom.md` · `mechanical.md` · `firmware.md` · `verification.md` · `production.md` · `sources.md`

## Status
Architecture and parts settled on paper. Not built. Schematic, layout and routing done (DRC clean). Case modeled, not printed. Open: all firmware, prototype tests (`verification.md`).
