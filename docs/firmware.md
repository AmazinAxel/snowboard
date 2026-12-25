# Firmware (`firmware/`, not started)

C on WCH EVT SDK (openwch/ch592). Not Rust (closed BLE lib linking + BLE/RF coexistence uncharted there), not MounRiver IDE.

## Toolchain / build
- Base on `rgoulter/ch592-ble-hid-keyboard-example`: vendors the CH592 EVT SDK under `sdk/` (re-encoded GBK→UTF-8), standalone Makefile, Nix shell with MounRiver GCC 8 and xPack `riscv-none-elf-gcc`, plus `wchisp`.
- Gotchas (rgoulter): newer GCC needs `_zicsr` in `-march`; MounRiver GCC has `highcode-gen-section-name` option xPack lacks; copy `-D` defines from MounRiver-generated makefiles (wrong defines broke HID example).
- Link `LIBCH59xBLE.a` (BLE + RF_PHY + TMOS). Not `libCH59xRF_FAST.a` (conflicts, see `radio.md`).
- Dev shell per repo convention: flake + `nix print-dev-env` (see `conifer/flake.nix` for pattern).
- Flash: `wchisp` over USB (hold PB22 key while powering). Fresh chip: `wchisp verify` fails while debug is on; leave debug on and skip verify. No config writes, never `unprotect` (`mcu.md` § Recovery). SWD: WCH-LinkE on J2. Linux udev rules for VID `1a86`/`4348` (v1 README).

## Starting examples (openwch/ch592 `EVT/EXAM/BLE/`)
`HID_Keyboard`, `HID_Mouse`, `HID_Touch`, `RF_PHY_Tx/Rx/Hop`, `CentPeri`, `BackupUpgrade_*`/`OnlyUpdateApp_*`/`*_JumpIAP` (update loaders), `BLE_USB`. TOUCH lib, USB examples also in EVT.

## Structure (planned)
| Module | Job |
|---|---|
| `keys` | 18 GPIO inputs, pull-up, edge interrupt wake, eager per-key debounce |
| `keymap` | layers, combos, home-row mods; L/R maps; side byte from DataFlash |
| `hid_ble` | left: HID over GATT, bonding/security (`security.md`), battery service (both halves' levels), conn params per OS |
| `hid_usb` | left wired mode, HID only in production; CDC logging dev builds only |
| `split` | RF_PHY link: left windows via `LL_ConnectEventRegister`/`timeUs`, right sync/tracking/retry (`radio.md`) |
| `crypto` | AES-128-CCM on hw AES, counters in DataFlash |
| `trackpad` | both: IQS5xx I2C (event mode, RDY wake). Right: pointer + gestures → mouse reports over split link. Left: scroll/gestures/volume → HID directly |
| `power` | sleep/shutdown (soft-off), wake sources, battery monitor cutoff ~2.9 V (comfort only: spares the cell; safety is U3 + U4 at 2.10 V in hardware) + watchdog, both on before the radio starts, charge estimate (%), LSI calibration |
| `update` | signed IAP loader (optional lockdown) |

## Behavior requirements
- Event-driven: sleep until GPIO/RDY/radio event; no polling loops.
- Eager debounce (report first edge).
- 3 bonded hosts + switch key; pairing only via key combo.
- Sleep timeout; soft-off combo; wake on any key.
- Request 7.5 ms (Linux/Windows), 15 ms on Apple.
- Report battery via BLE Battery Service; right level relayed by left.
- Keymap edits compile-time (no Vial).

## Milestones
1. Flash `HID_Keyboard` on prototype; run `verification.md` tests.
2. Direct-pin keys + BLE HID (left).
3. Split link plain, then scheduled windows, then AES-CCM.
4. Trackpad.
5. Power: sleep, shutdown, battery estimate.
6. USB wired mode, bond switching.
7. Security hardening + lockdown.

## v1 lessons that carry over (WCH parts)
- Enable GPIO port clocks before vendor `GPIO_Init`-style setup.
- SWD handover: keep PB14/PB15 as SWD for a short window after reset and while BOOT is held, then set `RB_DEBUG_EN` and start the trackpad I2C (`mcu.md` § Recovery).
- Boot key decided by position, verified with static_assert in v1 — keep a build-time check that PB22's key stays the boot key.
- Never jump into boot ROM from running firmware with USB/PLL active (v1 CH32X035 hang); prefer ROM entry via PB22 at power-on.
