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
    "snowboard:X322532MOB4SI": lambda num, name: "passive",
    "snowboard:FPC-05FB-6PH20": lambda num, name: "passive",
}

def u():
    return str(uuid.uuid4())

# ---------------------------------------------------------------- design
# (ref, lib_id, value, footprint, lcsc, populate, x, y, {pin_number: net or None(=no connect)})
MCU_KEY_PINS = {  # pin number -> GPIO name; 19 key pins (pinout.md: 24 GPIO - USB(2) - TP(3))
    "26": "PA4", "27": "PA5", "7": "PA6", "8": "PA7", "9": "PA8", "10": "PA9",
    "1": "PA10", "32": "PA11", "31": "PA12", "30": "PA13", "29": "PA14", "28": "PA15",
    "3": "PB0", "18": "PB4", "2": "PB6", "17": "PB7", "14": "PB12",
    "20": "PB22", "19": "PB23",
}
mcu_nets = {
    "6": "BAT", "33": "GND",
    "5": "VSW", "4": "VDCI", "25": "VDCI", "23": "VINTA",
    "22": "XI", "21": "XO", "24": "ANT",
    "16": "USB_DN", "15": "USB_DP",
    "12": "TP_SDA", "11": "TP_SCL", "13": "TP_RDY",
}
mcu_nets.update({n: f"KEY_{g}" for n, g in MCU_KEY_PINS.items()})

FP_R = "Resistor_SMD:R_0402_1005Metric"
FP_C = "Capacitor_SMD:C_0402_1005Metric"
FP_SW = "snowboard:SW_Choc_v1_Hotswap_Reversible"

parts = [
    ("U1", "snowboard:CH592X_C42442063", "CH592X", "snowboard:QFN-32_L4.0-W4.0-P0.40-BL-EP2.8", "C42442063", "LR", 200, 120, mcu_nets),
    ("Y1", "snowboard:X322532MOB4SI", "32MHz 12pF", "snowboard:CRYSTAL-SMD_4P-L3.2-W2.5-BL", "C9009", "LR", 300, 60,
        {"1": "XI", "3": "XO", "2": "GND", "4": "GND"}),
    ("L1", "Device:L", "10uH", "Inductor_SMD:L_0805_2012Metric", "C1046", "LR", 60, 50, {"1": "VSW", "2": "VDCI"}),
    ("C1", "Device:C", "4.7uF", FP_C, "C23733", "LR", 80, 50, {"1": "VDCI", "2": "GND"}),
    ("C2", "Device:C", "2.2uF", FP_C, "C12530", "LR", 100, 50, {"1": "VINTA", "2": "GND"}),
    ("C3", "Device:C", "4.7uF", FP_C, "C23733", "LR", 120, 50, {"1": "BAT", "2": "GND"}),
    ("AE1", "Device:Antenna", "PCB antenna", "", "", "LR", 300, 90, {"1": "ANT"}),
    # Charger (power.md)
    ("U2", "snowboard:CN3058E", "CN3058E", "snowboard:SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL-EP3.3", "C112011", "LR", 80, 200,
        {"1": "GND", "2": "ISET", "3": "GND", "4": "VBUS", "5": "BAT", "6": None, "7": None, "8": "BAT", "9": "GND"}),
    ("R1", "Device:R", "5.1k", FP_R, "C25905", "LR", 50, 230, {"1": "ISET", "2": "GND"}),
    ("C4", "Device:C", "4.7uF", FP_C, "C23733", "LR", 120, 230, {"1": "VBUS", "2": "GND"}),
    # Battery
    ("J2", "Connector_Generic:Conn_01x02", "LiFePO4 +/-", "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal", "C160402", "LR", 150, 230,
        {"1": "BAT", "2": "GND"}),
    # USB-C (pcb.md)
    ("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", "Connector_USB:USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A", "C5345941", "LR", 60, 120,
        {"A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND", "SH": "GND",
         "A4": "VBUS", "B4": "VBUS", "A9": "VBUS", "B9": "VBUS",
         "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
         "A8": None, "B8": None}),
    ("R2", "Device:R", "5.1k", FP_R, "C25905", "LR", 110, 110, {"1": "CC1", "2": "GND"}),
    ("R3", "Device:R", "5.1k", FP_R, "C25905", "LR", 125, 110, {"1": "CC2", "2": "GND"}),
    # Trackpad (right only, trackpad.md v1.06 pinout)
    ("J3", "snowboard:FPC-05FB-6PH20", "TPS43 ZIF", "snowboard:FPC-SMD_6P-P0.50_FPC-05FB-6PH20", "C2856827", "R", 330, 160,
        {"1": "TP_RDY", "2": None, "3": "GND", "4": "BAT", "5": "TP_SCL", "6": "TP_SDA", "7": None, "8": None}),
    ("R4", "Device:R", "5.1k", FP_R, "C25905", "R", 300, 150, {"1": "BAT", "2": "TP_SCL"}),
    ("R5", "Device:R", "5.1k", FP_R, "C25905", "R", 300, 175, {"1": "BAT", "2": "TP_SDA"}),
    # Power flags
    ("#FLG1", "power:PWR_FLAG", "PWR_FLAG", "", "", "", 30, 270, {"1": "GND"}),
    ("#FLG2", "power:PWR_FLAG", "PWR_FLAG", "", "", "", 50, 270, {"1": "VBUS"}),
    ("#FLG3", "power:PWR_FLAG", "PWR_FLAG", "", "", "", 70, 270, {"1": "VDCI"}),
    ("#FLG4", "power:PWR_FLAG", "PWR_FLAG", "", "", "", 90, 270, {"1": "VINTA"}),
]

