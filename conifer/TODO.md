# TODO: hardware-dependent fixes (not applied)

Everything left over from the November 2026 firmware audit:
- fixes not applied because they can't be checked without the board
- applied changes that still need a test on the board
- smaller leftovers and out-of-scope notes
- the declined S1

Line numbers are as of the audit. Search for the quoted code if they have moved.

## Before touching any of these

Several of these change code that runs **before** `bootKeyCheck()`, or code that can interrupt it. If that code hangs or crashes, hold-A stops working and the only way back in is the WCH-LinkE.

1. **Wire the probe first.**
   - LinkE SWDIO → TP2, SWCLK → TP1, GND → any GND. Leave 3V3 off.
   - `wlink status` must show the chip.
   - Keep it connected while testing.
2. **Back up the known-good image:** `wlink dump` (or `pio run` on the current commit, and keep `.pio/build/snowlayer/firmware.bin`).
3. **One item per flash.** Don't batch them; a failure must point at a single change.
4. **After every flash, test in this order:**
   1. Unplug. Hold A. Plug in. `lsusb` must show `1a86:55e0`. If it doesn't, stop and recover with `wlink`.
   2. Plug in normally. `lsusb` shows `16c0:27e5`. `dmesg` shows no errors or resets.
   3. Type on every key, all three layers, both halves. Hold keys, roll keys, and do six or more keys at once.
   4. Suspend and resume the host with the keyboard plugged in, then type.
5. **Recovery:** `wlink erase` makes the flash blank, and a blank chip falls through to the boot ROM. Then `wchisp` or `pio run -t upload` works over USB again.

Risk to the boot key: **HIGH** = runs before `bootKeyCheck()` or can preempt it. **LOW** = only runs after setup.

---

## C1 — USB PHY set to 3.3 V mode on a 5 V chip

**Boot-key risk: LOW to MEDIUM.** It runs before `bootKeyCheck()`, but it's a single register value with no waiting. If it's wrong, USB won't enumerate, but hold-A should still work because `bootKeyCheck()` doesn't need USB.

- **Where:** `lib/CH32X035_USBHIDKeyboard/src/internal/wch_usbhid_handler.c:61`, in `USB_init()`:
  ```c
  afio |= (AFIO_CTLR_USB_PHY_V33 | AFIO_CTLR_UDP_PUE_1K5 | AFIO_CTLR_USB_IOEN);
  ```
- **Problem:**
  - In `kicad/snowlayer.kicad_pcb`, U1 pad 2 (VDD) is on the `+5V` net, and there's no regulator on the board.
  - Setting `USB_PHY_V33` tells the chip the USB transceiver runs straight off VDD. That's only correct when VDD is 3.3 V.
  - At 5 V the D+/D- drive and the 1.5k pull-up are referenced to 5 V. The USB full-speed limit is 3.6 V.
  - The upstream library comment admits this: "For standard dev boards, force 3.3V config".
- **Impact:** it works on the hosts tried so far, but the signalling is out of spec. That could mean flaky enumeration on some ports, hubs or KVMs, and long-term stress on the host's PHY.
- **Fix to investigate:**
  - Read the `AFIO_CTLR` register description in the CH32X035 reference manual (`USB_PHY_V33`, `UDP_PUE`).
  - Read WCH's official CH32X035 USBFS device example (`USBFS_Device_Init`). From memory it picks the setting from VDD:
    - 5 V: clear `USB_PHY_V33` so the internal 3.3 V regulator feeds the PHY. The example may use a different pull-up setting, possibly `UDP_PUE_10K`.
    - 3.3 V: keep `USB_PHY_V33 | UDP_PUE_1K5`.
  - The exact pull-up value for 5 V is **unverified**. Copy WCH's example, don't guess.
  - The board is always 5 V, so the code can hard-code the 5 V branch. There's no need for `PWR_VDD_SupplyVoltage()`, which is why B1's PWR clock can then go.
