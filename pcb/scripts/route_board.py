#!/usr/bin/env kpy
"""All copper except the ground pours: every track and via of the board, drawn by hand as one planar fan.

    kpy pcb/scripts/route_board.py       # deletes ALL tracks/vias/zones first; then finish_board.py

Coordinates = ergogen mm (y up), same as place_parts.PLACE. Moving a part means editing its paths here; DRC catches a miss.

How it stays clean: MCU_KEY_PINS (gen_schematic.py) follows the order in which the tracks reach the keys, so nothing on
F.Cu crosses. Rules: 45 degree corners only, straight into pad centers, parallel tracks 0.4 mm apart, no via in a pad. B.Cu carries only what must cross the fan: USB pair, VBUS, CELL_P, CELL_N, BAT, VDCIA, the boot key's last leg.
"""
import math
import sys
from pathlib import Path
import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
from place_keys import BRD, ORIGIN, mm  # noqa: E402

F, B = pcbnew.F_Cu, pcbnew.B_Cu
SIG, PWR, RF, PITCH = 0.2, 0.5, 1.07, 0.4   # default widths; cell leads 0.6, short power hops 0.3-0.4. RF: 53 ohm coplanar (0.2 gap, 1.6 mm FR4), as wide as C7's pad
D = PITCH * math.sqrt(2)      # x - y (or x + y) step between parallel 45 degree tracks PITCH apart

def lane(k):
    """x of the vertical lanes right of the chip, k = 0 (pin 7) .. 10 (pin 19)"""
    return 85.3 + PITCH * k

def turn(y, k, c):
    """horizontal at y turning down into lane k, corner cut c"""
    return [(lane(k) - c, y), (lane(k), y - c)]

def key(n, at):
    """last point of a key track: F.Cu pad center of SWn"""
    return ("pad", f"SW{n}", at)

TRACKS = []       # net, layer, width, points
VIAS = []         # net, x, y, diameter

def path(net, layer, width, *pts):
    TRACKS.append((net, layer, width, list(pts)))

def via(net, x, y, d=0.6):
    VIAS.append((net, x, y, d))

# ---------------------------------------------------------------- antenna, crystal, supply caps
FEED, AX = 127.5, 77.55                                                  # x + y of the feed's 45 degree run; x of the antenna's feed leg
path("ANT", F, SIG, (81.5, 45.25), (81.5, FEED - 81.5), (80.9, FEED - 80.9))
path("ANT", F, RF, (80.9, FEED - 80.9), (AX, FEED - AX), (AX, 53.15))       # through C7's pad 1 into the antenna's foot
path("XI", F, SIG, (82.3, 45.25), (82.3, 48.55))
path("XO", F, SIG, (82.7, 45.25), (82.7, 47.1), (83.5, 47.9), (83.5, 49.75), (84.0, 50.25), (84.75, 50.25))
path("VINTA", F, SIG, (81.9, 45.25), (81.9, 47.05), (80.6, 48.35), (80.6, 48.9875))
# DC-DC: C3 (input) hugs pins 5/6 with VSW passing between its pads, L1 below, C1 at L1's output, back up to pin 4
path("VSW", F, SIG, (83.1, 40.75), (83.1, 36.575))
path("VDCI", F, PWR, (83.1, 34.8375), (81.025, 34.8375), (80.1, 35.7625), (80.1, 38.25), (80.8, 38.95))
path("VDCI", F, SIG, (80.8, 38.95), (82.4, 38.95), (82.7, 39.25), (82.7, 40.75))
path("VDCI", B, PWR, (80.8, 38.95), (80.8, 45.15))                      # VDCIA (pin 25), under the chip
path("VDCI", F, SIG, (80.8, 45.15), (80.8, 44.4))
path("VDCI", F, PWR, (80.8, 45.15), (79.8, 45.15), (79.21, 45.74))      # C6
via("VDCI", 80.8, 38.95); via("VDCI", 80.8, 45.15)

