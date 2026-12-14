# Pinout and pin budget

## CH592X GPIO (24)
PA4–PA15 (12), PB0, PB4, PB6, PB7, PB10, PB11, PB12, PB13, PB14, PB15, PB22, PB23 (12). Source: datasheet pin table, matches imported symbol.

## Budget per half
| Use | Pins | Left | Right |
|---|---|---|---|
| USB D−/D+ | PB10 / PB11 | ✓ | ✓ |
| Shared "TP" nets | PB14 (SDA), PB15 (SCL), 1 GPIO (RDY) | 3 keys | trackpad |
| Keys (both halves) | remaining 19 incl. PA10/PA11, PB22, PB23 | 18 + 1 spare | 18 + 1 spare |
| **Total keys** | | **21** | **18** |
| Battery sense | internal VBAT ADC channel | 0 pins | 0 pins |
| 32 kHz crystal | none (LSI) | — | — |

All 24 used on both halves.

## Reversible-board rule
One PCB, flipped for the other half → every footprint position is on the same net on both halves. Differences between halves come only from what is populated:
- TP nets: right populates ZIF + 2× 5.1 k pull-ups; left populates 3 hotswap sockets in that area (they sit where the trackpad sits on the right, mirrored beside the left thumb).
- Charger, USB, MCU, passives: identical on both.
- No solder jumpers anywhere.
- Side identity (L/R) stored in flash at programming time (build flag or DataFlash byte). Not detected by I2C probe (a held left key on SDA/SCL would confuse it).

## Pin-role notes
- PB22: key that doubles as ROM bootloader key (hold while powering on). Same position both halves.
- PB23: key; external reset stays disabled.
- PB14/PB15: hardware I2C (TIO/TCK debug pins) → `CFG_DEBUG_EN=0`.
- PA10/PA11 (X32KI/O): free because no 32 kHz crystal. Adding a crystal later costs these 2 keys on both halves (crystal pins have no bypass/external-clock mode; datasheet §6.4.2 requires crystal-only on both pins).
- RDY: any GPIO; all are wake-capable.
- Key pins: input pull-up, switch to GND, falling/low-level interrupt wake. Eager debounce.

## How we got here (rejected options)
- Diodeless direct pin chosen over matrix: no scanning → event-driven, lowest power, simplest firmware; diode saving is only ~$0.30.
- Trackpad pins (3) vs 20 keys + 2 USB: resolved by reducing to 19 standard keys per half, later 18 (pinky key dropped for the 100×100 Cheapino layout, 1 GPIO spare), left reuses TP nets for 3 extra keys.
- Rejected: IO expander (user), USB dropped on a half (user), polling trackpad without RDY (power), key on USB D− (breaks USB when pressed), 2× 3 diode mini-matrix (diodes), crystal + 2 jumpers (jumpers), PS/2 2-wire touchpad (5 V, mA draw).
- 32 kHz crystal dropped: on a reversible board PA10/PA11 can't be crystal on one half and keys on the other without losing 2 left positions; cost is ~10% left battery (see `radio.md`). Footprint may stay unpopulated for experiments only if it doesn't share nets with keys — it does, so omit it.

## Schematic assignment
- TP_RDY = PB13 (pin 13, beside PB14/PB15).
- Keys: nets `KEY_<gpio>` on 18 of the other 19 GPIO (SW1–SW18, 1 spare); left-only SW19–21 on TP_SDA/TP_SCL/TP_RDY. Physical key ↔ GPIO mapping chosen at layout for routing; PB22 (boot) fixed to the same key position on both halves.