# Keys: 19 on both halves + 3 left-only on the TP nets. Switch to GND, MCU pull-up.
keys = [(f"KEY_{g}", "LR") for g in MCU_KEY_PINS.values()] + [("TP_SDA", "L"), ("TP_SCL", "L"), ("TP_RDY", "L")]
for i, (net, pop) in enumerate(keys):
    x = 40 + (i % 11) * 30
    y = 300 + (i // 11) * 30
    parts.append((f"SW{i+1}", "Switch:SW_Push", net.removeprefix("KEY_"), FP_SW, "", pop, x, y, {"1": net, "2": "GND"}))

# ---------------------------------------------------------------- emit
def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'

def prop(name, val, x, y, hide=False):
    h = " (hide yes)" if hide else ""
    return f'(property {q(name)} {q(val)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)){h}))'

def main():
    root = u()
    lib_syms, used = [], {}
    for p in parts:
        if p[1] not in used:
            s = get_symbol(p[1])
            if p[1] in PIN_TYPES:
                fn = PIN_TYPES[p[1]]
                for num, name, *_ , node in pins_of(s):
                    node[1] = SYM(fn(num, name))
            used[p[1]] = s
            lib_syms.append(S.dumps(s))

    out = []
    for ref, lib_id, value, fp, lcsc, pop, X, Y, nets in parts:
        X, Y = round(X / 2.54) * 2.54, round(Y / 2.54) * 2.54
        sym = used[lib_id]
        pins = pins_of(sym)
        pin_nums = {pn for pn, *_ in pins}
        missing = set(nets) - pin_nums
        if missing:
            sys.exit(f"{ref}: unknown pins {missing}")
        unassigned = pin_nums - set(nets)
        if unassigned:
            sys.exit(f"{ref}: pins without net or NC: {sorted(unassigned)}")
        is_power = ref.startswith("#")
        fields = [
            prop("Reference", ref, X, Y - 6, hide=is_power),
            prop("Value", value, X, Y + 6, hide=is_power),
            prop("Footprint", fp, X, Y, hide=True),
            prop("Datasheet", "", X, Y, hide=True),
        ]
        if lcsc:
            fields.append(prop("LCSC", lcsc, X, Y, hide=True))
        if pop:
            fields.append(prop("Populate", pop, X, Y + 8, hide=(pop == "LR")))
        pin_uuids = " ".join(f'(pin {q(pn)} (uuid {q(u())}))' for pn, *_ in pins)
        out.append(
            f'(symbol (lib_id {q(lib_id)}) (at {X:.2f} {Y:.2f} 0) (unit 1) (exclude_from_sim no) '
            f'(in_bom {"no" if is_power else "yes"}) (on_board {"no" if is_power else "yes"}) (dnp no) (uuid {q(u())}) '
            + " ".join(fields) + " " + pin_uuids +
            f' (instances (project {q(PROJECT)} (path {q("/" + root)} (reference {q(ref)}) (unit 1)))))'
        )
        for pn, _name, px, py, ang, _node in pins:
            x, y = X + px, Y - py
            net = nets[pn]
            if net is None:
                out.append(f'(no_connect (at {x:.2f} {y:.2f}) (uuid {q(u())}))')
                continue
            la = (ang + 180) % 360
            just = "right" if la in (180, 270) else "left"
            out.append(f'(label {q(net)} (at {x:.2f} {y:.2f} {la}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(u())}))')

    doc = (
        f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid {q(root)}) (paper "A3") '
        f'(title_block (title "Snowboard") (comment 1 "One sheet, both halves. Populate: LR both, L left only, R right only. See docs/pcb.md"))'
        f'(lib_symbols {" ".join(lib_syms)}) ' + " ".join(out) +
        ' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))'
    )
    (ROOT / "snowboard.kicad_sch").write_text(doc + "\n")
    print(f"wrote {len(parts)} symbols")

if __name__ == "__main__":
    main()
