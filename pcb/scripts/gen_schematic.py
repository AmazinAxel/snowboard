#!/usr/bin/env python
"""Generate pcb/snowboard.kicad_sch from the design in docs/ (pcb.md, pinout.md, power.md, bom.md).

Single sheet, identical for both halves. Every connection is a net label on a pin end
(no wires), so nets are exactly the table below. Rerun after edits:
    python pcb/scripts/gen_schematic.py && kicad-cli sch erc pcb/snowboard.kicad_sch
"""
import os, sys, uuid
from pathlib import Path
import sexpdata as S

ROOT = Path(__file__).resolve().parents[1]
STOCK = Path(os.environ.get("KICAD_SYMBOL_DIR", "")) if os.environ.get("KICAD_SYMBOL_DIR") else None
PROJECT = "snowboard"
SYM = S.Symbol

def find_stock():
    if STOCK and STOCK.exists():
        return STOCK
    import glob
    hits = glob.glob("/nix/store/*-kicad-symbols-*/share/kicad/symbols")
    if not hits:
        sys.exit("KiCad stock symbols not found; set KICAD_SYMBOL_DIR")
    return Path(sorted(hits)[-1])

def kids(x, name):
    return [e for e in x if isinstance(e, list) and e and e[0] == SYM(name)]

_libs = {}
def load_lib(path):
    if path not in _libs:
        _libs[path] = S.loads(path.read_text())
    return _libs[path]

def get_symbol(lib_id):
    lib, name = lib_id.split(":")
    path = ROOT / "lib" / "snowboard.kicad_sym" if lib == "snowboard" else find_stock() / f"{lib}.kicad_sym"
    for s in kids(load_lib(path), "symbol"):
        if s[1] == name:
            s = S.loads(S.dumps(s))  # deep copy
            s[1] = lib_id
            return s
    sys.exit(f"symbol {lib_id} not found")

def pins_of(sym):
    out = []
    for sub in kids(sym, "symbol"):
        for p in kids(sub, "pin"):
            at = kids(p, "at")[0]
            out.append((kids(p, "number")[0][1], kids(p, "name")[0][1], float(at[1]), float(at[2]), int(at[3]) if len(at) > 3 else 0, p))
    return out

# Electrical types for imported (EasyEDA) symbols, which arrive all "unspecified".
PIN_TYPES = {
    "snowboard:CH592X_C42442063": lambda num, name: (
        "power_in" if name in ("VIO33/VDD33", "EP") else
        "passive" if name in ("VSW", "VDCID", "VDCIA", "VINTA", "ANT", "X32MI", "X32MO") else
        "bidirectional"),
    "snowboard:CN3058E": lambda num, name: {
        "VIN": "power_in", "GND": "power_in", "EP": "power_in", "BAT": "power_out",
        "~{DONE}": "open_collector", "~{CHRG}": "open_collector"}.get(name, "input"),
    "snowboard:LN61CN24": lambda num, name: {"OUT": "open_collector", "GND": "power_in"}.get(name, "passive"),
    "Battery_Management:DW01A": lambda num, name: "passive",   # supply comes through R6 and the cell, no power-output pin
    "snowboard:X322532MOB4SI": lambda num, name: "passive",
    "snowboard:FPC-05FB-6PH20": lambda num, name: "passive",
    "snowboard:HC-TYPEC-16P-MM0.54-5A-01": lambda num, name: "passive",
}

_NS = uuid.UUID("6f1d3c52-6a0e-4b0b-9d55-5b2f0d1e7a10")
def u(key):
    """Deterministic: same key -> same UUID, so regen keeps PCB footprint links (schematic parity)."""
    return str(uuid.uuid5(_NS, key))


