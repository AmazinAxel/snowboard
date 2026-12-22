// Snowlayer — 42-key split keyboard firmware for the CH32X035G8U6.
//
// Single MCU drives both halves over the USB-C interconnect: 6 columns
// (PA0-PA5) x 8 rows (PB0-PB10). Rows 0-3 are the left half, rows 4-7 the
// right. See CLAUDE.md for the wiring table.
//
// To change your layout, edit keymap.h. You should not need to touch this file.

#include <Arduino.h>
#include <USBHIDKeyboard.h>

#include "keycodes.h"
#include "keymap.h"

// --- Wiring -----------------------------------------------------------------
// Rows are driven (push-pull outputs), columns are sensed (inputs with pull-up).
//
// Push-pull, as in the last known-working revision. A deselected row at 3.3V
// cannot fight the column pull-ups: the diode is reverse-biased that way.
// This is ROW2COL in QMK terms, and it is set by the diode orientation on the
// PCB: the cathode sits at the row (D1 pin 1 = ROW0, pin 2 = anode = the switch
// side). Current can therefore only flow switch -> row, so the row is the end
// that must be pulled LOW and the column is the end that is sensed.
//
// Every column is on GPIOA and every row on GPIOB, which lets the scan touch
// the registers directly: one write to select a row, one read to sample all
// six columns at once. Arduino's digitalRead/digitalWrite would do a pin-map
// lookup per pin — 48 of them per full scan.
//
// Columns are PA0..PA5, so bit c of GPIOA->INDR is column c directly and a
// sampled row needs no remapping.

// Row pin masks on GPIOB (ROW0..ROW7 = PB0, PB3, PB4, PB6, PB8, PB7, PB10,
// PB9). Taken from the MCU pad -> net mapping in snowlayer.kicad_pcb, not from
// pin order: ROW0=pad13, ROW1=pad14, ROW2=pad15, ROW3=pad17, ROW4=pad19,
// ROW5=pad18, ROW6=pad21, ROW7=pad20. Two traps in there — ROW4/ROW5 are
// swapped relative to pad order (ROW5=PB7 on pad 18, ROW4=PB8 on pad 19), and
// PB1 is not a row at all: it does not exist on the G8U6 package.
static constexpr uint16_t ROW_PINS[NUM_ROWS] = {
  GPIO_Pin_0, GPIO_Pin_3, GPIO_Pin_4, GPIO_Pin_6,
  GPIO_Pin_8, GPIO_Pin_7, GPIO_Pin_10, GPIO_Pin_9
};
// Same bits as the PCB pad->net table above (PB0,3,4,6,8,7,10,9). The boot key
// row (ROW1 = PB3) is what bootKeyCheck() drives; a wrong mask there kills the
// only firmware recovery path, so pin it at compile time.
static_assert(ROW_PINS[0] == (1u << 0) && ROW_PINS[1] == (1u << 3) &&
              ROW_PINS[2] == (1u << 4) && ROW_PINS[3] == (1u << 6) &&
              ROW_PINS[4] == (1u << 8) && ROW_PINS[5] == (1u << 7) &&
              ROW_PINS[6] == (1u << 10) && ROW_PINS[7] == (1u << 9),
              "ROW_PINS must match the PCB row wiring");

#define COL_MASK 0x3Fu  // bits 0..5, one per column

// --- Tuning -----------------------------------------------------------------
// Debounce: a key must read the same for this many consecutive scans before
// the change is reported. Scans are paced to SCAN_INTERVAL_US, so 5 scans is
// ~1ms — about one USB poll, so debouncing costs no perceptible latency.
// Raise this if you get chatter from worn switches.
// ponytail: per-key counters, plenty for 42 keys; no fancier algorithm needed.
static const uint8_t DEBOUNCE_SCANS = 5;

// Settle time for a row line, in busy-loop iterations (a few cycles each at
// 48MHz, so 150 is a handful of microseconds). Used both after a row is driven
// low and after it is released. The interconnect between halves is the longest
// run, so this is the knob to turn if the far half ever reports phantom presses.
//
// The release settle matters too: a column pulled low through a pressed key
// only recovers through its pull-up once the row goes high, and sampling the
// next row before then attributes that press to it too. The symptom is one key
// reporting as its entire column, worst on row 4 (the right half's top row, the
// far end of the interconnect). Raise this if that appears.
//
// Two settles per row x 8 rows must stay under SCAN_INTERVAL_US, or the scan
// stops being paced and the debounce window stretches with it.
//
// Arduino's delayMicroseconds() does 64-bit division, which the core's 32-bit
// divider can't do — a software routine that costs more than the delay itself
// at this scale.
static const uint32_t MATRIX_SETTLE_CYCLES = 150;

