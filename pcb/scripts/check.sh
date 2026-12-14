#!/usr/bin/env bash
# Full design check: schematic regen diff, ERC, nets vs docs, PCB DRC + parity, layout rules.
# Usage: pcb/scripts/check.sh   (sources dev shell itself; exit !=0 on any failure)
set -uo pipefail
cd "$(dirname "$0")/../.."
[ -n "${SNOW_EDA_VENV:-}" ] || . ~/.cache/snowlayer-dev/dev.sh >/dev/null 2>&1
out=$(mktemp -d); rc=0
step() { echo "== $1"; }

step "schematic up to date with generator"
cp pcb/snowboard.kicad_sch "$out/sch.bak"
python pcb/scripts/gen_schematic.py >/dev/null || rc=1
if ! cmp -s pcb/snowboard.kicad_sch "$out/sch.bak"; then echo "FAIL generator output differs from committed schematic (rerun + commit)"; rc=1; fi

step "ERC"
kicad-cli sch erc --exit-code-violations -o "$out/erc.rpt" pcb/snowboard.kicad_sch >/dev/null || { cat "$out/erc.rpt" | head -n 40; rc=1; }

step "nets named in docs/pinout.md exist"
kicad-cli sch export netlist --format kicadxml -o "$out/n.xml" pcb/snowboard.kicad_sch >/dev/null
for n in USB_DP USB_DN TP_SDA TP_SCL TP_RDY BAT VBUS GND VSW VDCI VINTA ANT; do
  grep -Eq "name=\"/?$n\"" "$out/n.xml" || { echo "FAIL net $n missing"; rc=1; }
done

if [ -f pcb/snowboard.kicad_pcb ]; then
  step "DRC + schematic parity"
  # errors fail the check; warnings (silkscreen cosmetics) are listed only
  kicad-cli pcb drc --severity-all -o "$out/drcw.rpt" pcb/snowboard.kicad_pcb >/dev/null; grep -E "^\[" "$out/drcw.rpt" | cut -c1-70 | sort | uniq -c | sed "s/^/  (all) /"
  kicad-cli pcb drc --severity-error --exit-code-violations --schematic-parity -o "$out/drc.rpt" pcb/snowboard.kicad_pcb >/dev/null \
    || { grep -E '^\[|^\*\*' "$out/drc.rpt" | sort | uniq -c | sort -rn | head -n 25; rc=1; }
  step "layout rules (check_layout.py)"
  kpy pcb/scripts/check_layout.py | grep -E 'FAIL' ; [ "${PIPESTATUS[0]}" -eq 0 ] || rc=1
fi
rm -rf "$out"
echo "== check.sh rc=$rc"; exit $rc