# ---------------------------------------------------------------- design
# Layout mirrors v1: dashed functional blocks with titles, short wire stub + net label on every
# pin, GND as power symbols. Positions in mm on A3; everything snapped to the 1.27 grid.
MCU_KEY_PINS = {  # pin number -> GPIO name, in SW1..SW18 order (place_keys.py KEYMAP). Planar order: walking around
    # the chip meets the keys in the order their tracks leave, so route_board.py needs no key via except the boot key's.
    # 24 GPIO = 18 keys + USB(2) + trackpad(4). SW17 must stay PB22 (boot).
    "17": "PB7", "1": "PA10", "30": "PA13",   # pinky  bottom, home, top
    "7": "PA6", "32": "PA11", "29": "PA14",   # ring
    "8": "PA7", "31": "PA12", "26": "PA4",    # middle
    "13": "PB13", "2": "PB6", "27": "PA5",    # index
    "14": "PB12", "3": "PB0", "28": "PA15",   # inner
    "18": "PB4", "20": "PB22", "19": "PB23",  # thumbs near, home, far
}
mcu_nets = {
    "6": "BAT", "33": "GND",
    "5": "VSW", "4": "VDCI", "25": "VDCI", "23": "VINTA",
    "22": "XI", "21": "XO", "24": "ANT",
    "16": "USB_DN", "15": "USB_DP",
    "12": "TP_SDA", "11": "TP_SCL", "9": "TP_RDY",   # PA8, PA9: next to SCL/SDA in ZIF pin order
    "10": "TP_NRST",  # trackpad hard reset (hang recovery), open-drain in firmware
}
mcu_nets.update({n: f"KEY_{g}" for n, g in MCU_KEY_PINS.items()})

FP_R = "Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"
FP_C = "Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder"
FP_SW = "snowboard:SW_Choc_v1_Hotswap_Reversible"

# (title, x0, y0, x1, y1)
BLOCKS = [
    ("MCU (CH592X) + DC-DC, crystal, antenna", 15, 20, 215, 120),
    ("USB-C", 220, 20, 305, 80),
    ("Charger (CN3058E, 3.6 V CV, 119 mA)", 310, 20, 405, 80),
    ("Battery (LiFePO4)", 220, 85, 270, 120),
    ("Power flags", 275, 85, 335, 120),
    ("Cell protection: fuse + HY2112 + FET pair in the minus lead (power.md)", 15, 190, 215, 245),
    ("Reversed-cell gate for Q1", 220, 190, 300, 245),
    ("Charge temperature window", 305, 190, 405, 245),
    ("Trackpad ZIF (both halves)", 340, 85, 405, 150),
    ("Mounting", 340, 153, 405, 185),
    ("SWD holes (WCH-LinkE), no part", 15, 248, 75, 285),
    ("Second, independent protection stage (power.md)", 80, 248, 215, 285),
    ("Dead-cell lockout (drives Q3)", 220, 248, 300, 285),
    ("Test pads, bare copper (verification.md)", 305, 248, 405, 285),
    ("Keys: direct pin, GPIO -> switch -> GND (MCU pull-up).", 15, 125, 335, 185),
]