- **How to verify:**
  - Enumeration works on several hosts and ports, including through a hub.
  - Optionally, put a scope on D+ while idle: it should sit around 3.0–3.6 V, not about 4.5 V.
  - Run the boot-key test above.

---

## C2 — Report endpoint is never set back to NAK after a transfer

**Boot-key risk: HIGH.** This is a change to the interrupt handler, which can preempt setup.

- **Where:** `wch_usbhid_handler.c:257`, in the IRQ handler's IN-token branch:
  ```c
  case 1: wch_hid_ep1_complete = 1; break; // Signal EP1 Done
  ```
  Related: `USB_write()` at :228–241.
- **Problem:**
  - EP1 is configured with `USBFS_UEP_AUTO_TOG`.
  - `USB_write()` arms EP1 with `T_RES_ACK`, and nothing ever sets it back to `T_RES_NAK`.
  - So the hardware answers every 1 ms host poll by re-sending the last report, forever.
  - WCH's examples set NAK by hand in this branch.
- **Impact:**
  - About 1000 USB interrupts per second while idle, plus constant bus traffic.
  - `USB_write()`'s `memcpy` into `wch_usbhid_EP1_buffer` can overlap the controller reading that buffer for a poll. The host then gets a report that mixes old and new bytes for 1 ms, which can mean a doubled or missing keypress.
  - The read-modify-write of `UEP1_CTRL_H` at :241 can race the hardware toggling `T_TOG`. Today the endless re-send hides this. Once NAK is fixed, the race goes away too, because the write only happens after the previous transfer finished.
- **Fix:**
  ```c
  case 1:
    USBFSD->UEP1_CTRL_H = (USBFSD->UEP1_CTRL_H & ~USBFS_UEP_T_RES_MASK) | USBFS_UEP_T_RES_NAK;
    wch_hid_ep1_complete = 1;
    break;
  ```
  Check the toggle handling against the WCH example: with `AUTO_TOG` the hardware should still toggle by itself.
- **Behavior change:** the host only gets a report when something changes. That's the normal behavior for HID keyboards.
- **How to verify:**
  - `usbmon` / Wireshark on Linux (`modprobe usbmon`) before and after. Idle IN packets with data should drop from about 1000/s to 0, with only NAKs left.
  - Typing, rolls and held keys all still work.
  - The full boot-key test.

---

## C4 — SET_CONFIGURATION accepts any value and never resets the endpoint

**Boot-key risk: HIGH.** Interrupt handler.

- **Where:** `wch_usbhid_handler.c:138`:
  ```c
  case 0x09: // SET_CONFIGURATION
    USB_Config  = USB_SetupBuf->wValueL; USB_ENUM_OK = 1; break;
  ```
- **Problem:**
  - Configuration 0 ("unconfigure") still sets `USB_ENUM_OK = 1`, so reports keep flowing while the device is unconfigured.
  - Values other than 0 and 1 should be stalled.
  - EP1's data toggle and state aren't reset on (re)configuration. The first report after a reconfigure without a bus reset can be dropped as a duplicate.
- **Fix:**
  - `wValueL > 1` → stall (`len = 0xff`).
  - Otherwise set `USB_ENUM_OK = (wValueL != 0)`, and reset EP1 with `USBFSD->UEP1_CTRL_H = USBFS_UEP_AUTO_TOG | USBFS_UEP_T_RES_NAK; wch_hid_ep1_complete = 1;`.
- **Impact today:** low. Real hosts almost always do a bus reset first.
- **How to verify:** enumeration plus suspend/resume. On Linux, `echo 0 > /sys/bus/usb/devices/<dev>/bConfigurationValue` then `echo 1`, and the keyboard must type again.

---

## C5 — GET_IDLE / GET_PROTOCOL ignore wLength

**Boot-key risk: HIGH** (interrupt handler), although the change is trivial.

