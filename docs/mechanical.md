# Mechanical (all 3D printed, sources in `cad/v2/`)

## Stack (per half, bottom → top)
Printed bottom plate (PLA/PETG ~1.5–2 mm, battery pocket) → hotswap sockets (~1.8 mm below PCB) + battery (5–6 mm) in pocket beside sockets → PCB 1.6 mm → Choc v1 switches (PCB-mounted, plateless) → keycaps. ≈8–9 mm below switches.
- Plastic plate: no RF blocking (no metal plates). Keep cell away from antenna end.
- Fastening: M2 screws into printed bosses/heat-set inserts (v1 used 2.2 mm holes, 3 mm deep) or snap fit — decide in CAD.
- Feet: printed TPU. Tenting: optional (magnetic/printed tent), undecided.
- Openings: USB-C at edge; no switch/button openings needed.

## Parts to model
| Part | Notes |
|---|---|
| Bottom plate L/R | mirror of one design; battery pocket, socket clearance, trackpad cavity (right), FFC route |
| Trackpad overlay (right) | TPS43-201A-S has no overlay; print ≤1 mm (Azoteq optimizes ~1 mm; 0.2–1.2 mm per LCSC). Uniform thickness, no metal fill. |
| Trackpad mount | module 43×40 mm, 1 mm PCB, adhesive back; sits beside right thumb cluster level with keycaps |
| Keycaps | Choc v1 stem (dual thin blades): resin, print stems vertical; FDM stems too weak. 18×17 mm spacing → caps ≤~17.5×16.5 mm. |

## Switches
Kailh Choc v1, Ambients silent (lowprokb.ca). Hotswap sockets Kailh PG1350 (Choc v1). Choc v2 not used.