parts = [
    # MCU block
    ("U1", "snowboard:CH592X_C42442063", "CH592X", "snowboard:QFN-32_L4.0-W4.0-P0.40-BL-EP2.8_HandSolder", "C42442063", "LR", 115, 55, mcu_nets),
    ("L1", "Device:L", "10uH shielded 1.35A", "Inductor_SMD:L_1008_2520Metric", "C207871", "LR", 30, 105, {"1": "VSW", "2": "VDCI"}),
    ("C1", "Device:C", "4.7uF", FP_C, "C380325", "LR", 50, 105, {"1": "VDCI", "2": "GND"}),
    ("C2", "Device:C", "2.2uF", FP_C, "C23630", "LR", 70, 105, {"1": "VINTA", "2": "GND"}),
    ("C3", "Device:C", "4.7uF", FP_C, "C380325", "LR", 90, 105, {"1": "BAT", "2": "GND"}),
    # VDCIA needs its own cap at the pin, not through a via (datasheet pin table; WCH CH592 EVT schematic C6 and PCB notes 2B)
    ("C6", "Device:C", "2.2uF", FP_C, "C23630", "LR", 111, 105, {"1": "VDCI", "2": "GND"}),
    ("Y1", "Device:Crystal_GND24", "32MHz 12pF", "snowboard:CRYSTAL-SMD_4P-L3.2-W2.5-BL_HandSolder", "C141794", "LR", 135, 105,
        {"1": "XI", "3": "XO", "2": "GND", "4": "GND"}),
    ("AE1", "Device:Antenna_Shield", "2.4GHz IFA (TI SWRA117D)", "snowboard:ANT_IFA_TI_SWRA117D", "", "LR", 185, 100,
        {"1": "ANT", "2": "GND"}),
    # Antenna feed is direct; one empty shunt pad pair for tuning
    ("C7", "Device:C", "DNP", FP_C, "", "DNP", 155, 85, {"1": "ANT", "2": "GND"}),
    # USB-C (pcb.md): HCTL MM2.4, 2.4 mm sink = centered on a 1.6 mm board. Pads identical to the MM0.54 (same symbol/footprint)
    ("J1", "snowboard:HC-TYPEC-16P-MM0.54-5A-01", "USB-C", "snowboard:USB-C-SMD_HC-TYPE-C-16P-CB0.8", "C5345942", "LR", 245, 50,
        {"A1B12": "GND", "B1A12": "GND", "0": "GND", "A4B9": "VBUS", "B4A9": "VBUS",
         "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
         "A8": None, "B8": None}),
    ("R2", "Device:R", "5.1k", FP_R, "C23186", "LR", 280, 50, {"1": "CC1", "2": "GND"}),
    ("R3", "Device:R", "5.1k", FP_R, "C23186", "LR", 295, 50, {"1": "CC2", "2": "GND"}),
    # ESD array across D+, D- and VBUS, tracks run through it (USBLC6-2SC6 = same pinout as the 2P6 symbol; the stock 2SC6 symbol only "extends" it)
    ("U6", "Power_Protection:USBLC6-2P6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6_Handsoldering", "C2827654", "LR", 262, 68,
        {"1": "USB_DN", "2": "GND", "3": "USB_DP", "4": "USB_DP", "5": "VBUS", "6": "USB_DN"}),
    # Charger (power.md)
    # CN3058E: I = 1218 V / RISET; R1 + R8 = 2x 5.1k in series = 10.2k -> ~119 mA. FB on BAT = 3.6 V CV. TEMP = NTC window, never GND (disables it)
    ("U2", "snowboard:CN3058E", "CN3058E", "snowboard:SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL-EP3.3_HandSolder", "C112011", "LR", 345, 50,
        {"1": "TEMP", "2": "ISET", "3": "GND", "4": "VBUS", "5": "BAT", "6": None, "7": None, "8": "BAT", "9": "GND"}),
    ("R1", "Device:R", "5.1k", FP_R, "C23186", "LR", 370, 50, {"1": "ISET", "2": "ISET2"}),
    ("R8", "Device:R", "5.1k", FP_R, "C23186", "LR", 382, 50, {"1": "ISET2", "2": "GND"}),
    # Temperature window (power.md): charges at ~5..45 C only. R13 = NTC at the board edge, facing the cell. Open NTC = no charge
    ("R11", "Device:R", "5.1k", FP_R, "C23186", "LR", 325, 215, {"1": "VBUS", "2": "TEMP"}),
    ("R12", "Device:R", "100k", FP_R, "C25803", "LR", 350, 215, {"1": "TEMP", "2": "GND"}),
    ("R13", "Device:Thermistor_NTC", "10k B3950 1%", FP_R, "C52155406", "LR", 375, 215, {"1": "TEMP", "2": "GND"}),
    # C4 + R14 damp the ring of cable + ceramic cap at USB plug-in: VIN abs max is 6.5 V (power.md). Never 0 ohm
    ("C4", "Device:C", "4.7uF", FP_C, "C380325", "LR", 395, 50, {"1": "VBUS", "2": "VBUS_RC"}),
    ("R14", "Device:R", "1.5", FP_R, "C22769", "LR", 370, 70, {"1": "VBUS_RC", "2": "GND"}),
    ("C5", "Device:C", "4.7uF", FP_C, "C380325", "LR", 395, 70, {"1": "BAT", "2": "GND"}),  # charger BAT cap (U2 is far from U1/C3)
    # Battery
    # Cell leads soldered straight to the board; holes work from either face
    ("J4", "Connector_Generic:Conn_01x02", "Cell wires +/-", "Connector_Wire:SolderWire-0.25sqmm_1x02_P4.2mm_D0.65mm_OD1.7mm", "", "LR", 237, 102,
        {"1": "CELL_P", "2": "CELL_N"}),
    # Bare cell (power.md): PTC in the plus lead, HY2112 + common-drain FET pair in the minus lead. CELL_N is NOT GND
    ("F1", "Device:Polyfuse", "200mA hold", "Fuse:Fuse_0805_2012Metric_Pad1.15x1.40mm_HandSolder", "C516070", "LR", 30, 215, {"1": "CELL_P", "2": "VCELL"}),
    ("U3", "Battery_Management:DW01A", "HY2112-AB", "Package_TO_SOT_SMD:SOT-23-6_Handsoldering", "C168763", "LR", 85, 215,  # same pinout as DW01A
        {"1": "FET_OD", "2": "PROT_CS", "3": "FET_OC", "4": None, "5": "PROT_VDD", "6": "CELL_N"}),
    ("Q2", "snowboard:FS8205A", "FS8205A", "Package_TO_SOT_SMD:SOT-23-6_Handsoldering", "C2830320", "LR", 125, 215,
        {"1": "CELL_N", "2": "FET_D", "3": "CELL_M", "4": "FET_OC", "5": "FET_D", "6": "FET_OD"}),
    ("R6", "Device:R", "470", FP_R, "C23179", "LR", 155, 215, {"1": "VCELL", "2": "PROT_VDD"}),
    ("R7", "Device:R", "470", FP_R, "C23179", "LR", 175, 215, {"1": "GND", "2": "PROT_CS"}),
    ("C8", "Device:C", "100nF", FP_C, "C14663", "LR", 195, 215, {"1": "PROT_VDD", "2": "CELL_N"}),
    # Second stage in series: other maker's chip, own FET pair, own supply filter. Both chips sit straight on the cell (VSS = CELL_N), so a
    # trip of one never cuts the other's supply and USB can wake both. Any one failed part leaves the other stage working.
    ("U4", "Battery_Management:DW01A", "FH2112CB", "Package_TO_SOT_SMD:SOT-23-6_Handsoldering", "C2929063", "LR", 112, 265,
        {"1": "FET2_OD", "2": "PROT2_CS", "3": "FET2_OC", "4": None, "5": "PROT2_VDD", "6": "CELL_N"}),
    ("Q4", "snowboard:FS8205A", "FS8205A", "Package_TO_SOT_SMD:SOT-23-6_Handsoldering", "C2830320", "LR", 148, 265,
        {"1": "CELL_M", "2": "FET2_D", "3": "GND", "4": "FET2_OC", "5": "FET2_D", "6": "FET2_OD"}),
    ("R15", "Device:R", "470", FP_R, "C23179", "LR", 172, 265, {"1": "VCELL", "2": "PROT2_VDD"}),
    ("R16", "Device:R", "470", FP_R, "C23179", "LR", 186, 265, {"1": "GND", "2": "PROT2_CS"}),
    ("C9", "Device:C", "100nF", FP_C, "C14663", "LR", 200, 265, {"1": "PROT2_VDD", "2": "CELL_N"}),
    # Dead-cell lockout: open-drain 2.4 V detector holds Q3 off, so a cell under ~2 V never gets charge current through Q1
    ("U5", "snowboard:LN61CN24", "LN61CN2402", "Package_TO_SOT_SMD:SOT-23", "C141418", "LR", 243, 265, {"1": "DET_OUT", "2": "GND", "3": "DET_VIN"}),
    ("R17", "Device:R", "5.1k", FP_R, "C23186", "LR", 265, 265, {"1": "VCELL", "2": "DET_VIN"}),   # limits current with a reversed cell; < 10k
    ("C10", "Device:C", "100nF", FP_C, "C14663", "LR", 277, 265, {"1": "DET_VIN", "2": "GND"}),
    ("R18", "Device:R", "100k", FP_R, "C25803", "LR", 289, 265, {"1": "VCELL", "2": "DET_OUT"}),
    # Reverse-polarity FET: drain = cell, source = BAT. Gate low (on) only while Q3 sees a good cell; with a reversed or dead cell R9
    # holds it at VBUS, so the charger can't switch it on. R10 lifts VCELL after a U3 trip, else Q3 stays off and USB can't revive it.
    # On battery VBUS is dead: R9 costs nothing.
    ("Q1", "Transistor_FET:TP0610T", "HL2305", "Package_TO_SOT_SMD:SOT-23", "C28646261", "LR", 257, 105, {"1": "Q1_GATE", "2": "BAT", "3": "VCELL"}),
    ("Q3", "Transistor_FET:Q_NMOS_GSD", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "C20917", "LR", 235, 215, {"1": "DET_OUT", "2": "GND", "3": "Q1_GATE"}),
    ("R9", "Device:R", "100k", FP_R, "C25803", "LR", 262, 215, {"1": "Q1_GATE", "2": "VBUS"}),
    ("R10", "Device:R", "10k", FP_R, "C25804", "LR", 284, 215, {"1": "VCELL", "2": "BAT"}),
    # Trackpad (both halves, trackpad.md v1.06 pinout)
    ("J3", "Connector_Generic:Conn_01x08", "TPS43 ZIF", "snowboard:FPC-SMD_6P-P0.50_FPC-05FB-6PH20", "C2856827", "LR", 360, 118,
        {"1": "TP_RDY", "2": "TP_NRST", "3": "GND", "4": "BAT", "5": "TP_SCL", "6": "TP_SDA", "7": None, "8": None}),
    ("R4", "Device:R", "5.1k", FP_R, "C23186", "LR", 382, 118, {"1": "BAT", "2": "TP_SCL"}),
    ("R5", "Device:R", "5.1k", FP_R, "C23186", "LR", 397, 118, {"1": "BAT", "2": "TP_SDA"}),
    # WCH-LinkE: bare plated holes, shares PB14/PB15 with the trackpad I2C (mcu.md)
    ("J2", "Connector_Generic:Conn_01x04", "SWD: 3V3 GND CLK DIO", "snowboard:SWD_Holes_2x02_P2.54", "", "LR", 55, 267,
        {"1": "BAT", "2": "GND", "3": "TP_SCL", "4": "TP_SDA"}),
    # Bare pads for the bench tests (verification.md #15, #17, #19, #21): no slipping between chip pins. CELL_N stays clear of GND and of the bare-metal art (= GND)
    *[(f"TP{i+1}", "Connector:TestPoint", n, "TestPoint:TestPoint_Pad_D1.5mm", "", "", 315 + i * 16, 270, {"1": n})
      for i, n in enumerate(("GND", "CELL_M", "CELL_N", "VCELL", "BAT", "VBUS"))],
    # Power flags
    ("#FLG1", "power:PWR_FLAG", "PWR_FLAG", "", "", "", 285, 105, {"1": "GND"}),
    ("#FLG2", "power:PWR_FLAG", "PWR_FLAG", "", "", "", 300, 105, {"1": "VBUS"}),
    ("#FLG3", "power:PWR_FLAG", "PWR_FLAG", "", "", "", 315, 105, {"1": "VDCI"}),
    ("#FLG4", "power:PWR_FLAG", "PWR_FLAG", "", "", "", 330, 105, {"1": "VINTA"}),
    # M2 case screws
    *[(f"H{i+1}", "Mechanical:MountingHole", "M2", "snowboard:MountingHole_M2", "", "", 345 + i * 14, 165, {}) for i in range(4)],
]

