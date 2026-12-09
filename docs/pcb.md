# PCB and schematic

KiCad project: `pcb/snowlayer-v2.kicad_pro` (design rules + netclasses copied from v1: clearance 0.15, track 0.2, via 0.6/0.3, Power track 0.5, edge clearance 0.3). Schematic/PCB files are blank placeholders; PCB DRC currently fails only on missing outline.

Library `pcb/lib/snowlayer-v2` (easyeda2kicad imports, 3D paths fixed to `${KIPRJMOD}`): CH592X `C42442063`, CN3058E `C112011`, crystal X322532MOB4SI `C9009`, ZIF FPC-05FB-6PH20 `C2856827`. Still needed: Choc v1 hotswap footprint (reversible), USB-C 16P mid-mount, 10 µH inductor, 0402/0603 passives, PCB antenna, battery JST-SH 2P.

## Schematic (one sheet, identical for both halves)
### CH592X
| Pin | Connect |
|---|---|
| VIO33/VDD33 | BAT node + C 4.7 µF (shared with CN3058E BAT cap; place charger beside MCU) |
| VSW | 10 µH → VDCID (DC-DC on; 4.7–22 µH allowed) |
| VDCID + VDCIA | tied, 4.7 µF to GND (1–10 µF allowed) |
| VINTA | 2.2 µF to GND (0.47–2.2 µF allowed with DC-DC) |
| X32MI / X32MO | 32 MHz crystal, no load caps (internal, set 12 pF) |
| ANT | PCB antenna, direct (datasheet: "connect the antenna directly"; no matching parts) |
| EP | GND |
| PB10 / PB11 | USB D− / D+ |
| PB14 / PB15 / RDY pin | TP_SDA / TP_SCL / TP_RDY (left: 3 key sockets; right: ZIF + pull-ups) |
| other 19 GPIO | one hotswap socket each, other side GND |

### CN3058E (SOP-8-EP)
1 TEMP → GND · 2 ISET → 5.1 k → GND · 3 GND · 4 VIN → VBUS + 4.7 µF · 5 BAT → BAT node · 6 DONE NC · 7 CHRG NC · 8 FB → BAT (3.6 V CV) · EP → GND.

### USB-C (16P, mid-mount)
VBUS → CN3058E VIN. CC1, CC2 → 5.1 k each to GND (needed for C-to-C). D+ (A6, B6) tied → PB11; D− (A7, B7) tied → PB10. Shell → GND. No ESD array (accepted risk, cost).

### Battery
JST-SH 2P (or soldered leads) between BAT node and GND. Polarity mark on silk.

### Trackpad ZIF (right populates)
Pin order per `trackpad.md` (v1.06): 1 RDY → TP_RDY, 2 NRST NC, 3 GND, 4 VDDHI → BAT, 5 SCL → TP_SCL, 6 SDA → TP_SDA. 5.1 k pull-ups TP_SCL, TP_SDA → BAT (right only).

## Layout rules
- Reversible: one PCB both halves. All SMD on one face → every board assembled identically; MCU faces up on one half, down on the other (QFN 0.75 mm fits between switches).
- Hotswap sockets: reversible Choc v1 footprints (socket pads both faces), populate the face opposite the switch per half.
- Left-only sockets and right-only ZIF/pull-ups share the TP nets (population choice, no jumpers). ZIF used on one half only, so connector mirroring doesn't matter.
- USB-C mid-mount at board edge, reachable either orientation. Check connector datasheet sink depth vs 1.6 mm board.
- Antenna: copy WCH CH592 reference board (openwch/ch592 HDK) trace + keepout at board edge; no copper, switches, or battery near it. Pouch cell foil detunes antennas → battery far from antenna.
- Keep crystal next to X32MI/O; DC-DC inductor + caps tight to VSW/VDCID.
- No reset/boot buttons; PB22 key = boot.

## Workflow
1. Key geometry: Ergogen YAML → points + outline (DXF) for Edge.Cuts and case. 3×5 + 3 thumbs + 1 pinky, 18×17 mm Choc spacing, column stagger (v1 Corne-style as reference), TP zone beside thumb cluster.
2. KiCad schematic = source of truth (ERC). Place switch footprints at Ergogen points.
3. Route, DRC, 3D check with `kicad/lib/choc-switch.step` from v1.
4. JLC: gerbers + BOM + CPL (v1 used `kicad/fabrication-toolkit-options.json` / Fabrication Toolkit).
Ergogen tooling: ceoloide reversible footprints / marbastlib (verify reversible socket side).

## Open
Exact key positions/stagger/splay, USB-C part pick (C168689 / C5345941 / C3020046 candidates; sink depth unchecked), inductor pick (≥ few 100 mA, 0603/0805), antenna geometry import, outline.
