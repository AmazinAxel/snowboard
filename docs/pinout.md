# Pinout and pin budget

## CH592X GPIO (24)
PA4–PA15 (12), PB0, PB4, PB6, PB7, PB10, PB11, PB12, PB13, PB14, PB15, PB22, PB23 (12). Source: datasheet pin table, matches imported symbol.

## Budget per half
| Use | Pins | Left | Right |
|---|---|---|---|
| USB D−/D+ | PB10 / PB11 | ✓ | ✓ |
| Trackpad (TP nets) | PB14 (SDA), PB15 (SCL), PA8 (RDY), PA9 (NRST) | trackpad | trackpad |
| Keys (both halves) | remaining 18 incl. PA10/PA11, PB22, PB23 | 18 | 18 |
| **Total keys** | | **18** | **18** |
| Battery sense | internal VBAT ADC channel | 0 pins | 0 pins |
| 32 kHz crystal | none (LSI) | — | — |

24 of 24 used on both halves.

## Reversible-board rule
One PCB, flipped for the other half → every footprint position is on the same net on both halves. Both halves are populated identically:
- TP nets: ZIF + 2× 5.1 k pull-ups on both halves. Connector is mirrored on one half → FFC conductor order, see `trackpad.md` § Connector.
- Charger, USB, MCU, passives: identical on both.
- No solder jumpers anywhere.
- Side identity (L/R) stored in flash at programming time (build flag or DataFlash byte). Hardware is identical, so it can't be detected.

## Pin-role notes
- PB22: key that doubles as ROM bootloader key (hold while powering on). Same position both halves.
- PB23: key; external reset stays disabled.
- PB14/PB15: hardware I2C, also SWD (TIO/TCK) on the J2 holes; firmware switches between them (`mcu.md` § Recovery).
- PA10/PA11 (X32KI/O): free because no 32 kHz crystal. Firmware must select the internal LSI and never enable LSE: that limits these pins to 1.4 V (datasheet table 20-1) and kills SW2 and SW5. Adding a crystal later costs these 2 keys on both halves (crystal pins have no bypass/external-clock mode; datasheet §6.4.2 requires crystal-only on both pins).
- RDY: any GPIO; all are wake-capable.
- NRST (PA9): open-drain, never driven high (module has the pull-up). PA8/PA9 = UART1 RX/TX: no debug UART there; if the ROM bootloader idles TX high, NRST just stays high (same rail). Recovers a hung trackpad, which otherwise needs the cell unplugged (no power switch).
- Key pins: input pull-up, switch to GND, falling/low-level interrupt wake. Eager debounce.

## How we got here (rejected options)
- Diodeless direct pin chosen over matrix: no scanning → event-driven, lowest power, simplest firmware; diode saving is only ~$0.30.
- Trackpad pins (3) vs 20 keys + 2 USB: resolved by reducing to 19 standard keys per half, later 18 (pinky key dropped for the 100×100 Cheapino layout, 1 GPIO spare). Left first reused the TP nets for 3 extra keys; those were dropped for a second trackpad.
- Rejected: IO expander (user), USB dropped on a half (user), polling trackpad without RDY (power), key on USB D− (breaks USB when pressed), 2× 3 diode mini-matrix (diodes), crystal + 2 jumpers (jumpers), PS/2 2-wire touchpad (5 V, mA draw).
- 32 kHz crystal dropped: on a reversible board PA10/PA11 can't be crystal on one half and keys on the other without losing 2 left positions; cost is ~10% left battery (see `radio.md`). Footprint may stay unpopulated for experiments only if it doesn't share nets with keys — it does, so omit it.

## Schematic assignment
- TP_RDY = PA8, TP_NRST = PA9 (pins 9, 10): with PB15/PB14 on pins 11, 12 they leave U1 in ZIF pin order, no crossing. PB12/PB13 are keys.
- Keys: nets `KEY_<gpio>` on the other 18 GPIO (SW1–SW18). Physical key ↔ GPIO mapping chosen for routing (order around the chip = order of the keys), in `MCU_KEY_PINS` order (`gen_schematic.py`); PB22 (boot) fixed to the same key position on both halves.