# Keys: 18, same on both halves. Switch to GND, MCU pull-up. 2 rows x 11.
keys = [(f"KEY_{g}", "LR") for g in MCU_KEY_PINS.values()]
for i, (net, pop) in enumerate(keys):
    x = 40 + (i % 11) * 28
    y = 145 + (i // 11) * 25
    parts.append((f"SW{i+1}", "Switch:SW_Push", net.removeprefix("KEY_"), FP_SW, "", pop, x, y, {"1": net, "2": "GND"}))

# ---------------------------------------------------------------- emit
STUB = 2.54
OUTWARD = {0: (-1, 0), 180: (1, 0), 270: (0, -1), 90: (0, 1)}   # pin angle (toward body) -> away from body, sheet coords
GND_ROT = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}     # power:GND body direction -> symbol rotation

def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'

def g(v):
    return round(v / 1.27) * 1.27

def prop(name, val, x, y, hide=False, left=False):
    h = " (hide yes)" if hide else ""
    j = " (justify left)" if left else ""
    return f'(property {q(name)} {q(val)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)){j}){h})'

def symbol(ref, lib_id, X, Y, rot, fields, pins, root, in_bom=True, on_board=None):
    pin_uuids = " ".join(f'(pin {q(pn)} (uuid {q(u(f"pin:{ref}:{pn}"))}))' for pn, *_ in pins)
    b = "yes" if in_bom else "no"
    ob = b if on_board is None else ("yes" if on_board else "no")
    return (f'(symbol (lib_id {q(lib_id)}) (at {X:.2f} {Y:.2f} {rot}) (unit 1) (exclude_from_sim no) '
            f'(in_bom {b}) (on_board {ob}) (dnp no) (uuid {q(u(f"sym:{ref}"))}) ' + " ".join(fields) + " " + pin_uuids +
            f' (instances (project {q(PROJECT)} (path {q("/" + root)} (reference {q(ref)}) (unit 1)))))')