- **Where:** `wch_usbhid_handler.c:152` and `:160`. Both set `len = 1` unconditionally.
- **Problem:**
  - If a host sends `wLength = 0`, the device still sends 1 byte. That's a protocol error.
  - `USB_SetupLen -= len` then underflows to 0xFFFF. That value isn't read later, so there's no memory impact.
- **Fix:** `len = USB_SetupLen ? 1 : 0;` in both cases.
- **Impact today:** none seen. Real hosts send `wLength = 1`.
- **Priority:** lowest. Only fold it in alongside C2 or C4, never on its own flash.

---

## C6 — Suspend handling and remote wakeup

**Boot-key risk: HIGH.** Interrupt handler and descriptor changes.

- **Where:**
  - `USB_write()` busy-waits at `wch_usbhid_handler.c:228`: `uint32_t timeout = 5000000;`.
  - Config descriptor at `wch_usbhid_descr.c:83`: `0x80, // bmAttributes (Bus Powered)`.
  - The `USBFS_UIF_SUSPEND` handler only clears the flag.
- **Problem:**
  - While the host is suspended (laptop asleep), each changed report spins up to the timeout. That's roughly 0.5 s, estimated from instruction count, not measured. Scanning stops during that time.
  - There's no remote wakeup, so pressing a key never wakes the computer.
- **Fix to investigate:**
  1. Track a `suspended` flag in the IRQ handler (set on `USBFS_UIF_SUSPEND`, clear on bus activity or resume). `USB_write()` should return 0 at once while suspended. C3's `reportPending` already resends after resume.
  2. Remote wakeup:
     - Set bit 5 in `bmAttributes` (`0xA0`).
     - Handle `SET_FEATURE` / `CLEAR_FEATURE(DEVICE_REMOTE_WAKEUP)` (requests 0x03 and 0x01, currently stalled).
     - On a key press while suspended and enabled, signal resume. The CH32 USBFS has a device "remote resume" bit in `UDEV_CTRL` or `BASE_CTRL`; find its name in the reference manual or the WCH example.
- **How to verify:**
  - Sleep the host and press a key: it should wake.
  - After resume, keys held during sleep should be correct.
  - The boot-key test.

---

## P1 — USB interrupt handler saves registers twice

**Boot-key risk: HIGH.** If the interrupt prologue is wrong, every USB interrupt corrupts registers.

- **Where:** `wch_usbhid_handler.c:246`:
  ```c
  void USBFS_IRQHandler(void) __attribute__((interrupt));
  ```
- **Problem:**
  - The core's startup turns on the hardware register stack: `csrw 0x804, 3` in `.platformio/packages/framework-arduino-openwch-ch32/system/CH32X035/SRC/Startup/startup_ch32x035.S`.
  - Plain `interrupt` makes GCC also save 19 registers in software, which is redundant.
  - The framework's own handlers use `interrupt("WCH-Interrupt-fast")`, which relies on the hardware stack.
- **Fix:** `__attribute__((interrupt("WCH-Interrupt-fast")))`.
- **Gain:** about 40 fewer instructions per USB interrupt and about 70 B of flash. That's small, unless C2 isn't done, in which case it's 1000 interrupts a second.
- **Risk:** it depends on the hardware stack staying enabled with enough nesting depth for the handler. The current startup gives two levels (nesting plus the hardware stack).
- **How to verify:** disassemble `USBFS_IRQHandler` (`riscv-wch-elf-objdump -d`). It should start without the block of `sw` instructions and end in `mret`. Then do the full test checklist, especially fast typing and suspend/resume.

---

## B1 — Unused PWR clock enable

**Boot-key risk: HIGH** (in theory). It runs in `USB_init()` before `bootKeyCheck()`, although it's very likely harmless.

- **Where:** `wch_usbhid_handler.c:37`:
  ```c
  RCC_APB1PeriphClockCmd(RCC_APB1Periph_PWR, ENABLE); // Power Clock for voltage check
  ```
- **Problem:** no voltage check exists, so the comment is wrong and the clock is unused.
- **Fix:** delete it, **unless** C1 ends up reading VDD through `PWR_VDD_SupplyVoltage()`. Decide after C1.
- **Gain:** a few bytes. Bundle it with C1 rather than spending a flash on it.