# ---------------------------------------------------------------- ground copper the pours can't do as well
path("GND", F, PWR, (81.025, 36.5625), (81.025, 37.5), (81.725, 38.2), (82.2375, 38.2))   # DC-DC loop: C1, C3 to one via
path("GND", F, SIG, (82.98, 20.25), (82.0, 20.25), (81.7, 20.55))       # ZIF pin 3
via("GND", 81.025, 37.5); via("GND", 81.7, 20.55)
via("GND", 86.2, 20.0); via("GND", 82.2, 17.5)                          # pour under and beside the ZIF, else cut off by its tracks

# ---------------------------------------------------------------- keys left of the chip: pins 26-32, 1-3 fan out on F.Cu
def fan(k):
    """x - y of the k-th parallel diagonal from the chip's left side down to the key rows"""
    return 36.7 + D * k

# up and over SW15: x + y constant
U0 = 122.36
path("KEY_PA15", F, SIG, (80.65, 43.2), (U0 - 43.2, 43.2), (U0 - 46.61, 46.61), key(15, (73.275, 46.61)))
path("KEY_PA5", F, SIG, (80.65, 43.6), (U0 + D - 43.6, 43.6), (U0 + D - 48.88, 48.88), key(12, (55.775, 48.88)))
path("KEY_PA4", F, SIG, (80.65, 44.0), (U0 + 2 * D - 44.0, 44.0), (U0 + 2 * D - 50.75, 50.75), (50.95, 50.75),
     (47.16, 54.54), key(9, (38.275, 54.54)))                            # over SW12, below H2's screw head
# under SW15, then side by side below SW12 and SW9
path("KEY_PA14", F, SIG, (80.65, 42.8), (fan(0) + 42.8, 42.8), (fan(0) + 38.6, 38.6), (64.7, 38.6), (62.95, 40.35),
     (32.9, 40.35), (24.37, 48.88), key(6, (20.775, 48.88)))
path("KEY_PA13", F, SIG, (80.65, 42.4), (fan(1) + 42.4, 42.4), (fan(1) + 38.2, 38.2), (64.7 - (D - PITCH), 38.2),
     (62.95 - (D - PITCH), 39.95), key(3, (3.275, 39.95)))
path("KEY_PA12", F, SIG, (80.65, 42.0), (fan(2) + 42.0, 42.0), (fan(2) + 37.54, 37.54), key(8, (38.275, 37.54)))
# over SW11, then diagonally between SW11 and SW8
path("KEY_PA11", F, SIG, (80.65, 41.6), (fan(3) + 41.6, 41.6), (fan(3) + 34.15, 34.15), (11.4 - D + 34.15, 34.15),
     (11.4 - D + 29.5, 29.5), (26.5, 29.5), (24.12, 31.88), key(5, (20.775, 31.88)))
path("KEY_PA10", F, SIG, (81.5, 40.35), (fan(4) + 40.35, 40.35), (fan(4) + 33.75, 33.75), (11.4 + 33.75, 33.75),
     (11.4 + 22.95, 22.95), key(2, (3.275, 22.95)))
path("KEY_PB6", F, SIG, (81.9, 40.75), (81.9, 40.2), (81.65, 39.95), (fan(5) + 39.95, 39.95), (fan(5) + 31.88, 31.88),
     key(11, (55.775, 31.88)))
path("KEY_PB0", F, SIG, (82.3, 40.75), (82.3, 39.8), (82.05, 39.55), (fan(6) + 39.55, 39.55), (73.275, 73.275 - fan(6)), key(14, (73.275, 29.61)))

# ---------------------------------------------------------------- lanes right of the chip, left to right = pins 7..20
LOW = 57.0                                                                # x - y of pin 7's way out, below the SWD holes
path("KEY_PA6", F, SIG, (83.9, 40.75), (83.9, 39.95), (lane(0), 123.85 - lane(0)), (lane(0), lane(0) - LOW), (LOW + 20.94, 20.94), (46.4, 20.94),
     (44.94, 22.4), (27.6, 22.4), (20.775, 15.575))                   # SW4, over SW7