static inline void settleDelay() {
  for (uint32_t i = 0; i < MATRIX_SETTLE_CYCLES; i++) __asm__ volatile("nop");
}

// Target time for one full matrix scan, in microseconds.
//
// This is what makes DEBOUNCE_SCANS a fixed time rather than whatever a scan
// happens to cost: 200us gives five scans per 1ms USB frame. It is a floor, not
// a period — a scan that already takes longer falls straight through the wait.
static const uint32_t SCAN_INTERVAL_US = 200;

// Held at plug-in, this key drops the board into the USB bootloader. A physical
// position, not a keycode, so it works whatever the keymap says: A at ROW1/COL1.
#define BOOT_KEY_ROW 1
#define BOOT_KEY_COL 1

// Compile-time keymap checks (a failing one fails the build).
static_assert(KEYMAP[BASE][BOOT_KEY_ROW][BOOT_KEY_COL] == KC_A,
              "A is not at BOOT_KEY_ROW/BOOT_KEY_COL: update BOOT_KEY_* in main.cpp to where A moved");
static_assert(NUM_LAYERS <= 8, "layer mask is a uint8_t: at most 8 layers");

// LAYOUT() placement: feed 1..42 in visual order and check where each lands.
static constexpr uint8_t LAYOUT_TEST[NUM_ROWS][NUM_COLS] = LAYOUT(
   1,  2,  3,  4,  5,  6,    7,  8,  9, 10, 11, 12,
  13, 14, 15, 16, 17, 18,   19, 20, 21, 22, 23, 24,
  25, 26, 27, 28, 29, 30,   31, 32, 33, 34, 35, 36,
              37, 38, 39,   40, 41, 42);

static constexpr bool rowIs(const uint8_t (&row)[NUM_COLS], uint8_t a, uint8_t b,
                            uint8_t c, uint8_t d, uint8_t e, uint8_t f) {
  return row[0] == a && row[1] == b && row[2] == c &&
         row[3] == d && row[4] == e && row[5] == f;
}
static_assert(rowIs(LAYOUT_TEST[0],  1,  2,  3,  4,  5,  6), "LAYOUT row 0 (left top)");
static_assert(rowIs(LAYOUT_TEST[4],  7,  8,  9, 10, 11, 12), "LAYOUT row 4 (right top)");
static_assert(rowIs(LAYOUT_TEST[1], 13, 14, 15, 16, 17, 18), "LAYOUT row 1 (left home)");
static_assert(rowIs(LAYOUT_TEST[5], 19, 20, 21, 22, 23, 24), "LAYOUT row 5 (right home)");
static_assert(rowIs(LAYOUT_TEST[2], 25, 26, 27, 28, 29, 30), "LAYOUT row 2 (left bottom)");
static_assert(rowIs(LAYOUT_TEST[6], 31, 32, 33, 34, 35, 36), "LAYOUT row 6 (right bottom)");
static_assert(rowIs(LAYOUT_TEST[3],  0,  0,  0, 37, 38, 39), "LAYOUT row 3 (left thumbs)");
static_assert(rowIs(LAYOUT_TEST[7],  0,  0,  0, 42, 41, 40), "LAYOUT row 7 (right thumbs, reversed)");

// Every LAYER() key must sit on BASE only, and name a real non-base layer.
static constexpr bool layerKeysValid() {
  for (int l = 0; l < NUM_LAYERS; l++)
    for (int r = 0; r < NUM_ROWS; r++)
      for (int c = 0; c < NUM_COLS; c++) {
        uint8_t k = KEYMAP[l][r][c];
        if (!IS_LAYER(k)) continue;
        if (l != BASE) return false;
        if (LAYER_NUM(k) == 0 || LAYER_NUM(k) >= NUM_LAYERS) return false;
      }
  return true;
}
static_assert(layerKeysValid(), "LAYER() keys must be on BASE only, with 0 < layer < NUM_LAYERS");

