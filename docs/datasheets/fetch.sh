#!/usr/bin/env bash
# Re-download datasheets (PDFs gitignored). LCSC pages are JS-only; pcbparts.dev proxies LCSC datasheets.
set -euo pipefail; cd "$(dirname "$0")"
get() { curl -fsSL -m 120 -A Mozilla/5.0 -o "$1" "$2"; echo "$1"; }
get CH592-datasheet.pdf https://285624.selcdn.ru/syms1/iblock/be3/be340ddc1d1bcbae9bfaa2c0766346d1/CH592F-Datasheet.pdf
get IQS5xx-B000.pdf      https://www.azoteq.com/images/stories/pdf/iqs5xx-b000_trackpad_datasheet.pdf
get TPS43-v1.06.pdf      https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/9037/TPS43.pdf
get CN3058E.pdf          https://pcbparts.dev/mcp/datasheet/C112011
get HY2112.pdf            https://pcbparts.dev/mcp/datasheet/C168763
get FS8205A.pdf           https://pcbparts.dev/mcp/datasheet/C2830320
get FH2112.pdf            https://pcbparts.dev/mcp/datasheet/C2929063
get LN61C.pdf             https://pcbparts.dev/mcp/datasheet/C141418
get HL2305.pdf            https://pcbparts.dev/mcp/datasheet/C28646261
get USB-C-C5345941.pdf   https://pcbparts.dev/mcp/datasheet/C5345941
get FPC-C2856827.pdf     https://pcbparts.dev/mcp/datasheet/C2856827
get Crystal-C9009.pdf    https://pcbparts.dev/mcp/datasheet/C9009
get TI-SWRA117D-antenna.pdf https://www.ti.com/lit/an/swra117d/swra117d.pdf
get CH592-mouse-ref.pdf   https://raw.githubusercontent.com/openwch/ch592/main/Application/8K_PollingRateWirelessMouse/hardware/CH592F-3MODE-MS-T0-1v2.pdf
get AAA-clip-minus.pdf    https://pcbparts.dev/mcp/datasheet/C6937104
get AAA-clip-plus.pdf     https://pcbparts.dev/mcp/datasheet/C6937107