path("KEY_PA7", F, SIG, (84.3, 40.75), (84.3, 123.85 + D - 84.3), (lane(1), 123.85 + D - lane(1)), (lane(1), lane(1) - LOW - D),
     (LOW + 20.54 + D, 20.54), key(7, (38.275, 20.54)))
CUT = [0.4 + (2 * PITCH - D) * k for k in range(6)]          # concentric corners
def right(net, k, y, *rest):
    path(net, F, SIG, (85.15, y), *turn(y, k + 2, CUT[k]), *rest)
# trackpad: straight down, one jog into the gap between the ZIF's pins and its mounting pad
J, X1 = 27.0, 83.47
right("TP_RDY", 0, 41.6, (lane(2), J), (X1, J - lane(2) + X1), (X1, 21.25))
for i, (net, y, zy) in enumerate((("TP_NRST", 42.0, 20.75), ("TP_SCL", 42.4, 19.25), ("TP_SDA", 42.8, 18.75)), 1):
    x, j = X1 + PITCH * i, J - (D - PITCH) * i
    right(net, i, y, (lane(2 + i), j), (x, j - lane(2 + i) + x), (x, zy + 0.2), (x - 0.2, zy), (82.98, zy))
# index bottom, inner bottom: down past the ZIF, then straight in; all leave their lanes on parallel diagonals
SE = 72.46                                                                # x - y of pin 17's
right("KEY_PB13", 4, 43.2, (lane(6), lane(6) - SE + 2 * D), (14.88 + SE - 2 * D, 14.88), key(10, (55.775, 14.88)))
right("KEY_PB12", 5, 43.6, (lane(7), lane(7) - SE + D), (12.61 + SE - D, 12.61), key(13, (73.275, 12.61)))
# pins 17-19: over the chip's corner, outermost lanes
def top(net, k, x, *rest):
    y, c = 46.0 + PITCH * k, 2.5 + (2 * PITCH - D) * k
    path(net, F, SIG, (x, 45.25), (x, y - 0.25), (x + 0.25, y), *turn(y, 8 + k, c), *rest)
top("KEY_PB7", 0, 84.3, (lane(8), lane(8) - SE), (SE + 4.6, 4.6), (8.5, 4.6), (7.15, 5.95), key(1, (3.275, 5.95)))
top("KEY_PB4", 1, 83.9, (lane(9), lane(9) - SE - D), (SE + D + 4.2, 4.2), (49.475 + 4.2, 4.2), key(16, (42.735, -6.74)))
top("KEY_PB23", 2, 83.5, (lane(10), 2.3), (82.708, 2.3 - lane(10) + 82.708), key(18, (82.708, -14.733)))
# boot key: must cross SW18's track, so it dives at the chip and follows the board edge on B.Cu into SW17's B.Cu pad
path("KEY_PB22", F, SIG, (83.1, 45.25), (83.1, 46.95), (83.35, 47.2), (86.3, 47.2), (86.6, 47.5))
via("KEY_PB22", 86.6, 47.5)
path("KEY_PB22", B, SIG, (86.6, 47.5), (89.2, 44.9), (89.2, 1.7), (81.6, -5.9), (58.022, -5.9), (56.518, -7.402))

# ---------------------------------------------------------------- trackpad ZIF: pull-ups R4, R5 and supply on its left
path("TP_SCL", F, SIG, (82.98, 19.25), (81.4, 19.25), (81.15, 19.0), (81.15, 17.6625))
path("TP_SDA", F, SIG, (X1 + 3 * PITCH, 19.0), (X1 + 3 * PITCH, 15.8375))
path("BAT", F, SIG, (82.98, 19.75), (82.0, 19.75))
path("BAT", F, PWR, (82.0, 19.75), (80.2, 19.75), (80.2, 16.3375), (80.7, 15.8375), (82.6325, 15.8375))