---

## D1b — Set up all rows with one GPIO_Init call

**Boot-key risk: HIGH.** It changes the order of GPIO setup right before `bootKeyCheck()`. GPIO setup is what broke the board before (see "GPIO traps" in `CLAUDE.md`).

- **Where:** `src/main.cpp:263–270`, the per-row loop in `setup()`.
- **Today:** eight `GPIO_Init()` calls, each followed by `BSHR` to idle the row high. Between a pin's mode switch and its `BSHR`, it drives low for a moment.
- **Proposed:**
  ```c
  constexpr uint16_t ROW_MASK = ROW_PINS[0] | ... | ROW_PINS[7];  // 0x07D9
  GPIOB->BSHR = ROW_MASK;            // output latch high before the pins become outputs
  GPIO_InitTypeDef rows = { ROW_MASK, GPIO_Speed_50MHz, GPIO_Mode_Out_PP };  // check field order
  GPIO_Init(GPIOB, &rows);
  ```
- **Gain:** fewer lines, and no low glitch on rows at boot.
- **Check first:**
  - Does `GPIO_Init()` in `ch32x035_gpio.c` handle a mask that spans `CFGLR` (pins 0–7) and the write-only `CFGHR` (pins 8–15, RAM shadow) in a single call? The column call only covers pins 0–5.
  - Does writing `BSHR` before the pin is an output latch the value on this part?
- **How to verify:** the boot-key test first, then every key on both halves. Row 4 and the right half are the far end of the cable.

---

## ST2 — Settle delay is uncalibrated; scan pacing may not hold

**Boot-key risk: MEDIUM.** `bootKeyCheck()` uses `settleDelay()`. Keep its settle at least as long as today's.

- **Where:** `src/main.cpp:79` `MATRIX_SETTLE_CYCLES = 150`, and `settleDelay()`.
- **Problem:**
  - The loop compiles to 3 instructions (`nop`, `addi`, `bnez`). That's about 450–900+ cycles per settle at 48 MHz with 2 flash wait states, so roughly 9–19 µs instead of the "handful of µs" the comment says.
  - At 16 settles per scan that's about 150–300 µs, against `SCAN_INTERVAL_US = 200`.
  - If a scan already takes more than 200 µs, pacing never kicks in. Debounce is then 5 × the real scan time, not 1 ms.
  - All of this is **unmeasured**.
- **Investigate:**
  1. Measure first. Toggle a free pin (PA6 or PA7 are unconnected) once per `loop()` and put a scope or logic analyzer on it. Or, temporarily, count `loop()` calls per 1 ms SysTick period and show the count in a `DEBUG_ROW`-style build.
  2. If the scan really is over 200 µs, either lower `MATRIX_SETTLE_CYCLES` carefully or replace the loop with a SysTick-timed settle in µs (`SysTick->CNT` counts 48 per µs). Handle the wrap at `CMP`.
  3. Write down the measured scan time in the comments and in `CLAUDE.md`.
- **Watch for:** phantom presses or "one key reads as its whole column" (see the comment above `MATRIX_SETTLE_CYCLES`) if the settle gets shorter.

---

## M2 — Report endpoint sized for 64 bytes, report is 8

**Boot-key risk: LOW to MEDIUM.** It changes the descriptor the host enumerates against, but no code that runs before the boot-key check.

- **Where:**
  - `wch_usbhid_internal.h:10`: `#define EP1_SIZE 64`.
  - `wch_usbhid_descr.c:109`: `0x40, 0x00, // wMaxPacketSize (64 bytes)`.
  - The buffer is `EP1_SIZE + 2` = 66 B.
- **Fix:** `wMaxPacketSize` 8, and `EP1_SIZE` 8. Keep the `+ 2` padding the controller expects.
- **Gain:** about 58 B of RAM. RAM is only 2.8% used, so this is the lowest-value item here.
- **How to verify:** `lsusb -v` shows `wMaxPacketSize 0x0008`; typing works; test on Windows and macOS hosts as well if possible.