// --- State ------------------------------------------------------------------
// Debounced matrix state, one bit per column (bit c = column c) per row. A set
// bit means pressed. Bitmasks instead of a bool[8][6] so one GPIO read fills a
// row and one XOR finds the columns that changed.
static uint8_t keyDown[NUM_ROWS];
// Consecutive scans a key has read differently from its committed keyDown
// state. Reaching DEBOUNCE_SCANS commits the new reading and resets to 0.
static uint8_t stableCount[NUM_ROWS][NUM_COLS];
// Bit c set while stableCount[r][c] is nonzero. A row with no disagreeing
// column and nothing counting (nearly every scan) skips the column loop.
static uint8_t counting[NUM_ROWS];
static uint8_t heldLayer[NUM_ROWS][NUM_COLS];    // layer a key resolved on

static KeyReport report;
static KeyReport lastReport;
// Set when a changed report could not be sent (device not configured yet);
// loop() rebuilds and retries until USB_write accepts it.
static bool reportPending;

// Shift for an S(k) key follows the most recently pressed key only ("weak"
// shift). Applying it whenever any S(k) key is held turns a roll like ( then -
// into ( then _, because the host reads the new key against the report's mods.
static bool weakShift;

// Held-key state for weak-shift edge detection: bit c per row, tracking which
// keys were down on the previous report.
static uint8_t prevKeyDown[NUM_ROWS];

// SysTick count at the last scan, for pacing. The core runs SysTick off HCLK,
// counting up from 0 to CMP and reloading every 1ms. Read directly because
// micros() does a 64-bit division per call, and its formula assumes a
// down-counter, so on this setup it runs backwards within each millisecond.
static uint32_t lastScanTick;

// Power-on recovery: if A is held at plug-in, reboot into the CH32X035 factory
// USB bootloader so the board can be re-flashed with wchisp over USB-C.
//
// Reads the matrix directly rather than going through the debounced state,
// because this runs before the scan loop exists. It depends only on the GPIO
// setup and a reset, so it still works if the keymap is wrong or loop() hangs.
// A stuck or shorted A at power-on drops you to the bootloader instead of the
// keyboard, which a replug undoes.
//
// Do NOT jump to 0x1FFFF000 directly: the bootloader expects the chip in its
// reset state, and with USB and the PLL already running it hangs. The supported
// path is to set the BOOT start-mode bit in FLASH->STATR and then reset, so the
// boot ROM runs from a clean chip. The bit is sticky only across this reset.
static void bootKeyCheck() {
  // Let the column pull-ups charge the lines before the first sample. The rows
  // were configured microseconds ago and an undriven column still reads low
  // until its pull-up wins, which would look like every key held at once.
  for (uint32_t i = 0; i < 20000; i++) __asm__ volatile("nop");

  // Sample twice with the row released in between. A real held key reads
  // pressed both times; a line that has not settled does not.
  const uint32_t row = ROW_PINS[BOOT_KEY_ROW];
  uint32_t sampled = COL_MASK;
  for (uint8_t i = 0; i < 2; i++) {
    GPIOB->BCR = row;   // select A's row
    settleDelay();
    sampled &= ~GPIOA->INDR;
    GPIOB->BSHR = row;  // release it
    settleDelay();      // leaves the line high for the scan loop's first pass
  }

  // A must read pressed. Deliberately not an exact match on A alone: the
  // neighbouring switches on this row may not be soldered yet, and an unpopulated
  // position can float. Requiring exactly one bit made the hatch impossible to
  // trigger on a partially built board.
  if (!(sampled & (1u << BOOT_KEY_COL))) return;

  // Still refuse the degenerate case: every column set means the matrix is
  // misreading rather than the user holding the whole row. That reading is what
  // once caused a boot loop.
  if (sampled == COL_MASK) return;

  // USB has been initialised by the time this runs, but nothing is enumerated
  // yet and the host has seen no reports, so there is nothing to tear down —
  // set the start-mode flag and reset.
  __disable_irq();
  SystemReset_StartMode(Start_Mode_BOOT);
  NVIC_SystemReset();
}