# ---------------------------------------------------------------- SWD holes J2 (3V3 GND / CLK DIO), stubs off the trackpad I2C
path("TP_SCL", F, SIG, (81.85, 19.25), (81.85, 18.5))
via("TP_SCL", 81.85, 18.5)
path("TP_SCL", B, SIG, (81.85, 18.5), (82.5, 19.15), (82.5, 27.96), (81.6, 28.86))
path("TP_SDA", F, SIG, (86.3485, 25.5515), (86.55, 25.35))
via("TP_SDA", 86.55, 25.35)
path("TP_SDA", B, SIG, (86.55, 25.35), (86.55, 26.45), (84.14, 28.86))

# ---------------------------------------------------------------- BAT trunk: pin 6 / C3 -> SWD hole 1 -> under the fan -> ZIF -> charger
path("BAT", F, SIG, (83.5, 40.75), (83.5, 38.7))
path("BAT", F, PWR, (83.9625, 38.2), (84.7, 37.4625), (84.7, 33.4), (84.2, 32.9), (82.4, 32.9), (81.6, 32.1), (81.6, 31.4))
# J2 pin 1 is the layer change; its pad ends 0.95 below the USB pair: B.Cu ground passes between
path("BAT", B, PWR, (81.6, 31.4), (80.2, 30.0), (80.2, 19.75))
via("BAT", 80.2, 19.75)
path("BAT", B, PWR, (80.2, 19.75), (77.95, 17.5), (47.45, 17.5), (31.1, 1.15), (31.1, 1.0))
via("BAT", 31.1, 1.0)                                                  # and here between BAT and VBUS
path("BAT", F, PWR, (31.1, 1.0), (31.1, -0.35))
path("BAT", F, PWR, (29.1375, -0.35), (33.05, -0.35))