---

## S2 — USB serial number is the chip's unique ID

**Boot-key risk: LOW.** It only changes descriptor data that the host reads after setup, but the host sees the change. This was approved but left out of the audit by mistake, and it can't be confirmed without a host test.

- **Where:**
  - `lib/CH32X035_USBHIDKeyboard/src/internal/wch_usbhid_descr.c`: `wch_usbhid_SerDescr` and `generate_serial_descriptor()`. The latter reads `CH32X035_ESIG_UNIID1..3` from `wch_usbhid_config.h`.
  - Device descriptor `.iSerialNumber = 3`.
  - In `wch_usbhid_handler.c`, the string request `default:` case returns the serial for any unknown index.
- **Problem:** the serial is `"KB"` plus the 96-bit factory chip ID. Every computer you plug into (and any local process via `lsusb -v` or `/sys`) sees a stable, globally unique hardware ID. That lets the keyboard be tracked across machines.
- **Options:**
  1. No serial: `.iSerialNumber = 0`, then delete `wch_usbhid_SerDescr`, `generate_serial_descriptor()`, `uint32_to_hex()` and the `UNIID` defines. The string `default:` case should then stall instead of returning the serial. This saves flash and RAM.
  2. A fixed serial, e.g. `"SNOWLAYER1"`. It's still stable but no longer unique per chip.
- **Tradeoff:** with no serial, Windows treats the keyboard as a new device on each USB port (driver install per port, but it works). Linux and macOS don't care.
- **How to verify:** `lsusb -v -d 16c0:27e5` shows `iSerial 0` (or the fixed string); typing works; on Windows, plug into two ports and confirm it works in both.

---

## Applied in the audit, still needs a hardware test

These are in the tree, uncommitted at the time of writing. They were checked in software only:
- builds
- `static_assert`s
- host-side differential tests of `updateReport()` against the original source
- byte comparison of the USB descriptors

None has run on the board yet. Use the test procedure at the top, with the probe connected. A failure here means reverting with `git` and re-flashing.

| Change | Where | What to check on hardware | Software evidence |
|---|---|---|---|
| Framework dead code dropped (`-DUART_MODULE_ONLY -DEXTI_MODULE_DISABLED`). Flash 8276→4276 B, RAM 760→580 B in total with the items below | `platformio.ini` `build_flags` | Board boots, enumerates, hold-A works. The startup code no longer runs the Serial1 constructor; the vector table has default handlers for EXTI | Serial1 constructor only fills struct fields (`HardwareSerial.cpp:33-41`); no `attachInterrupt` anywhere. Note: the machine code for `setup()` is **not** byte-identical, because the compiler now inlines `GPIO_Init` |
| Duplicate flash wait-state write removed from `USB_init()` | `wch_usbhid_handler.c` | Board boots at 48 MHz with no hard faults | Disassembly of `SystemInit` writes the same 2 wait states to `FLASH->ACTLR` first |
| Dead `#ifdef UDP_PUE_MASK` branches removed | `wch_usbhid_handler.c` | none beyond boot and enumeration | The removed branch could never compile in |
| `ROW_PINS` mask table replaces `ROW_BITS` shifts | `src/main.cpp` | Hold-A test; every key on all 8 rows | A `static_assert` pins each mask to the PCB wiring; a deliberately wrong table fails the build |
| Wrapper class removed (`Keyboard.begin/sendReport` → `USB_init/USB_write`) | `src/main.cpp`, `USBHIDKeyboard.h`, `.cpp` deleted | Enumeration and typing | Same calls the wrapper made |
| C3: dropped reports are resent (`reportPending`) | `src/main.cpp` `updateReport()`, `loop()` | Hold a key (or Shift) while plugging in, or across host suspend/resume: the host should see it held once enumeration completes. Also check typing latency is unchanged | Differential test: identical to the original over 800k steps when the host is ready; with the host unready 20% of the time, the state always caught up |
| C7: NUM layer R15 is Enter (was `'` via fall-through) | `src/keymap.h` | Hold NUM, press the key right of `=` on the home row → Enter | Keymap data only |
| Layer latch uses the BASE bit instead of `0x80`; report branch simplified | `src/main.cpp` | Layers, layer rolls, weak shift (`(` rolled into `-` must give `(-`) | Differential test, 0 differences over 800k random steps; a mutation was caught |
| String descriptors right-sized (M1) | `wch_usbhid_descr.c`, `wch_usbhid_usb.h` | `lsusb -v`: manufacturer "WCH", product "CH32X035-Keyboard", serial "KB" + 24 hex chars, same as before | First `bLength` bytes are identical to the original for every descriptor. The serial placeholder differs, but it's overwritten in `USB_init()` before any host request |
| Keymap checks moved to `static_assert`s; `check_keymap.sh` deleted | `src/main.cpp` | none (compile-time only) | Moving A, breaking a row pin, or putting `LAYER()` on a non-BASE layer each fail `pio run` |
| Dev shell: `python3`, `openocd` removed from `flake.nix` | `flake.nix` | `pio run -t upload` with `upload_protocol = isp` (hold A), and once with `upload_protocol = wch-link`. PlatformIO's own `tool-wchisp` / `tool-openocd-riscv-wch` (typed `uploader` in `platform.json`) should be first on PATH | Shell builds, `pio run` works; uploads not run |