// Resolve a key position against the layer stack: highest active layer wins,
// KC_TRNS falls through. Done at compile time for every combination of
// non-base layers, so the runtime lookup is one flash load with no loop or
// KC_TRNS branch. 2^(NUM_LAYERS-1) masks x 48 bytes: 192 B at 3 layers, 6 KB
// at 8 (still fits; revisit if layers grow past ~6).
// layerMask always has the BASE bit set (see the latch in updateReport).
struct ResolvedMap {
  uint8_t k[1u << (NUM_LAYERS - 1)][NUM_ROWS][NUM_COLS];
  constexpr ResolvedMap() : k{} {
    for (unsigned m = 0; m < (1u << (NUM_LAYERS - 1)); m++)
      for (int r = 0; r < NUM_ROWS; r++)
        for (int c = 0; c < NUM_COLS; c++) {
          uint8_t out = KC_NO;
          unsigned mask = (m << 1) | 1u;
          for (int l = NUM_LAYERS - 1; l >= 0; l--) {
            if (!((mask >> l) & 1u)) continue;
            if (KEYMAP[l][r][c] != KC_TRNS) { out = KEYMAP[l][r][c]; break; }
          }
          k[m][r][c] = out;
        }
  }
};
static constexpr ResolvedMap RESOLVED{};
static_assert(RESOLVED.k[0][BOOT_KEY_ROW][BOOT_KEY_COL] == KC_A, "resolver: base layer");

static inline uint8_t resolveKey(uint8_t layerMask, uint8_t r, uint8_t c) {
  return RESOLVED.k[layerMask >> 1][r][c];
}

// Replaces the core's weak pre_init() (board.c), which only calls
// systick_init(). Same SysTick setup — HCLK, auto-reload at 1 ms, so the pacing
// in loop() reads the same CNT/CMP — minus the interrupt: nothing here uses
// millis()/micros()/delay(), so the 1 kHz SysTick_Handler only bumped an unread
// msTick and stole cycles from the scan. If a later change needs millis(),
// delete this function to get the core's version back.
extern "C" void pre_init(void) {
  SysTick->SR   = 0;
  SysTick->CTLR = 0;
  SysTick->CNT  = 0;
  SysTick->CMP  = SystemCoreClock / 1000 - 1;
  SysTick->CTLR = 0xD;  // STE | STCLK (HCLK) | STRE; STIE (bit 1) left off
}

// The startup code registers __libc_fini_array with atexit(), which pulls in
// newlib's exit-handler table (140 B RAM) and __register_exitproc. main() never
// returns, so the handlers can never run; accept and drop the registration.
extern "C" int atexit(void (*)(void)) { return 0; }

void setup() {
  // USB first, before any matrix GPIO setup; doing that ahead of USB_init()
  // stopped the device enumerating.
  USB_init();

  // Matrix pins all go through the vendor driver, not pinMode(): it is what
  // pinMode(INPUT_PULLUP) does underneath, minus the pin-map tables. Like
  // pinMode() it needs the port clock, so enable it first — GPIO_Init does not.
  RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOB, ENABLE);

  // Columns: PA0..PA5, input with pull-up, all in one call.
  GPIO_InitTypeDef cols;
  cols.GPIO_Pin   = COL_MASK;
  cols.GPIO_Speed = GPIO_Speed_50MHz;
  cols.GPIO_Mode  = GPIO_Mode_IPU;
  GPIO_Init(GPIOA, &cols);

  // Rows, all eight.
  //
  // PB10 must not go through pinMode() at all: the variant header also maps it
  // to PIN_SERIAL_TX, and configuring it that way clobbers the USB pin setup —
  // the device then never enumerates. Bisected: every other row is fine, adding
  // PB10 alone kills it.
  //
  // GPIO_Init is also the only safe way to touch CFGHR. That register is
  // write-only on this part: reading it does not return the current
  // configuration, which is why ch32x035_gpio.c keeps a RAM shadow (CFGHR_tmpB)
  // and writes the whole register from that. A `GPIOB->CFGHR = (GPIOB->CFGHR &
  // ~mask) | bits` here silently reconfigures every other pin 8-15 — including
  // PB8 and PB9 — and the matrix goes dead.
  //
  // Without the clock enable above the port stays unclocked, every write is
  // dropped, and no key ever reads (561fb96 broke the board this way).
  //
  // One GPIO_Init for all eight (it walks the pin mask, low and high halves,
  // through the CFGHR shadow). OUTDR is set first so each row comes up
  // already high rather than briefly selected.
  uint16_t rowMask = 0;
  for (uint8_t r = 0; r < NUM_ROWS; r++) rowMask |= ROW_PINS[r];
  GPIOB->BSHR = rowMask;  // idle high, not selected
  GPIO_InitTypeDef rows;
  rows.GPIO_Pin   = rowMask;
  rows.GPIO_Speed = GPIO_Speed_50MHz;
  rows.GPIO_Mode  = GPIO_Mode_Out_PP;
  GPIO_Init(GPIOB, &rows);

  // All matrix/report state is static, so it is already zero-initialised.

  // Recovery hatch: hold A while plugging in to reach the bootloader. Read raw,
  // with no debounce — the key has been held since power-on, so the line is
  // long settled, and a stray sample here only costs a replug.
  bootKeyCheck();
}