# ---------------------------------------------------------------- cell, protection and charger
# plus lead: outer edge -> between SW1 and SW2 -> between SW1 and SW4 (under the pinky key's F.Cu track) -> fuse
path("CELL_P", B, 0.6, (-8.85, 8.9), (8.2, 8.9), (10.3, 6.8), (10.3, 2.1), (13.7, -1.3))
via("CELL_P", 13.7, -1.3)
path("CELL_P", F, 0.6, (13.7, -1.3), (15.475, -1.3))
path("VCELL", F, 0.5, (17.5125, -1.35), (27.2625, -1.35))
# minus lead: beside it with a strip of ground between (a short between the two is the one fault U3 can't see), through SW4's
# pegs, along the front edge to Q2. CELL_N is NOT ground
path("CELL_N", B, 0.6, (-8.85, 13.1), (-6.3, 10.55), (13.4, 10.55), (14.4, 9.55), (14.4, 7.0), (15.2, 6.2), (15.2, -6.6), (15.7, -7.1), (24.75, -7.1))
via("CELL_N", 24.75, -7.1); via("CELL_N", 23.75, -7.1); via("CELL_N", 15.2, -6.7)
path("CELL_N", F, 0.6, (23.75, -7.1), (24.75, -7.1), (24.75, -5.95))
path("CELL_N", F, 0.3, (15.2, -6.7), (15.2, -5.95))
path("CELL_N", F, 0.3, (17.2, -5.95), (13.9, -5.95))
# U3: supply filter, gates straight across to Q2, sense out under the chip
path("VCELL", F, 0.3, (17.5125, -1.3), (17.5125, -2.4), (16.825, -3.0875), (15.4, -3.0875))
path("PROT_VDD", F, SIG, (17.2, -5.0), (15.4, -5.0), (14.5375, -4.1375), (13.9, -4.1375))
path("FET_OC", F, SIG, (19.9, -4.05), (22.05, -4.05))
path("FET_OD", F, SIG, (19.9, -5.95), (22.05, -5.95))
path("FET_D", F, 0.4, (22.05, -5.0), (24.75, -5.0))
path("PROT_CS", F, SIG, (19.9, -5.0), (18.55, -5.0))
via("PROT_CS", 18.55, -5.0); via("PROT_CS", 19.9, -2.35)
path("PROT_CS", B, SIG, (18.55, -5.0), (18.55, -3.7), (19.9, -2.35))
path("PROT_CS", F, SIG, (19.9, -2.35), (20.9875, -2.35))
path("GND", F, 0.4, (23.85, -2.35), (22.8125, -2.35))                     # sense resistor, at ground behind both stages
via("GND", 23.85, -2.35)
# second stage, 40 mm to the right: four B.Cu lanes under the thumb row. CELL_M = between the stages, NOT ground
path("CELL_M", F, 0.6, (24.75, -4.05), (24.75, -2.2))
via("CELL_M", 24.75, -2.95); via("CELL_M", 24.75, -2.2)
path("CELL_M", B, 0.6, (24.75, -2.2), (24.75, -2.95), (25.5, -3.7), (61.9, -3.7), (63.15, -4.95), (68.6, -4.95), (68.85, -4.7), (71.35, -4.7))
via("CELL_M", 68.85, -4.7); via("CELL_M", 71.35, -4.7)
path("CELL_M", F, 0.6, (68.85, -4.7), (71.35, -4.7))
path("CELL_N", B, 0.3, (24.75, -7.1), (25.9, -7.1), (28.3, -4.7), (61.2, -4.7))
via("CELL_N", 61.2, -4.7)
path("CELL_N", F, 0.3, (62.55, -4.7), (59.3, -4.7), (58.5, -3.9), (58.5, -3.7625))
path("VCELL", F, 0.3, (26.9, -1.35), (26.9, -2.35))
via("VCELL", 26.9, -2.35)
path("VCELL", B, 0.3, (26.9, -2.35), (27.0, -2.25), (77.4, -2.25), (77.85, -1.8))
path("VCELL", B, 0.3, (61.1, -2.25), (61.1, -1.9875))
via("VCELL", 61.1, -1.9875); via("VCELL", 77.85, -1.8)
path("VCELL", F, 0.3, (61.1, -1.9875), (60.1, -1.9875))
path("VCELL", F, 0.3, (77.85, -1.8), (77.85, -2.8375))
path("PROT2_VDD", F, SIG, (62.55, -3.75), (60.1, -3.75))
path("PROT2_VDD", F, SIG, (60.1, -3.8125), (59.3, -3.0125), (59.3, -2.8375), (58.5, -2.0375))
path("FET2_OC", F, SIG, (65.25, -2.8), (67.5, -2.8))
path("FET2_OD", F, SIG, (65.25, -4.7), (67.5, -4.7))
path("FET2_D", F, 0.4, (67.5, -3.75), (70.2, -3.75))
path("PROT2_CS", F, SIG, (65.25, -3.75), (63.9, -3.75))
via("PROT2_CS", 63.9, -3.75); via("PROT2_CS", 75.25, -4.75)
path("PROT2_CS", B, SIG, (63.9, -3.75), (74.25, -3.75), (75.25, -4.75))
path("PROT2_CS", F, SIG, (75.25, -4.75), (76.3, -4.6625))
path("GND", F, 0.6, (70.2, -2.8), (70.2, -1.6), (69.3, -1.6))
via("GND", 70.2, -1.6); via("GND", 69.3, -1.6)
# dead-cell lockout: U5's supply; its output back to Q3, pull-up R18 there
path("DET_VIN", F, SIG, (74.5375, -3.75), (77.0, -3.75), (77.85, -4.6), (77.85, -4.6625))
path("DET_VIN", F, SIG, (74.1375, -3.75), (74.1375, -6.5))
path("DET_OUT", F, SIG, (72.6625, -2.8), (71.6, -2.8), (71.45, -2.95))
via("DET_OUT", 71.45, -2.95); via("DET_OUT", 25.95, -2.7); via("DET_OUT", 26.1, -0.2)
path("DET_OUT", B, SIG, (71.45, -2.95), (26.2, -2.95), (25.95, -2.7), (25.95, -0.35), (26.1, -0.2))
path("DET_OUT", F, SIG, (26.1, -0.2), (25.9, -0.4), (25.1125, -0.4))
path("DET_OUT", F, SIG, (25.95, -2.7), (25.95, -3.2), (26.8, -4.05))
path("VCELL", F, 0.3, (23.2875, -0.4), (23.2875, -1.35))
# Q1's gate: Q3, R9; R10 across Q1
path("Q1_GATE", F, SIG, (29.1375, -2.25), (29.1375, -5.0))
path("Q1_GATE", F, SIG, (29.1375, -3.3125), (30.9, -3.3125))
path("VBUS", F, SIG, (30.9, -1.4875), (31.9, -1.4875))
via("VBUS", 31.9, -1.4875)
path("VBUS", B, SIG, (31.9, -1.4875), (31.9, -0.35))
path("VCELL", F, 0.3, (27.2875, 1.2), (27.2875, -1.3))
path("BAT", F, 0.3, (29.1125, 1.2), (29.1125, -0.35))
# BAT: C5 -> charger output, sense pin (FB) under the chip
path("BAT", F, 0.5, (31.1, -0.35), (34.0, -0.35), (34.3, -0.65), (34.3, -2.6), (35.12, -3.42), (36.095, -3.42))
path("BAT", F, SIG, (36.095, -3.42), (36.095, -1.96), (39.905, -1.96), (39.905, -3.42))
# VBUS: C4, charger input; temperature divider from the back
path("VBUS", F, 0.4, (35.2, -0.35), (35.4, -0.15), (35.4, 2.62), (36.095, 2.62))
path("VBUS", F, 0.4, (35.4, 2.62), (34.7575, 3.2625), (34.5, 3.2625))
path("VBUS", F, SIG, (30.85, 2.0275), (30.3, 1.4775), (30.3, 0.5))
via("VBUS", 30.3, 0.5)
path("VBUS", B, SIG, (30.3, 0.5), (30.3, -0.35))
path("VBUS_RC", F, 0.4, (34.5, 1.5375), (32.875, 1.5375))                  # C4 -> R14, damps USB plug-in
path("GND", F, 0.4, (32.9, 3.3125), (32.0125, 3.3125), (31.9, 3.2))
via("GND", 31.9, 3.2)
via("GND", 34.2, 0.4)
path("GND", F, 0.4, (37.365, 2.62), (37.365, 0.3))                      # charger pin 3 into its pad
path("ISET", F, SIG, (38.635, 2.62), (38.635, 1.1), (40.9, 1.1), (41.6875, 0.3125), (41.6875, -0.9))
path("ISET2", F, SIG, (43.5125, -0.9), (43.5125, -2.5))
# NTC at the outer edge -> between SW1 and SW2 -> B.Cu under the pinky key's track -> divider -> charger pin 1
path("TEMP", F, SIG, (-8.4, 15.8875), (-7.2, 14.6875), (-7.2, 8.2), (-6.8, 7.8), (8.5, 7.8), (8.9, 7.4), (12.2, 7.4), (14.0, 5.6))
via("TEMP", 14.0, 5.6); via("TEMP", 14.0, 3.6)                           # clear of the bare-metal blades on both faces
path("TEMP", B, SIG, (14.0, 5.6), (14.0, 3.6))
path("TEMP", F, SIG, (14.0, 3.6), (14.0875, 3.5125), (26.8, 3.5125), (27.4875, 4.2), (39.4, 4.2), (39.905, 3.695), (39.905, 2.62))
path("TEMP", F, SIG, (27.4875, 4.2), (27.4875, 3.2))
path("TEMP", F, SIG, (30.85, 4.2), (30.85, 3.8525))

