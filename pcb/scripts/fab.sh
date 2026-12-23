#!/usr/bin/env bash
# JLC fab package: gerbers zip + BOM + CPL (LCSC field) + iBOM + STEP + renders -> pcb/fab/
# Populate field: L/R-only parts excluded per side via --ignore (refs listed in pcb/fab/<side>).
set -euo pipefail
cd "$(dirname "$0")/.."
[ -n "${SNOW_EDA_VENV:-}" ] || . ~/.cache/snowlayer-dev/dev.sh >/dev/null 2>&1
B=snowboard.kicad_pcb S=snowboard.kicad_sch O=fab
rm -rf "$O"; mkdir -p "$O"
kicad-cli pcb drc --severity-error --exit-code-violations --schematic-parity -o "$O/drc.rpt" "$B" >/dev/null || { echo "DRC not clean (see $O/drc.rpt); fab anyway with FORCE=1"; [ "${FORCE:-}" = 1 ] || exit 1; }
kikit fab jlcpcb ${FORCE:+--no-drc} --assembly --field LCSC --schematic "$S" "$B" "$O/jlc"
generate_interactive_bom --no-browser --dest-dir "$PWD/$O" --name-format ibom "$B" >/dev/null 2>&1 || echo "ibom failed (non-fatal)"
kicad-cli pcb export step --subst-models --force -o "$O/snowboard.step" "$B" >/dev/null
R=$(mktemp -d); trap 'rm -rf "$R"' EXIT
kpy scripts/render_copy.py "$R/render.kicad_pcb" >/dev/null
for side in top bottom; do kicad-cli pcb render --side $side -w 2000 --height 1300 --quality high --background opaque --use-board-stackup-colors -D KIPRJMOD="$PWD" -o "$O/$side.png" "$R/render.kicad_pcb" >/dev/null; done
kpy scripts/mockup.py "$O/mockup.svg" >/dev/null
rsvg-convert -w 2400 "$O/mockup.svg" -o "$O/mockup.png"
ls "$O" "$O/jlc"