#ifdef DEBUG_ROW
// Diagnostic: type a row's raw column bitmask as hex whenever it changes.
//
// Build with -DDEBUG_ROW=5 to trace row 5. Open a text editor, press a key on
// that row, and read what appears: a bit that never appears means the MCU never
// saw the press, which puts the fault at the switch, diode, or trace rather
// than anywhere in this file.
//
// Sends its own reports directly and does not touch keyDown/report, so normal
// typing still works alongside it. Blocking (each USB_write waits for the
// previous transfer), which is fine for a debug build and is why it is
// compiled out by default.
static void debugType(uint8_t usage) {
  KeyReport k;
  memset(&k, 0, sizeof(k));
  k.keys[0] = usage;
  USB_write((const uint8_t*)&k, sizeof(k));
  memset(&k, 0, sizeof(k));
  USB_write((const uint8_t*)&k, sizeof(k));  // release, so the host sees a discrete tap
}

static void debugRow(uint8_t r, uint32_t sampled) {
  static uint32_t lastDebug = 0xFFFFFFFFu;
  if (sampled == lastDebug) return;
  lastDebug = sampled;

  // Row number, then the mask as two hex nibbles, then a space.
  static const uint8_t hex[16] = {
    KC_0, KC_1, KC_2, KC_3, KC_4, KC_5, KC_6, KC_7,
    KC_8, KC_9, KC_A, KC_B, KC_C, KC_D, KC_E, KC_F
  };
  debugType(hex[r & 0xF]);
  debugType(KC_MINS);
  debugType(hex[(sampled >> 4) & 0xF]);
  debugType(hex[sampled & 0xF]);
  debugType(KC_SPC);
}
#endif

// Passes 2-4: resolve the debounced matrix into a HID report and send it.
static void updateReport() {
  // Pass 2: collect held layers. Layer keys are evaluated before anything else
  // so that pressing a layer key and a key under it in the same scan resolves
  // on the new layer.
  uint8_t layerMask = 0;
  // Plain column loops rather than __builtin_ctz: without Zbb that is a
  // libcall per key, and a row has only six columns.
  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    for (uint8_t c = 0; c < NUM_COLS; c++) {
      if (!((keyDown[r] >> c) & 1u)) continue;
      uint8_t k = RESOLVED.k[0][r][c];  // base layer, KC_TRNS -> KC_NO
      if (IS_LAYER(k)) layerMask |= (1 << LAYER_NUM(k));
    }
  }

  // Pass 3: build the HID report.
  // A key keeps the layer it was pressed on (heldLayer) so releasing a layer
  // key mid-press doesn't strand a key down on the host.
  memset(&report, 0, sizeof(report));
  uint8_t slot = 0;

  // Set while walking the matrix if any non-modifier key is down; weak shift
  // ends with the last of them.
  bool anyNormalKeyDown = false;

  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    uint8_t down = keyDown[r];

    // Keys that went down since the last report. Weak shift is decided on the
    // press edge, so only the newest key sets it.
    uint8_t pressedEdge = down & ~prevKeyDown[r];

    for (uint8_t c = 0; c < NUM_COLS; c++) {
      if (!((down >> c) & 1u)) {
        heldLayer[r][c] = 0;  // no longer held: drop the latch
        continue;
      }
      bool isEdge = (pressedEdge >> c) & 1u;

      uint8_t base = RESOLVED.k[0][r][c];  // base layer, KC_TRNS -> KC_NO
      if (IS_LAYER(base)) continue;  // layer keys emit nothing themselves

      // Latch the layer on the press edge, reuse it until released.
      // The BASE bit is always searched, and doubles as the "latched" marker:
      // a latched mask is never 0.
      if (!heldLayer[r][c]) heldLayer[r][c] = layerMask | (1u << BASE);
      uint8_t k = resolveKey(heldLayer[r][c], r, c);

      if (k == KC_NO) continue;
      if (IS_MOD(k)) {
        report.modifiers |= MOD_BIT(k);
      } else {
        anyNormalKeyDown = true;
        // Beyond 6 keys the extras are dropped: the boot-protocol 6KRO
        // limit. ponytail: fine for typing; needs a second endpoint to exceed.
        if (slot < 6) {
          if (isEdge) weakShift = IS_SHIFTED(k);
          if (IS_SHIFTED(k)) k &= 0x7F;
          report.keys[slot++] = k;
        }
      }
    }

    prevKeyDown[r] = keyDown[r];
  }

  if (!anyNormalKeyDown) weakShift = false;
  if (weakShift) report.modifiers |= MOD_BIT(KC_LSFT);

  // Pass 4: send only when something actually changed. USB_write waits for the
  // previous report to go out, so an unconditional send would cap the scan
  // rate at the 1ms polling interval for no benefit.
  //
  // USB_write returns 0 when the host has not configured the device, and the
  // report is then not sent. Keep it pending so loop() retries; lastReport only
  // advances on a real send. Rebuilding is idempotent when keyDown has not
  // changed: prevKeyDown already equals keyDown (no press edges, so weakShift
  // keeps its value), heldLayer is already latched, so the same report results.
  if (memcmp(&report, &lastReport, sizeof(report)) != 0) {
    if (USB_write((const uint8_t*)&report, sizeof(report)) != 0) {
      lastReport = report;
      reportPending = false;
    } else {
      reportPending = true;
    }
  } else {
    reportPending = false;
  }
}