# ---------------------------------------------------------------- USB-C
# every track leaves on its pad's center line. VBUS: one U around the CC resistors' inner pads; B.Cu down between the switch holes to the charger
BAR = 42.2
path("VBUS", F, PWR, (0.9, 46.05), (0.9, BAR + 0.6), (0.3, BAR), (-3.3, BAR), (-3.9, BAR + 0.6), (-3.9, 46.05))
via("VBUS", 0.6, BAR + 0.3); via("VBUS", 35.2, -0.35)
path("VBUS", B, PWR, (0.6, BAR + 0.3), (2.6, BAR - 1.7), (2.6, 32.9), (20.0, 15.5), (20.0, 9.7), (30.05, -0.35), (35.2, -0.35))
path("CC1", F, SIG, (-0.25, 46.06), (-0.25, 43.6))
path("CC2", F, SIG, (-3.25, 46.06), (-3.25, 43.6))
# full-speed pair: DP pads (B6, A6) join at the DP via, DN pads (A7, B7) join on B.Cu, then one straight run there (DN above / left of DP)
DPV, DNV = (-1.25, 43.6), 44.9
path("USB_DP", F, SIG, (-2.25, 46.06), (-2.25, DPV[1] + 1.0), DPV)
path("USB_DP", F, SIG, (-1.25, 46.06), DPV)
path("USB_DN", F, SIG, (-1.75, 46.06), (-1.75, DNV))
path("USB_DN", F, SIG, (-0.75, 46.06), (-0.75, DNV))
via("USB_DP", *DPV); via("USB_DN", -1.75, DNV, 0.5); via("USB_DN", -0.75, DNV, 0.5)   # 0.5: tracks pass at the pads' 0.5 pitch
P2 = 0.35                                                                 # pair pitch
DN, E = 40.6, P2 * math.sqrt(2)
S2, R0, YB = 103.3, 86.3, 33.65                                         # x + y of the 45 degree run, chip-side x, y under L1
# through the ESD array U6: up to F.Cu, straight across pins 1-6 and 3-4, back down. VBUS reaches pin 5 from the back, between the pin rows
U6Y = 44.4
path("USB_DN", B, SIG, (-1.75, DNV), (2.35, DNV), (2.8, U6Y + 0.95)); via("USB_DN", 2.8, U6Y + 0.95)
path("USB_DP", B, SIG, DPV, (2.65, DPV[1]), (2.8, U6Y - 0.95)); via("USB_DP", 2.8, U6Y - 0.95)
path("USB_DN", F, SIG, (2.8, U6Y + 0.95), (7.35, U6Y + 0.95), (8.1, 44.6), (9.0, 44.6)); via("USB_DN", 9.0, 44.6)
path("USB_DP", F, SIG, (2.8, U6Y - 0.95), (8.4, U6Y - 0.95)); via("USB_DP", 8.4, U6Y - 0.95)
path("VBUS", B, 0.4, (2.05, 41.05), (5.4, U6Y)); via("VBUS", 5.4, U6Y)
path("VBUS", F, 0.4, (5.4, U6Y), (6.75, U6Y))
path("GND", F, 0.4, (4.05, U6Y), (2.8, U6Y)); via("GND", 2.8, U6Y)          # shortest way to ground for the surge
path("USB_DN", B, SIG, (9.0, 44.6), (9.0, DN + 0.5), (9.5, DN), (S2 - DN, DN), (S2 - YB, YB), (R0 - 1.5, YB), (R0, YB + 1.5), (R0, 44.9))
path("USB_DP", B, SIG, (8.4, U6Y - 0.95), (8.4, 42.5), (9.0 - P2, 42.25), (9.0 - P2, DN + 0.5 - E + P2), (9.5 - E + P2, DN - P2), (S2 - E - DN + P2, DN - P2),
     (S2 - E - YB + P2, YB - P2), (R0 - 1.5 + E - P2, YB - P2), (R0 + P2, YB + 1.5 - E + P2), (R0 + P2, 43.15), (87.1, 43.6), (87.1, 44.0))
