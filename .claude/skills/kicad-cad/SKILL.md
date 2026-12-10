---
name: kicad-cad
description: Snowboard schematic/PCB (KiCad 10) and case CAD workflow. Use when editing pcb/*.kicad_sch, pcb/*.kicad_pcb, cad/v2/, or generating netlists/renders.
---

# Env
Source once per Bash call: `. ~/.cache/snowlayer-dev/dev.sh` (root flake; venv `~/.cache/snowlayer-venv`).
Regenerate: `nix print-dev-env --profile ~/.cache/snowlayer-dev/dev-profile > ~/.cache/snowlayer-dev/dev.sh`.

Tools: `kicad-cli`, `python` (kicad-skip, skidl, build123d), `f3d`. MCP `kicad` server (own venv `~/.cache/kicad-mcp-venv`) for project/net/DRC queries.
Not used: cadquery (OCP clash with build123d), atopile (nixpkgs build SIGILLs).
Rebuild MCP venv: `uv venv -p <py3.12> ~/.cache/kicad-mcp-venv; VIRTUAL_ENV=... uv pip install --exclude-newer 2025-08-01 "kicad-mcp @ git+https://github.com/lamaalrajih/kicad-mcp"` (newer fastmcp/mcp break it).
Design venv: `uv pip install kicad-skip skidl build123d`.

# Truth
`docs/` = source of truth (pinout.md, power.md, bom.md, pcb.md, mechanical.md). Schematic follows docs; on conflict, fix docs first and say so.

# Schematic
- Edit via kicad-skip scripts in `pcb/scripts/` (rerunnable, committed), not hand S-expr edits. Small one-offs: skip in `python -c`.
- Every change: `kicad-cli sch erc --exit-code-violations pcb/snowboard.kicad_sch` then
  `kicad-cli sch export netlist` and diff nets against `docs/pinout.md`.
- Visual check: `kicad-cli sch export svg -o /tmp/sch pcb/snowboard.kicad_sch`; convert/crop before Read.
- Symbols/footprints: project libs in `pcb/lib` (sym-lib-table, fp-lib-table). Prefer LCSC/JLC-stocked parts; record LCSC # in `LCSC` field.

# PCB
- `kicad-cli pcb drc --exit-code-violations --schematic-parity pcb/snowboard.kicad_pcb`.
- Renders: `kicad-cli pcb render --side top -o /tmp/top.png ...`; crop before Read.
- Fab: `kicad-cli pcb export gerbers/drill/pos`, BOM via `sch export bom`.

# CAD (cad/v2/)
- build123d parametric scripts `cad/v2/*.py` → STEP + STL. Dims from `docs/mechanical.md` and board outline (`kicad-cli pcb export step`).
- Preview: `f3d --output /tmp/x.png --resolution 1200,900 file.step`; crop before Read.
