#!/usr/bin/env bash
# Claude Code Stop hook: when pcb/ has uncommitted changes, require ERC clean + schematic == generator output.
# (DRC/layout rules stay manual via check.sh: they fail until the layout is finished.)
# Exit 2 = block stop, stderr goes back to Claude. stop_hook_active guards against loops.
input=$(cat)
[ "$(printf '%s' "$input" | jq -r '.stop_hook_active // false')" = true ] && exit 0
cd "$(git rev-parse --show-toplevel)" || exit 0
git status --porcelain -- pcb/ | grep -q . || exit 0
. ~/.cache/snowlayer-dev/dev.sh >/dev/null 2>&1 || exit 0
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
cp pcb/snowboard.kicad_sch "$t/s"
python pcb/scripts/gen_schematic.py >/dev/null 2>"$t/gen" || { cat "$t/gen" >&2; exit 2; }
cmp -s pcb/snowboard.kicad_sch "$t/s" || { echo "pcb/snowboard.kicad_sch was stale vs gen_schematic.py (now regenerated): rerun kpy pcb/scripts/build_board.py, commit both." >&2; exit 2; }
kicad-cli sch erc --exit-code-violations -o "$t/erc" pcb/snowboard.kicad_sch >/dev/null || { head -n 40 "$t/erc" >&2; exit 2; }
exit 0