via("USB_DN", R0, 44.9); via("USB_DP", 87.1, 44.0)
path("USB_DN", F, SIG, (85.15, 44.4), (85.8, 44.4), (R0, 44.9))
path("USB_DP", F, SIG, (85.15, 44.0), (87.1, 44.0))

# ---------------------------------------------------------------- test pads: each beside its lane, no via in a pad
via("CELL_M", 51.2, -3.7); path("CELL_M", F, 0.6, (51.2, -3.7), (50.05, -3.7), (49.75, -3.4))
via("CELL_N", 56.5, -4.7); path("CELL_N", F, 0.3, (56.5, -4.7), (56.5, -2.4))
via("VCELL", 55.2, -2.25); path("VCELL", F, 0.3, (55.2, -2.25), (54.35, -2.25), (54.0, -2.6))
path("BAT", F, 0.3, (39.905, -3.42), (39.985, -3.5), (44.5, -3.5), (45.0, -3.0), (45.0, -2.1), (46.2, -0.9))
path("VBUS", F, 0.3, (-3.3, BAR), (-6.5, BAR), (-7.0, BAR + 0.5), (-7.0, 44.4))

# ---------------------------------------------------------------- key pads: F.Cu and B.Cu pad of each switch, tied between its holes
TIE = [(2.5, 5.0), (1.5, 4.0), (-2.2, 4.0)]                             # switch frame, y up; via at the last point
def ties(board):
    for n in range(1, 19):
        fp = board.FindFootprintByReference(f"SW{n}")
        net = next(p.GetNetname() for p in fp.Pads() if p.GetNumber() == "1").lstrip("/")
        cx, cy = pcbnew.ToMM(fp.GetPosition().x) - ORIGIN[0], ORIGIN[1] - pcbnew.ToMM(fp.GetPosition().y)
        a = math.radians(fp.GetOrientationDegrees())
        def w(p):
            return cx + p[0] * math.cos(a) - p[1] * math.sin(a), cy + p[0] * math.sin(a) + p[1] * math.cos(a)
        yield (net, F, SIG, [w(p) for p in TIE]), (net, B, SIG, [w(TIE[-1]), w((-2.2, 5.0))]), (net, *w(TIE[-1]))

