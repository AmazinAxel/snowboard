# Trackpad: Azoteq TPS43-201A-S

## Choice
TPS43-201A-S: 43×40 mm rounded rect, IQS572 controller, 2048×1792, I2C, 1.65–3.6 V, ZIF connector (HW rev 2), adhesive only/no overlay (option A). Mouser (in stock soon); Keycapsss ~€12 (unavailable at time of check). IQS572 is NRFND → buy a spare. One per half, beside the inner column (between the halves), turned 90° (40 wide × 43 deep) and then 23° to match the inner thumb key, mirrored on the right half (rotate X/Y in firmware by the total angle), overhanging the inner PCB edge. Right: pointer. Left: scroll, gestures, volume.

## Connector
6-pin ZIF, 0.5 mm pitch (Holykeebs guide; not stated in Azoteq text). Pinout per datasheet v1.06 (Aug 2025):

| J1 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Signal | RDY | NRST | GND | VDDHI | SCL | SDA |

Pre-Dec-2022 modules (2016 datasheet): 1 RDY, 2 SDA, 3 GND, 4 VDDHI, 5 SCL, 6 NRST. Check the received module.
- NRST: to PA9, driven open-drain (permanent internal pull-up, IQS5xx §10.2.8).
- Board socket: XUNPU FPC-05FB-6PH20 (`C2856827`), flip-top, dual contact → FFC A/B orientation doesn't matter. 6-pin 0.5 mm FFC: hanxia 50 mm same-side `C7543471`, one type for both halves.
- Mirroring: the board is flipped on one half, so its ZIF order is mirrored relative to the (never mirrored) module: 1↔6, 2↔5, 3↔4. That half needs a reversed conductor order (one half-twist fold in the FFC, or module rotated 180° with a U-bend). Wrong order swaps GND and VDDHI: buzz out both halves with a meter before connecting a module.
- Fallback without a new PCB: the module also has six solder pads at ~2 mm pitch (SDA, SCL, 3V3, GND, RST, RDY). Wires in any order from there to J2 (BAT, GND, SCL, SDA) and J3 pins 1, 2 (RDY, NRST).
- I2C pull-ups: 2× 5.1 k on both halves (CH592 internal pull-ups source only 25–90 µA ≈ 37–132 kΩ: too slow for 100 kHz; slow bus keeps MCU awake longer per read).
- Supply: straight from BAT node (1.65–3.6 V ok). Power-on slope ≥100 V/s.

## Currents (IQS5xx-B000 datasheet bench table, 3.3 V)
| Mode / report rate | IQS572 | IQS550 | IQS525 |
|---|---|---|---|
| Tracking 10 ms | 2.73 mA | 3.75 mA | 1.46 mA |
| 15 ms | 1.85 mA | 2.52 mA | 0.99 mA |
| 20 ms | 1.38 mA | 1.9 mA | 0.74 mA |
| 40 ms | 690 µA | 975 µA | 370 µA |
| 80 ms | 346 µA | 483 µA | 185 µA |
| LP (ALP) 80 / 160 / 320 / 640 ms | 48 / 25 / 13 / 7 µA (one table for all) | | |
| Suspend | 0.4 µA typ. Touch can't wake it; the MCU can, over I2C (§7.3: address it, NACK, wait ~150 µs, address again, clear the suspend bit) | | |
TPS43 module datasheet lists currents as TBD → IQS572 chip numbers used. Module datasheet "<40 µA active sensing LP mode".

## Configuration plan
- Active: 10 ms (or 15 ms for −30%). Idle/LP via built-in mode timeouts; resting = ALP 80 ms on the right (first touch ≤80 ms), 160 ms on the left.
- Event mode + RDY interrupt only; never poll.
- After a few minutes without touch or typing, and always before MCU shutdown: suspend. First keypress resumes it. Saves the 25–48 µA LP current overnight.
- Built-in gestures: tap, two-finger scroll, etc. → mouse reports (right: over split link; left: sent directly).

## Rejected
| Option | Why |
|---|---|
| Cirque Pinnacle TM035035/TM040040 | ~$15–20, idle 1.2–2 mA without sleep; sleep 40–80 µA wakes in up to 300 ms |
| TPS65 (IQS550) | 65×49 mm too big; $5.59 Mouser, LCSC C6339186 $3.56 out of stock, DigiKey obsolete |
| Custom IQS550 board (5×5 grid ≈1.5 mA) | Best power/size, but $6–10/board at low qty (IQS550 not on LCSC; $3 DigiKey). Revisit at qty ≥10. |
| IQS7211A/E custom | Smallest/lowest power, unverified, design project |
| PMW3610 trackball | 4 pins, different device |
| PS/2 touchpad/TrackPoint | 5 V, mA continuous |