---

## Smaller leftovers from the audit

Each of these was noticed but not raised as a fix, or was out of the firmware-only scope.

### EP0 receive buffer overrun: unverified

- **Where:** `wch_usbhid_EP0_buffer[EP0_SIZE + 2]` in `wch_usbhid_descr.c`.
- **Open question:** does the CH32X035 USBFS controller cap an incoming EP0 OUT packet at 64 bytes, or can a misbehaving host write more into the 66-byte buffer? The header has no receive-length limit register.
- **Do:** check the "USBFS" chapter of the reference manual for the device-mode receive limit. If the controller doesn't enforce it, a hostile host could overwrite the RAM after the buffer.

### EP0 OUT handler is loose

- **Where:** `USB_EP0_OUT()` in `wch_usbhid_handler.c`.
- **Problem:**
  - It treats any OUT stage as `SET_REPORT` when `USB_SetupReq == 0x09`, without checking the request type (standard `SET_CONFIGURATION` is also 0x09).
  - It doesn't check `USBFS_U_TOG_OK`.
  - It always clears `R_TOG`.
- **Impact:** a `SET_REPORT` longer than 64 bytes would fail its third packet on a toggle mismatch. LED data is ignored anyway, so the impact is low.
- **Do:** fold this into the C2/C4 interrupt-handler work.

### Report on more than 6 keys (ErrorRollOver)

- **Where:** pass 3 in `updateReport()`, `src/main.cpp`.
- **Today:** keys beyond 6 are silently dropped, as QMK does.
- **HID spec:** boot keyboards should report `ErrorRollOver` (0x01) in all six slots.
- **Decide:** whether you want spec behavior. It changes what the host sees during 7+ key mashes.

### DEBUG_ROW build disturbs host state

- **Where:** `debugType()` in `src/main.cpp`.
- **Problem:** it sends its own reports, ending with an all-zero release, but doesn't touch `lastReport`. If keys are held while debug output types, the host drops them until the next change, despite the comment saying "normal typing still works alongside it".
- **Fix:** after a debug burst, resend `lastReport`, or document the limitation in the comment.

### Startup busy-waits in USB_init()

- **Where:** `wch_usbhid_handler.c:45` (50000), `:64` (20000), `:83` (100000). These are `volatile int` loops, roughly 30 ms in total, estimated.
- **Note:** they run before `bootKeyCheck()`. Shortening them speeds up boot slightly but touches the pre-boot-key path. The host waits at least 100 ms after attach anyway, so the gain is small.
- **Only if:** WCH's reference manual gives the real SIE reset and PHY settle times.