def netof(board, name):
    n = board.FindNet("GND" if name == "GND" else f"/{name}")
    if n is None:
        sys.exit(f"net {name} not on board")
    return n

def add_track(board, net, layer, w, a, b):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(mm(*a)); t.SetEnd(mm(*b)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(layer); t.SetNet(net); t.SetLocked(True)
    board.Add(t)

def add_via(board, net, x, y, d=0.6):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(mm(x, y)); v.SetWidth(pcbnew.FromMM(d)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(net); v.SetLocked(True)
    board.Add(v)

def main():
    board = pcbnew.LoadBoard(str(BRD))
    for t in list(board.GetTracks()) + list(board.Zones()):
        board.Delete(t)
    tracks, vias = list(TRACKS), list(VIAS)
    for f, b, v in ties(board):
        tracks += [f, b]; vias.append(v)
    n, length = 0, 0.0
    for net, layer, w, pts in tracks:
        at = []
        for p in pts:
            if p[0] == "pad":        # key(): the pad must be where the path expects it
                fp = board.FindFootprintByReference(p[1])
                q = next(q for q in fp.Pads() if q.GetNumber() == "1" and q.IsOnLayer(layer))
                got = pcbnew.ToMM(q.GetPosition().x) - ORIGIN[0], ORIGIN[1] - pcbnew.ToMM(q.GetPosition().y)
                if q.GetNetname() != f"/{net}" or math.dist(got, p[2]) > 0.02:
                    sys.exit(f"{net}: {p[1]} pad is {q.GetNetname()} at {got}, path ends at {p[2]}")
                p = got if len(at) == 0 or abs(got[1] - at[-1][1]) > 0.02 else (got[0], at[-1][1])
            at.append(p)
        for a, b in zip(at, at[1:]):
            add_track(board, netof(board, net), layer, w, a, b); n += 1; length += math.dist(a, b)
    for net, *at in vias:
        add_via(board, netof(board, net), *at)
    pcbnew.SaveBoard(str(BRD), board)
    print(f"{len(tracks)} paths, {n} segments, {length:.0f} mm, {len(vias)} vias")

if __name__ == "__main__":
    main()
