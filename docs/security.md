# Security

Top priority. Threats: keystroke sniffing (both radios), keystroke injection, pairing MITM, tracking, key extraction from flash, malicious reflash.

## Host BLE link
Lib (`CH59xBLE_LIB.h`) supports what's needed:
1. LE Secure Connections: `GAPBOND_PERI_SC_PROTECTION` = TRUE (default FALSE).
2. MITM passkey: `GAPBOND_PERI_MITM_PROTECTION` = 1, `GAPBOND_PERI_IO_CAPABILITIES` = `GAPBOND_IO_CAP_KEYBOARD_ONLY` → host shows 6 digits, user types them. Strongest BLE keyboard pairing.
3. `GAPBOND_KEYSIZE` = 16. Bonding on (`GAPBOND_PERI_BONDING_ENABLED`).
4. Reject weaker pairings: firmware disconnects any link not SC + authenticated.
5. Pairing only on user action: `GAPBOND_PERI_PAIRING_MODE` = `NO_PAIRING` until key combo.
6. Max 3 bonds; accept connections only from bonded hosts (filter accept list; `GAPBOND_AUTO_SYNC_WL`).
7. Privacy: resolvable private addresses (`GAPBOND_AUTO_SYNC_RL`).

## Split 2.4G link
Plain RF_PHY is unencrypted: anyone nearby could read right-half keys or inject keys.
- AES-128-CCM (encrypt + authenticate) built in software around the CH592 hardware AES-128 block.
- Per-keyboard 128-bit key generated at flash time, written to both halves' DataFlash.
- Nonce = monotonic packet counter (persisted, never reused); receiver rejects counter ≤ last seen → no replay. Limit DataFlash wear: persist a reserved block ceiling (e.g. +4096) and jump to it after reset, instead of writing every packet. Include direction bit in nonce (L→R acks vs R→L).
- Jamming cannot be prevented (radio physics); it's DoS, not compromise.

## Device
- Default is an open, recoverable board: `CFG_ROM_READ` = 1 and SWD on, so anyone holding it can read the flash (bond keys, split key) through J2. Locked-down option: `CFG_ROM_READ` = 0 blocks that and also turns SWD off.
- Firmware update threat: PB22 boot key lets anyone with physical access flash malicious firmware.
  - Max-security option: `CFG_BOOT_EN` = 0 + own update loader that only accepts signed images (WCH has IAP/JumpIAP examples to base on).
  - Risk: this gives up the ROM bootloader, and with SWD off too a bug in the loader makes the chip unrecoverable. Test on spare board first. Whether `CFG_BOOT_EN=0` actually blocks PB22 entry is undocumented.
- Production firmware: no BLE OTA (or signed only), no USB CDC/debug logging; wired mode exposes HID only.

## Residual risk
WCH's BLE stack is closed and not independently audited: SC/passkey crypto correctness is trusted, not verified. nRF52840 + Zephyr/ZMK has open, reviewed BLE code; if security must outrank cost/battery, that platform is stronger. Chosen: CH592 with the mitigations above.