### Device identity strings and VID/PID

- **Where:** `wch_usbhid_config.h`.
- **Today:** the keyboard reports as "WCH" / "CH32X035-Keyboard" with VID:PID `16c0:27e5`.
  - 0x16C0 is the shared Van Ooijen (V-USB) vendor ID. Whether PID 0x27E5 is one of its free shared PIDs, and what naming rules come with it, is **unverified**.
- **Consider:**
  - Product string "Snowlayer". This is host-visible.
  - Confirm the VID/PID terms, or switch to a PID allocated for the project.
- If the PID changes, update `CLAUDE.md` (it says `16c0:27e5` in the bootloader section) and any udev rules.

### Framework atexit overhead

- **Problem:** `handle_reset` in the core's startup calls `atexit(__libc_fini_array)`, which pulls in `__register_exitproc` (about 170 B flash) and `_global_atexit0` (140 B RAM). The firmware never exits.
- **Options:** removing it needs a linker override (e.g. a stub `atexit`). It touches startup code, so it's high risk to the boot path for little gain. Probably leave it.

### cppcheck style notes

- **Where:** `src/main.cpp`, at the `USB_write((const uint8_t*)&report, ...)` calls.
- **Problem:** cppcheck flags the C-style casts as `dangerousTypeCast`.
- **Fix:** use `reinterpret_cast<const uint8_t*>(&report)`. This is cosmetic.

### Outside conifer/ (noticed, not audited)

- **README udev rules:**
  - `SUBSYSTEM=="usb", ATTRS{idVendor}=="1a86", MODE="0666"` gives every local user raw access to all WCH devices, including the bootloader, so any process could reflash the keyboard while it's in boot mode.
  - Prefer `TAG+="uaccess"` scoped to `1a86:55e0`.
  - The `plugdev` group doesn't exist on NixOS by default.
  - The code block is labelled `nix` but is udev syntax.
- **README claims:**
  - "I broke out the UART pins … use a programmer": the recovery pads are actually SWD (TP1/TP2, WCH-LinkE).
  - "This firmware is only partly complete": it has three working layers.
  - "Kalih" should be "Kailh".
  - "mounting holes are 2.2mm radius": the footprint is `MountingHole_2.2mm_M2`, which is a 2.2 mm diameter.
- **PCB, next revision** (already noted in `CLAUDE.md`):
  - Route NRST/PC3 to a pad, so there's a hardware recovery path that doesn't depend on the firmware.
  - Check the USB-C CC pull-downs (PC14/CC1 and PC15/CC2 are unconnected on the MCU).
- **Environment:** `nix` on this machine has an offline binary cache configured (`alecpc:5000`). Commands needed `--option substituters https://cache.nixos.org` to work. This is machine config, not the repo.

---

## S1 — Pin the PlatformIO platform (declined for now, kept for reference)

No board risk; this is build host only.

- **Where:** `platformio.ini:12`: `platform = https://github.com/Community-PIO-CH32V/platform-ch32v.git`. This follows the latest GitHub version.
- **Problem:**
  - Builds aren't reproducible. Each fresh clone or `pio pkg update` pulls whatever upstream has.
  - The platform's Python build scripts run on your machine.
  - The Arduino core is also pulled by branch from the platform's `platform.json`.
- **Fix:**
  ```ini
  platform = https://github.com/Community-PIO-CH32V/platform-ch32v.git#f26b06a
  platform_packages =
      framework-arduino-openwch-ch32 @ https://github.com/Community-PIO-CH32V/arduino_core_ch32.git#3820604
      toolchain-riscv @ https://github.com/Community-PIO-CH32V/toolchain-riscv-linux.git#fde267f
  ```
  These are the versions the audit built and tested against.
- **Cost:** updates become a manual bump of these hashes.
