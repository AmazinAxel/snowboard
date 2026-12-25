# Ideas: ergonomics, portability, usefulness

Proposals. #1 is in the case CAD, the rest is undecided. Ranked by gain per effort. Coordinates = `cad/v2` frame (y up).

## Do before ordering PCBs
**Paper test (free).** Print keys + pad outline 1:1, hand on home row, trace what the thumb reaches. Settles #1. #8 is the only idea here that needs a PCB change.

## 1. Turn the trackpad to the thumb and move it closer (done in CAD 2026-12-24)
The pad now sits straight beside the inner column, out of thumb reach. Two separate effects, both wanted:
- **Angle → wrist.** beekeeb tested both on Toucan2: straight pad = the hand has to turn to work along the pad's axis; pad in line with the hand's pivot = less wrist stress, easier switching (their experience, no measurements). Firmware can turn the axes (#2) but not the wrist.
- **Position → reach.** Model: flat 2D, straight thumb 105 mm from base joint to tip (literature average), six guessed joint positions. Rough, hence the paper test.

"Aim" = angle from the hand pivot in beekeeb's picture (~129 mm below the index home key, scaled from the photo) to the pad center. Ideal rotation ≈ aim.

| Pad center | Rotation | Aim | Frame size change | Pad area the thumb reaches |
|---|---|---|---|---|
| (102, 17.5) now | 0° | 22° | – | 1–22% |
| **(107, 3), pick** | **23°, same as thumb 3** | 27° | +12 mm wide, same depth | 18–51% |
| (111, −18.5) | 23° | 35° | +16 mm wide, +16 mm deep | 56–92% |
| (111, −9) | 0° | 32° | +9 mm wide, same depth | 34–75%, but wrist turned ~32° |

- Pick = Toucan2's arrangement on this board: about one row lower, in line with thumb 3.
- Bonus: pad moves away from the antenna it may detune.
- Stand: stays where it was, in its own square bay behind the turned pad. Moving it along would leave the top inner keys outside the support triangle.
- FFC: 50 mm may still reach (J3 at (84.6, 20)); check folds in CAD.

## 2. Thumb-shaped pointer (firmware)
A thumb swings around its joint, so a "straight" 40 mm swipe is an arc: ~2 mm bow, direction drifting about ±12° (at 95 mm radius). Pairing-style calibration: three sideways swipes, fit the pivot, store it. Then swing = X, reach = Y. Handles any pad angle and any hand. Needs absolute coordinates (IQS572 has them). No existing keyboard firmware found doing this (short search).

## 3. Pad surface: dished and tilted (print only)
- **Dish:** cover 0.6 mm in the middle, ~2 mm at the rim. Thumb finds the center and edge blind. Datasheet allows overlays up to 3 mm, optimized for 1 mm. Check tracking across the thickness change.
- **Tilt:** pad falling away toward the other half meets the flat of the thumb instead of its edge, and cancels the tent. Room for ~7° above the present stand recess, ~14° without the recess. Hypothesis: try with a printed wedge.

## 4. Carry case that becomes the stand (print only)
Two shells hinged at the inner edges. Closed: both halves protected, ~33 mm thick. Open: hinge stops as a shallow roof, each half held at 14° tent and turned 6° (12° between halves). That is the most neutral of six geometries in the Rempel study.
- Works on a lap, same posture everywhere, supports the full underside (no tipping).
- Drops the bought stands. Slot in the ridge for a phone or tablet.
- Cost: biggest CAD job here; fixes the distance between halves while in the case. No product found that does this; Voyager and Go60 keep case and legs separate.

**Cheap version now:** one 3.5 mm foot under the outer front corner (user end of the battery bay). With the present stand it adds ~4° negative slope to the tent, the range that study found closest to a neutral wrist. Add a soft strip along the outer bottom edge: tented, the half rests on a 0.8 mm wall.

## 5. Caps and springs per finger (print + switches)
- Generate cap heights from measured finger lengths: middle lowest, pinky and inner column higher. Most of a keywell's benefit on a flat PCB. Start with +2 mm pinky, +1 mm index and inner, adjust. Thumb caps: slope the edge the thumb hits.
- Lighter pinkies: Ambients Nocturnal 20 gf there, Twilight 35 gf elsewhere (both silent linear, ±10 gf). Hotswap makes it a reversible test.

## 6. Two pads working together (firmware)
- **One virtual precision touchpad:** present both pads as a single touchpad to the OS → native inertial scroll, pinch, 3-finger swipes, one thumb per pad. Svalboard's QMK fork does it over USB with two Azoteq pads (checked on Windows, Linux untested on hardware, macOS falls back to mouse). Over BLE: unproven, prototype first. Replaces the mouse-report plan in `firmware.md`.
- **Jump + refine:** left pad maps absolutely to the screen (touch top right = cursor top right), right pad does fine movement. Fewer repeated swipes on large monitors.

## 7. Free firmware wins
| Idea | Why |
|---|---|
| Swap pointer hand by combo | identical pads; alternating thumbs spreads the load |
| One-hand mode: hold a thumb key = mirrored layer | left half alone + phone = pocket keyboard with pointer. Left only: it owns the host link |
| Travel lock | now any key wakes it, so a bag can type into the host. Wake only from the middle thumb + a second key; pull-ups off on all other keys (a held key otherwise draws 25–90 µA). Check that CH592 shutdown keeps the pull settings |

## 8. Haptics without a pin (PCB change)
No LED or display today: nothing shows active host, pairing, layer lock or low battery. DRV2605L (`C527464`, ~$1.23, VSSOP-10, 2–5.2 V) + a small linear motor share the trackpad's I2C bus: 0 GPIO. Patterns answer "which host?" by touch, and the pad gets a click. Cost: 2 part types against the fewest-parts goal, standby current to check, footprint needed before ordering.

## Not worth it
| Idea | Why |
|---|---|
| Accelerometer (auto L/R side, face-down lock) | tiny leadless package by hand; travel lock covers the main use |
| Column splay | re-layout of a finished PCB; #5 gets part of the gain |
| Touching the pad as a layer key | first touch up to 80–160 ms late in low-power mode; fast mode costs ~1.4 mA |

## Sources
- Toucan2: https://beekeeb.com/introducing-toucan2/
- Split geometry (Rempel; read as search excerpts, not the full paper): https://www.researchgate.net/publication/24222026_The_effects_of_split_keyboard_geometry_on_upper_body_postures
- Thumb segment lengths (excerpt): https://www.researchgate.net/publication/295677869_Proportions_of_Hand_Segments
- Two Azoteq pads as one touchpad: https://github.com/svalboard/qmk/pull/27
- Ambients: https://lowprokb.ca/products/ambients-silent-choc-switches
- Cases with separate legs: https://www.zsa.io/wireless-voyager, https://www.designboom.com/technology/split-ergonomic-keyboard-go60-compact-travel-ready-workstation-moergo-11-21-2025/
- Overlay limit: `docs/datasheets/TPS43-v1.06.pdf` §1.8