def main():
    root = u("root")
    lib_syms, used = [], {}
    for lib_id in [p[1] for p in parts] + ["power:GND"]:
        if lib_id not in used:
            s = get_symbol(lib_id)
            if lib_id in PIN_TYPES:
                fn = PIN_TYPES[lib_id]
                for num, name, *_, node in pins_of(s):
                    node[1] = SYM(fn(num, name))
            used[lib_id] = s
            lib_syms.append(S.dumps(s))
    gnd_pins = pins_of(used["power:GND"])

    out, npwr = [], 0
    for title, x0, y0, x1, y1 in BLOCKS:
        out.append(f'(rectangle (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0) (type dash)) (fill (type none)) (uuid {q(u(f"blk:{title}"))}))')
        out.append(f'(text {q(title)} (exclude_from_sim no) (at {x0 + 1.27} {y0 + 3.81} 0) (effects (font (size 2 2) (bold yes)) (justify left bottom)) (uuid {q(u(f"txt:{title}"))}))')

    for ref, lib_id, value, fp, lcsc, pop, X, Y, nets in parts:
        X, Y = g(X), g(Y)
        pins = pins_of(used[lib_id])
        pin_nums = {pn for pn, *_ in pins}
        missing = set(nets) - pin_nums
        if missing:
            sys.exit(f"{ref}: unknown pins {missing}")
        unassigned = pin_nums - set(nets)
        if unassigned:
            sys.exit(f"{ref}: pins without net or NC: {sorted(unassigned)}")
        is_power = ref.startswith("#")
        passive = lib_id in ("Device:C", "Device:R", "Device:L", "Device:Polyfuse", "Device:Thermistor_NTC")
        top = Y - max([py for _, _, _, py, *_ in pins] + [2.54]) - 2.54
        bot = Y - min([py for _, _, _, py, *_ in pins] + [-2.54]) + 2.54
        rx, ry, vx, vy = (X + 2.54, Y - 1.27, X + 2.54, Y + 1.27) if passive else (X, top, X, bot)
        if lib_id == "snowboard:CH592X_C42442063":
            ry, vy = Y - 24, Y - 26.5
        elif lib_id in ("snowboard:FS8205A", "snowboard:LN61CN24"):
            ry, vy = Y - 7.62, Y + 7.62
        elif lib_id.startswith("Transistor_FET:"):
            rx, ry, vx, vy = X + 6.35, Y - 1.27, X + 6.35, Y + 1.27
        elif lib_id == "Battery_Management:DW01A":               # net labels occupy the space below
            ry, vy = top - 5.08, top - 2.54
        left = passive or lib_id.startswith("Transistor_FET:")
        fields = [
            prop("Reference", ref, rx, ry, hide=is_power, left=left),
            prop("Value", value, vx, vy, hide=is_power or ref.startswith("SW"), left=left),
            prop("Footprint", fp, X, Y, hide=True),
            prop("Datasheet", "", X, Y, hide=True),
        ]
        if lcsc:
            fields.append(prop("LCSC", lcsc, X, Y, hide=True))
        if pop:
            fields.append(prop("Populate", pop, X + 2.54, Y + 7.62, hide=pop in ("LR", "DNP")))
        no_part = ref.startswith(("AE", "H", "J2", "J4", "TP")) or pop == "DNP"  # copper antenna, holes, debug + wire pads, empty pads: no BOM line
        out.append(symbol(ref, lib_id, X, Y, 0, fields, pins, root, in_bom=not (is_power or no_part), on_board=not is_power))
        for pn, _name, px, py, ang, _node in pins:
            x, y = X + px, Y - py
            net = nets[pn]
            if net is None:
                out.append(f'(no_connect (at {x:.2f} {y:.2f}) (uuid {q(u(f"nc:{ref}:{pn}"))}))')
                continue
            dx, dy = OUTWARD[ang % 360]
            if net == "GND":
                stub = 0 if (dx, dy) == (0, 1) else STUB
                ex, ey = x + dx * stub, y + dy * stub
                if stub:
                    out.append(f'(wire (pts (xy {x:.2f} {y:.2f}) (xy {ex:.2f} {ey:.2f})) (stroke (width 0) (type default)) (uuid {q(u(f"w:{ref}:{pn}"))}))')
                npwr += 1
                pref = f"#PWR{npwr:03d}"
                pf = [prop("Reference", pref, ex, ey, hide=True), prop("Value", "GND", ex, ey + 3.5, hide=dy == 0),
                      prop("Footprint", "", ex, ey, hide=True), prop("Datasheet", "", ex, ey, hide=True)]
                out.append(symbol(f"{pref}@{ref}:{pn}", "power:GND", ex, ey, GND_ROT[(dx, dy)], pf, gnd_pins, root, in_bom=False)
                           .replace(f'(reference {q(f"{pref}@{ref}:{pn}")})', f'(reference {q(pref)})'))
                continue
            ex, ey = x + dx * STUB, y + dy * STUB
            out.append(f'(wire (pts (xy {x:.2f} {y:.2f}) (xy {ex:.2f} {ey:.2f})) (stroke (width 0) (type default)) (uuid {q(u(f"w:{ref}:{pn}"))}))')
            la = (ang + 180) % 360
            just = "right" if la in (180, 270) else "left"
            out.append(f'(label {q(net)} (at {ex:.2f} {ey:.2f} {la}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(u(f"lbl:{ref}:{pn}"))}))')

    doc = (
        f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid {q(root)}) (paper "A3") '
        f'(title_block (title "Snowboard") (comment 1 "One sheet, both halves. Both halves populated identically. See docs/pcb.md"))'
        f'(lib_symbols {" ".join(lib_syms)}) ' + " ".join(out) +
        ' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))'
    )
    (ROOT / "snowboard.kicad_sch").write_text(doc + "\n")
    print(f"wrote {len(parts)} symbols, {npwr} GND symbols")

if __name__ == "__main__":
    main()
