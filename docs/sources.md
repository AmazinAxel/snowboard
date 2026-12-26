# Sources

## WCH / CH592
- Datasheet V1.7: https://285624.selcdn.ru/syms1/iblock/be3/be340ddc1d1bcbae9bfaa2c0766346d1/CH592F-Datasheet.pdf (official: https://wch-ic.com/downloads/CH592DS1_PDF.html)
- Product page: https://wch-ic.com/products/CH592.html
- SDK/EVT/HDK: https://github.com/openwch/ch592 (`EVT/EXAM/BLE/LIB/CH59xBLE_LIB.h`, `LIBCH59xBLE.a`; 8K mouse in `Application/8K_PollingRateWirelessMouse`)
- CH572/CH570 datasheet: https://www.wch-ic.com/downloads/CH572DS1_PDF.html · https://github.com/openwch/ch570
- LCSC CH592X: https://www.lcsc.com/product-detail/C42442063.html · JLC: https://jlcpcb.com/partdetail/C42442063

## Tooling
- wchisp: https://github.com/ch32-rs/wchisp (issues #93, #85; PR #122, #123)
- rgoulter build notes: https://rgoulter.com/blog/posts/programming/2023-12-21-notes-on-building-wch-ble-ch592-evt-exam-with-bare-makefile.html
- rgoulter HID keyboard example: https://github.com/rgoulter/ch592-ble-hid-keyboard-example
- ch32-rs wchble (Rust, WIP): https://github.com/ch32-rs/wchble
- ch592 USB CDC (software bootloader entry trick): https://github.com/iboguslavsky/ch592_usb_cdc

## BLE + 2.4G coexistence / callbacks (Chinese)
- https://www.cnblogs.com/debugdabiaoge/p/16149660.html (BLE + 2.4G together)
- https://blog.csdn.net/weald2000/article/details/145758768 (BLE peripheral + RF RX)
- https://www.cnblogs.com/azou/p/17918626.html (RF_PHY/RF_PHY_Hop)
- https://www.cnblogs.com/azou/p/20033952 (connect event callback)
- https://www.cnblogs.com/good-fs/p/22107522 (adv/conn callbacks)

## Linux
- `net/bluetooth/l2cap_core.c`, `include/net/bluetooth/hci_core.h` (torvalds/linux master)

## Trackpad
- IQS5xx-B000 datasheet: https://www.azoteq.com/images/stories/pdf/iqs5xx-b000_trackpad_datasheet.pdf
- TPS43 datasheet v1.06: https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/9037/TPS43.pdf
- TPS43/65 datasheet 2016: https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/2228/TPS43,_TPS65_Datasheet_Web.pdf
- Holykeebs touchpad guide (0.5 mm FFC): https://docs.holykeebs.com/guides/touchpad-module/
- Pinout change Dec 2022: https://www.etsy.com/listing/1708346877/qwiic-to-ffc-adapter-kit-for-azoteq
- Cirque: https://www.cirque.com/gen2gen3-asic-details

## Power
- CN3058E datasheet: https://pcbparts.dev/mcp/datasheet/C112011 · HY2112: https://pcbparts.dev/mcp/datasheet/C168763 · FS8205A: https://pcbparts.dev/mcp/datasheet/C2830320 · FH2112: https://pcbparts.dev/mcp/datasheet/C2929063 · LN61C: https://pcbparts.dev/mcp/datasheet/C141418 · HL2305: https://pcbparts.dev/mcp/datasheet/C28646261 · AO3400A: https://pcbparts.dev/mcp/datasheet/C20917 · NTC: https://pcbparts.dev/mcp/datasheet/C52155406 (ME4075, replaced: C558564)
- Tabbed 10440 cell: AliExpress listing "10440 LiFePO4 Battery 3.2V 350mAh AAA with Solder Tabs" (no datasheet)
- LTOPOW: https://lithium-lifepo4-battery.com/polymer-lifepo4-battery/
- Benergy 300 mAh: https://www.benergytech.com/3-2V-300mAH-Lifepo4-Battery-Pouch-Cell-pd534931398.html
- EEMB LP472040F: https://www.eemb.com/product-167

## Parts
- Crystal C9009: https://www.lcsc.com/product-detail/Crystals_YXC-Crystal-Oscillators-X322532MOB4SI_C9009.html
- ZIF C2856827: https://www.lcsc.com/product-detail/C2856827.html
- USB-C 16P: C5345941 picked (candidates C168689, C3020046)
- Inductor: C207871 (SLW252012P100MST, shielded 1008); was C54620320 (AHW2012FQ100MTF)
- WCH CH592 EVT schematic + BLE PCB design notes 2B (Chinese): https://github.com/openwch/ch592/tree/main/EVT/PUB
- Kailh socket CPG135001S30 (KH-PS-1702-35): https://www.kailhswitch.com/Content/upload/pdf/202115927/CPG135001S30-data-sheet.pdf
- PCB antenna: TI SWRA117D https://www.ti.com/lit/an/swra117d/swra117d.pdf
- WCH CH592 mouse reference schematic: openwch/ch592 `Application/8K_PollingRateWirelessMouse/hardware/CH592F-3MODE-MS-T0-1v2.pdf`
- Switches: https://lowprokb.ca/products/ambients-silent-choc-switches?variant=44873446391972
