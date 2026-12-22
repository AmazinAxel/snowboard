# Radio: host link, split link, timing

## Topology
```
right ──2.4G RF_PHY (AES-CCM)──► left ──BLE HID──► host
                                  └──USB HID (wired fallback)──► host
```
- Left = BLE peripheral to host (single BLE connection) + 2.4G listener. Fixed main half.
- Right = 2.4G only (no BLE stack role). Charges/flashes over its own USB-C; never a host link.
- Wired: left plugged in → USB HID; detect via USB bus events (reset/suspend), not a VBUS pin. Right half's keys still arrive over 2.4G.

## Why 2.4G between halves, not BLE
Both work. BLE split (left as `CentPeri`) is supported by an official example; 2.4G chosen for user preference and lower overhead. Coexistence: one radio, time-shared. WCH states RF_PHY coexists with BLE (stack releases radio between events); BLE has priority, colliding 2.4G packets drop → acks + retries required. No official keyboard example combines them.

## Libraries
- Use `RF_PHY` API inside `LIBCH59xBLE.a`: `RF_RoleInit`, `RF_Config(rfConfig_t)`, `RF_Tx`, `RF_Rx`, `RF_Shut`, `RF_SetChannel`, frequency hopping (`RF_FrequencyHoppingTx/Rx`). Auto mode (`LLE_MODE_AUTO`): TX auto-waits for ack (~200 µs timeout); RX auto-acks with payload. Status via `pfnRFStatusCB_t(sta, crc, rxBuf)`. 2M PHY (`LLE_MODE_PHY_2M`) for shorter airtime. Never use access address 0x55555555/0xAAAAAAAA.
- Rejected: `libCH59xRF_FAST.a` (8 kHz mouse lib). Separate 2.4G-only stack with its own TMOS copy → cannot link with BLE lib; designed for always-listening USB-powered CH9160 dongle. WCH's 3-mode mouse switches separate firmware images per mode (`work_mode`), not concurrent.
- `RF_PHY_Hop` example receiver re-arms RX continuously (dongle model) → unusable as-is on battery; our scheduling below replaces it.

## Scheduling (the core design)
Left wakes for each BLE connection event anyway. Piggyback:
1. `LL_ConnectEventRegister(cb)` — called after every connection event (single connection only).
2. `cb(timeUs)`: `timeUs` = µs free before the stack needs the radio for the next event. Decoded from disassembly of `LL_ConnectFreeTmosPrioritID` (`ll_connect.o`):
   ```
   lead   = ceil(conn[0x86] * clockHz / 1e6)   // stack wake lead, µs → RTC ticks
   free   = (conn[0x90] − lead) − now          // next anchor − lead − now (wraps)
   free   = max(free − guard/2, 0)             // guard = ble[0x17] byte
   timeUs = free * 1e6 / clockHz               // 0 = no time
   ```
3. Left opens a short RX window (~150–300 µs, auto-ack) inside that budget. Two placements:
   - **Before next event** (recommended): timer to `timeUs − window − margin`. Right key → host ≈ next event. No extra wake (stack wakes just after anyway).
   - After event (simplest): right key waits a full interval.
4. Right transmits only on change, aimed at predicted windows; learns window timing + its own LSI error from ack timestamps (frequency tracking cancels static LSI offset). Miss (`TX_MODE_RX_TIMEOUT`) → retry next window. After long idle (sync lost) → repeat TX until acked (burst ≤ idle window period).
5. Idle: BLE peripheral latency on; left RF windows every ~100 ms. Cost per window ≈1.2 µC: 100 ms ≈12 µA, 50 ms ≈24 µA, 20 ms ≈60 µA.
6. Channel: change per packet (seq-derived); 2M PHY.

## Latency (Linux/Windows 7.5 ms; macOS/iOS min 15 ms)
| Path | Worst | Avg |
|---|---|---|
| Left key | 7.5 ms | ~3.75 ms |
| Right key, window before event | ~8.5 ms | ~5 ms |
| Right key, window after event | ~15 ms | ~11 ms |
| First right key after idle | + idle window period (~100 ms) | |
| Trackpad motion | + report period (10 ms) | |
Plus debounce: eager (report on first edge). Slave/peripheral latency adds no input latency (peripheral may transmit at any event).

Linux: mainline `l2cap_conn_param_update_req` → `hci_check_conn_params` accepts min ≥ 6 (7.5 ms) and rejects only < 6. Controller firmware may impose its own floor; check with `btmon`. Debugfs `conn_min_interval` affects initial connection only.

## Antenna placement
Top inner corner of each half: the two antennas face each other across the gap, above the trackpads' ground planes and away from the hands, cells and USB plugs. Details: `pcb.md` § Key geometry, § Layout rules.

## Clock: no 32 kHz crystal
- LSI after software calibration: 0.04% typ / 0.2% max (0–60 °C); 0.1/0.5% (−40–85 °C). BLE sleep-clock limit 500 ppm. Typical in spec; worst case exceeds.
- Effect: peripheral widens its own RX windows (`ll_get_sca_own`; declare conservative SCA). Costs power, not connection loss. Worst case after fast temperature swing: missed event → retried next event (rare few-ms hiccup). Disconnect needs seconds of consecutive misses.
- Power: see `power.md` (+3–6 µA typ, +10–15 µA worst, left only). Right: no BLE, drift handled by ack-based tracking.
- Considered: crystal on left only (costs 2 left keys on reversible board), both (37 keys), external 32 kHz oscillator into X32KI (no bypass mode documented). All rejected.
- 32 MHz HSE crystal is mandatory (radio reference). Internal load caps (`RB_XT32M_C_LOAD`: C = n×2+10 pF, reset n=3 → 16 pF); set n=1 for 12 pF crystal. No external load caps.

## Host-side settings
Request 7.5 ms (Linux/Windows), fall back 15 ms (Apple). Peripheral latency when idle. Supervision timeout a few seconds.
