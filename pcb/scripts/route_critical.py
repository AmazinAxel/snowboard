#!/usr/bin/env kpy
"""Hand-defined, locked copper for the nets where geometry matters: antenna feed, crystal, DC-DC loop, VINTA,
MCU/ZIF supply stubs, U1/U2 thermal vias. Run after place_parts.py, before route_nets.py (which keeps this copper).

    kpy pcb/scripts/route_critical.py       # deletes ALL tracks/vias/zones first

Coordinates = ergogen mm (y up), same as place_parts.PLACE.
"""
import sys
from pathlib import Path
import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
from place_keys import BRD, mm  # noqa: E402

F, B = pcbnew.F_Cu, pcbnew.B_Cu
TRACKS = [  # net, layer, width, points
    ("ANT", F, 0.3, [(82.8, 45.05), (82.8, 46.0), (81.0, 47.8)]),
    ("ANT", F, 0.6, [(81.0, 47.8), (78.0, 50.8)]),
    ("ANT", F, 0.5, [(78.0, 50.8), (76.9, 51.9), (76.9, 52.1)]),
    ("ANT", F, 0.5, [(79.7, 47.76), (80.5, 48.3)]),
    ("XI", F, 0.2, [(83.6, 45.05), (83.6, 47.8)]),
    ("XO", F, 0.2, [(84.0, 45.05), (84.0, 47.0), (84.45, 47.45), (84.45, 49.35), (84.95, 49.85), (85.55, 49.85)]),
    ("VINTA", F, 0.2, [(83.2, 45.05), (83.2, 46.25), (81.6, 47.85), (81.45, 49.09)]),
    # DC-DC: C3 (input) hugs pins 5/6 with VSW passing between its pads, L1 below, C1 + pin 4 on one trunk
    ("VSW", F, 0.2, [(84.4, 40.95), (84.4, 37.4)]),
    ("VSW", F, 0.5, [(84.4, 37.0), (84.4, 36.65)]),
    ("VDCI", F, 0.2, [(84.0, 40.95), (84.0, 39.1), (83.9, 39.0), (82.9, 39.0), (82.62, 38.72)]),
    ("VDCI", F, 0.4, [(82.62, 38.72), (82.62, 34.35), (84.4, 34.35)]),
    ("VDCI", F, 0.4, [(82.62, 38.72), (82.4, 38.7)]),
    ("VDCI", F, 0.4, [(82.62, 37.86), (81.75, 37.86)]),
    ("VDCI", B, 0.3, [(82.4, 38.7), (82.4, 43.3), (81.0, 44.7)]),  # VDCIA, under the chip
    ("VDCI", F, 0.2, [(81.0, 44.7), (81.3, 44.4), (82.15, 44.4)]),
    ("BAT", F, 0.2, [(84.8, 40.95), (84.8, 38.9), (85.1, 38.5)]),
    ("BAT", F, 0.25, [(83.68, 19.75), (82.4, 19.75)]),
    ("BAT", F, 0.4, [(82.4, 19.75), (81.6, 19.75)]),
    # ground stubs the pours can't reach well
    ("GND", F, 0.8, [(74.8, 52.1), (74.8, 51.1)]),              # antenna shorting leg into the ground edge
    ("GND", F, 0.2, [(83.68, 20.25), (82.8, 20.25), (82.3, 20.75), (81.4, 20.75)]),
    ("GND", F, 0.4, [(81.75, 36.14), (81.75, 35.2)]),
    # U1's exposed pad is its only ground: wide B.Cu spine up to the antenna's ground edge (RF return), and down to C1/C3
    ("GND", B, 1.2, [(84.2, 43.0), (84.2, 50.6)]),
    ("GND", B, 0.8, [(84.2, 43.0), (84.2, 38.65), (83.75, 38.2)]),
    ("GND", B, 0.6, [(83.75, 38.2), (83.75, 35.2), (81.75, 35.2)]),
    ("CELL_P", F, 0.6, [(14.0, -4.2), (14.0, -2.9), (15.4, -1.5)]),      # cell + to the fuse
    ("VCELL", F, 0.6, [(17.525, -1.5), (18.025, -1.0), (27.4, -1.0), (27.7, -1.3)]),  # to the reverse-polarity FET
    ("VCELL", F, 0.3, [(26.01, -1.0), (26.01, -2.25)]),
    # cell - through the protection FETs; U3 senses CELL_N at J4 over its own B.Cu track
    ("CELL_N", F, 0.6, [(18.2, -4.2), (18.47, -3.93), (20.94, -3.93)]),
    ("CELL_N", F, 0.3, [(20.79, -3.93), (20.79, -2.25)]),
    ("CELL_N", B, 0.3, [(18.2, -4.2), (18.47, -3.93), (29.75, -3.93)]),
    ("CELL_N", F, 0.3, [(29.75, -3.93), (28.53, -3.93)]),
    ("FET_D", F, 0.5, [(20.94, -4.88), (23.64, -4.88)]),
    ("FET_OD", F, 0.2, [(23.64, -3.93), (25.83, -3.93)]),
    ("FET_OC", F, 0.2, [(23.64, -5.83), (25.83, -5.83)]),
    ("PROT_CS", F, 0.2, [(25.83, -4.88), (26.75, -4.88), (26.9, -5.03), (26.9, -7.5)]),
    ("PROT_VDD", F, 0.2, [(28.53, -4.88), (27.45, -4.88), (27.45, -3.41), (27.2, -3.16), (24.6, -3.16), (24.19, -2.75), (24.19, -2.25)]),
    ("PROT_VDD", F, 0.2, [(24.19, -2.25), (22.56, -2.25)]),
    ("GND", F, 0.5, [(20.94, -5.83), (19.6, -5.83), (19.3, -6.4)]),
    # USB full-speed pair: J1 row A/B ties, then side by side (DN above) through the channel below the top row.
    ("USB_DN", F, 0.2, [(-1.75, 46.06), (-1.8, 44.9)]),
    ("USB_DN", B, 0.2, [(-1.8, 44.9), (-0.6, 44.9)]),
    ("USB_DP", F, 0.2, [(-2.25, 46.06), (-2.25, 45.4), (-2.38, 45.27), (-2.38, 44.3), (-1.98, 43.9), (-1.25, 43.9)]),
    ("USB_DN", F, 0.2, [(-0.75, 46.06), (-0.6, 44.9), (-0.6, 43.2), (0.2, 42.4), (5.4, 42.4)]),
    ("USB_DP", F, 0.2, [(-1.25, 46.06), (-1.25, 43.0), (-0.3, 42.05), (4.6, 42.05), (4.9, 41.75)]),
    ("USB_DN", B, 0.2, [(5.4, 42.4), (7.2, 40.6), (58.6, 40.6), (67.2, 32.0), (87.5, 32.0), (88.25, 32.75),
                        (88.25, 44.85)]),
    ("USB_DP", B, 0.2, [(4.9, 41.75), (5.55, 41.75), (7.05, 40.25), (58.45, 40.25), (67.05, 31.65), (87.65, 31.65), (88.95, 32.95), (88.95, 44.0)]),
    ("USB_DN", F, 0.2, [(88.25, 44.85), (87.8, 44.4), (86.25, 44.4)]),   # DP/DN swap sides here: pins on F, pair on B
    ("USB_DP", F, 0.2, [(88.95, 44.0), (86.25, 44.0)]),
]
VIAS = [  # net, x, y
    ("USB_DN", -1.8, 44.9), ("USB_DN", -0.6, 44.9), ("USB_DN", 5.4, 42.4), ("USB_DN", 88.25, 44.85),
    ("USB_DP", 4.9, 41.75), ("USB_DP", 88.95, 44.0),
    ("GND", 81.4, 20.75), ("GND", 83.75, 38.2), ("GND", 81.75, 35.2), ("GND", 84.2, 50.6),
    ("VDCI", 82.4, 38.7), ("VDCI", 81.0, 44.7), ("CELL_N", 29.75, -3.93), ("GND", 19.3, -6.4),
    *[("GND", 35.8 + dx, 1.2 + dy) for dx in (-1.35, 1.35) for dy in (-0.7, 0.7)],  # charger heat into both pours
]

def netof(board, name):
    n = board.FindNet("GND" if name == "GND" else f"/{name}")
    if n is None:
        sys.exit(f"net {name} not on board")
    return n

def add_track(board, net, layer, w, a, b, lock=True):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(mm(*a)); t.SetEnd(mm(*b)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(layer); t.SetNet(net); t.SetLocked(lock)
    board.Add(t)

def add_via(board, net, x, y, lock=True):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(mm(x, y)); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(net); v.SetLocked(lock)
    board.Add(v)

def main():
    board = pcbnew.LoadBoard(str(BRD))
    for t in list(board.GetTracks()):
        board.Delete(t)
    for z in list(board.Zones()):
        board.Delete(z)
    for net, layer, w, pts in TRACKS:
        for a, b in zip(pts, pts[1:]):
            add_track(board, netof(board, net), layer, w, a, b)
    for net, x, y in VIAS:
        add_via(board, netof(board, net), x, y)
    pcbnew.SaveBoard(str(BRD), board)
    print(f"critical routes: {len(TRACKS)} paths, {len(VIAS)} vias")

if __name__ == "__main__":
    main()