void loop() {
  bool changed = false;

  // Pass 1: scan the whole matrix and update the debounced state.
  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    GPIOB->BCR = ROW_PINS[r];   // drive this row LOW (select)
    settleDelay();

    // Sample all six columns in one read. A pressed key pulls its column LOW,
    // so invert: a 1 in `sampled` means pressed.
    uint32_t sampled = ~GPIOA->INDR & COL_MASK;
    GPIOB->BSHR = ROW_PINS[r];  // release the row (deselect)

    // Wait for the released row to actually rise before selecting the next one.
    // The column recovers only through its pull-up. Without this the previous
    // row's pressed key still holds its column low during the next row's
    // sample, and one held key reads as its whole column.
    settleDelay();

#ifdef DEBUG_ROW
    // Type the raw column bits for one row whenever they change, so a press
    // that never reaches the host can still be seen at the pin. Prints e.g.
    // "5:02 " for column 1 down on row 5. Undebounced and deliberately before
    // any keymap lookup: this reports what the MCU read, nothing further.
    if (r == DEBUG_ROW) debugRow(r, sampled);
#endif

    // Count consecutive scans that disagree with the committed state. A reading
    // only takes effect once it has held for DEBOUNCE_SCANS in a row; a single
    // agreeing sample resets the counter and changes nothing. Counting against
    // the committed state, not the last sample, matters: counting "stable since
    // the last flip" let one noise sample rearm the count, so a marginal line
    // never reached the threshold and the key stuck down or never registered.
    uint8_t diff = (uint8_t)sampled ^ keyDown[r];
    if (!(diff | counting[r])) continue;
    counting[r] = diff;  // counters on agreeing columns are reset below
    for (uint8_t c = 0; c < NUM_COLS; c++) {
      if (!((diff >> c) & 1u)) {
        stableCount[r][c] = 0;      // agrees with committed state
      } else if (++stableCount[r][c] >= DEBOUNCE_SCANS) {
        stableCount[r][c] = 0;
        counting[r] &= (uint8_t)~(1u << c);
        keyDown[r] ^= (1u << c);
        changed = true;
      }
    }
  }

  // The report is a pure function of keyDown plus the weak-shift state, and
  // that state only moves on a keyDown change — so an unchanged matrix, which
  // is nearly every scan, skips report building entirely.
  if (changed || reportPending) updateReport();

  // Pace the scan, so DEBOUNCE_SCANS is a fixed time. This busy-wait saves no
  // current — the core spins either way; WFI + a timer IRQ would be needed for
  // that, and isn't worth it on a USB-powered board.
  //
  // Elapsed ticks are taken modulo the 1ms reload, so a scan longer than 1ms
  // (only possible when a report waits on the host) can wait up to one extra
  // interval. Harmless, and cheaper than tracking milliseconds too.
  const uint32_t period = (uint32_t)SysTick->CMP + 1;
  const uint32_t interval = SystemCoreClock / 1000000 * SCAN_INTERVAL_US;
  for (;;) {
    int32_t elapsed = (int32_t)((uint32_t)SysTick->CNT - lastScanTick);
    if (elapsed < 0) elapsed += period;
    if ((uint32_t)elapsed >= interval) break;
  }
  lastScanTick = (uint32_t)SysTick->CNT;
}
