# Motor Test — Multi-Protocol ESC Bench (PWM, DShot150, DShot300)

An Arduino Mega 2560 bench for driving and monitoring brushless motors through commercial Electronic Speed Controllers (ESCs). A potentiometer is the throttle input, a Nokia 5110 LCD shows live telemetry, and every loop iteration is streamed over serial as CSV for offline analysis in Python.

The bench supports three ESC control protocols — **analog PWM**, **DShot150** and **DShot300** — each in **unidirectional** and **bidirectional** mode, and keeps a layered safety architecture that prevents unintended motor motion.

> [!CAUTION]
> Always run tests **without a propeller**.

---

## Table of Contents

- [Overview](#overview)
- [Hardware Requirements](#hardware-requirements)
- [Pin Mapping](#pin-mapping)
- [Dependencies and Libraries](#dependencies-and-libraries)
- [Project Structure](#project-structure)
- [Firmware Architecture](#firmware-architecture)
  - [ESC Output Layer (`saida_esc`)](#esc-output-layer-saida_esc)
  - [Menus](#menus)
  - [DShot Tools](#dshot-tools)
  - [Arming Sequence](#arming-sequence)
  - [Safety Layer](#safety-layer)
  - [Control Loop](#control-loop)
- [Protocols](#protocols)
  - [Analog PWM](#analog-pwm)
  - [DShot150 and DShot300](#dshot150-and-dshot300)
- [Signal Mapping](#signal-mapping)
- [Display States](#display-states)
- [Serial Output](#serial-output)
- [Data Acquisition and Analysis](#data-acquisition-and-analysis)
- [Oscilloscope Verification](#oscilloscope-verification)
- [Test Procedure](#test-procedure)
- [Known Limitations](#known-limitations)

---

## Overview

The firmware is a bench-test environment for ESCs. Instead of an RC transmitter, an analog potentiometer sets the throttle. The firmware converts the potentiometer position into the selected protocol's command (a pulse width in microseconds for PWM, or an 11-bit throttle value for DShot) and generates the signal directly with the ATmega2560 hardware timers.

| Protocol | Signal | Update rate | Command range |
|---|---|---|---|
| **PWM** | Pulse of 1000–2000 µs | 50 Hz (20 ms period) | Uni: 1000–1900 µs · Bi: 1000–2000 µs (1500 µs = neutral) |
| **DShot150** | 16-bit digital frame, 150 kbit/s | 1 kHz (1 frame per ms) | Uni: 0, 49–1847 · Bi (3D): 0, 48–1047, 1048–2047 |
| **DShot300** | 16-bit digital frame, 300 kbit/s | 1 kHz (1 frame per ms) | Same as DShot150 |

| Direction mode | Meaning |
|---|---|
| **Unidirectional (Uni)** | Throttle goes from stop to maximum in one rotation direction. |
| **Bidirectional (Bi)** | Neutral (stop) at the potentiometer center; one direction below it, the other above it. For DShot, the ESC must be in **3D mode** (see [DShot Tools](#dshot-tools)). |

---

## Hardware Requirements

| Component | Description |
|---|---|
| Arduino Mega 2560 (16 MHz) | Main microcontroller. The ESC output depends on Mega-specific timers (Timer3, Timer4) and pin 8 = OC4C. |
| Nokia 5110 LCD (PCD8544) | 84×48 pixel monochrome display |
| ESC | Unidirectional or bidirectional; DShot tests require a DShot-capable ESC (e.g., BLHeli_S / BLHeli_32 / Bluejay / AM32 firmware) |
| Brushless DC motor | Compatible with the chosen ESC |
| 10 kΩ potentiometer | Analog throttle input |
| 2× momentary push buttons | Menu navigation/confirmation and system reset |
| Oscilloscope (optional) | Signal verification on pin 8 (≥ 50 MSa/s recommended for DShot) |

> [!NOTE]
> The firmware does **not** run on an Arduino Uno/Nano: those boards have no Timer3/Timer4, no OC4C output, and no pins 22/23.

---

## Pin Mapping

| Pin | Role | Mode |
|---|---|---|
| `A0` | Potentiometer (throttle) | `INPUT` (analog) |
| `8` | ESC signal — **OC4C (Timer4 output compare C)** | `OUTPUT`, driven by hardware in `saida_esc.cpp` |
| `9` | Nokia 5110 — RST | `OUTPUT` |
| `10` | Nokia 5110 — CE (chip enable) | `OUTPUT` |
| `11` | Nokia 5110 — DC (data/command) | `OUTPUT` |
| `12` | Nokia 5110 — DIN (data in) | `OUTPUT` |
| `13` | Nokia 5110 — CLK (clock) | `OUTPUT` |
| `22` | Menu button (short press = next option, hold 1 s = confirm) | `INPUT_PULLUP` |
| `23` | Reset button (sends the stop command and returns to the menus) | `INPUT_PULLUP` |

---

## Dependencies and Libraries

### Firmware

| Library | Source | Purpose |
|---|---|---|
| `SPI.h` | Arduino built-in | Included for the display driver. |
| `Adafruit_GFX.h` | Arduino Library Manager: `Adafruit GFX Library` | Hardware-agnostic graphics primitives (text, rectangles, progress bar). |
| `Adafruit_PCD8544.h` | Arduino Library Manager: `Adafruit PCD8544 Nokia 5110 LCD library` | PCD8544 driver. The display is constructed with five pins, so the driver uses software SPI on pins 9–13. |
| `util/atomic.h` | AVR-libc (bundled with the Arduino AVR core) | `ATOMIC_BLOCK` for interrupt-safe updates of multi-byte variables shared with the ISR. |
| `saida_esc.h` / `saida_esc.cpp` | This project | ESC output layer: PWM and DShot generation using Timer4 and Timer3. |

> [!IMPORTANT]
> The `Servo` library is **no longer used**. It can only generate 50 Hz PWM, while DShot needs pulses of 1.25–5 µs with tens-of-nanoseconds accuracy. Including `Servo` in this sketch would also conflict with Timer3/Timer4, which `saida_esc` uses.

### Python

```
pyserial
pandas
numpy
matplotlib
```

Install with:

```bash
pip install pyserial pandas numpy matplotlib --break-system-packages
```

---

## Project Structure

```
motor_test/
├── Motor_test/
│   ├── Motor_test.ino      # Firmware: menus, safety layer, control loop, display, CSV output
│   ├── saida_esc.h         # ESC output layer – public interface
│   ├── saida_esc.cpp       # ESC output layer – Timer4/Timer3 PWM and DShot implementation
│   ├── aquisicao.py        # Serial acquisition (one CSV per session)
│   ├── analise.py          # Plot generation, R² and PWM × DShot comparison
│   └── data -> ../data     # Symlink, so the Python scripts also run from inside Motor_test/
├── data/
│   ├── raw/                # Auto-generated CSVs and plots (gitignored)
│   └── samples/            # Curated CSVs and PNGs for publication
├── README.md
└── .gitignore
```

To flash: open `Motor_test/Motor_test.ino` in the Arduino IDE (`saida_esc.h/.cpp` appear as tabs, since they are in the same folder), select **Arduino Mega 2560**, and upload.

---

## Firmware Architecture

### ESC Output Layer (`saida_esc`)

Everything that touches pin 8 lives in `saida_esc.cpp`. The rest of the firmware only calls this interface:

| Function | Description |
|---|---|
| `saidaIniciar(protocol, bidirectional)` | Configures the timers for the protocol and immediately outputs that protocol's stop command. |
| `saidaParar()` | Stops Timer3/Timer4 and drives pin 8 LOW (the ESC sees "no signal"). |
| `saidaEscreverParado()` | Outputs the stop command of the active protocol: PWM Uni = 1000 µs, PWM Bi = 1500 µs, DShot = 0. |
| `saidaEscreverPWM(us)` | Sets the PWM pulse width (constrained to 1000–2000 µs). |
| `saidaEscreverDShot(value)` | Sets the DShot throttle value (0–2047) sent in every frame. |
| `saidaComandoDShot(cmd, repeats)` | Sends a DShot special command (1–47) `repeats` times (one per ms), blocking until done. |
| `saidaQuadroDShot()` | Returns the 16-bit frame currently being transmitted. |
| `dshotMontarQuadro(value, telemetry)` | Builds a DShot frame (value, telemetry bit and CRC). |

**Timer usage (16 MHz clock):**

| Timer | PWM mode | DShot mode |
|---|---|---|
| **Timer4** (16-bit, output OC4C = pin 8) | Mode 14 (Fast PWM, TOP = `ICR4`), prescaler 8 → 1 tick = 0.5 µs. `ICR4 = 39999` → 20 ms period (50 Hz). Pulse width = `OCR4C + 1` ticks. | Mode 14, no prescaler → 1 tick = 62.5 ns. **One timer period = one DShot bit.** `OCR4C` selects the high time of each bit. |
| **Timer3** | Off | CTC mode, prescaler 64, `OCR3A = 249` → 1 kHz interrupt; each interrupt transmits one frame. |

**How a DShot frame is transmitted** (`enviarQuadro()`, called from the Timer3 compare-A ISR):

1. Timer4 runs continuously with a period of one bit. Between frames the OC4C output is **disconnected** from the pin (`COM4C1 = 0`), so pin 8 stays LOW.
2. The ISR synchronizes with the start of a timer period, waits for the compare match (the internal output latch is LOW), and then connects OC4C to pin 8.
3. In Fast PWM the pin goes HIGH at the start of each period and LOW when the counter reaches `OCR4C`, so each period becomes one bit.
4. `OCR4C` is double-buffered: the value written during bit *k* takes effect at bit *k+1*. The CPU therefore stays one bit ahead and only needs to deliver the next value within one bit period. **The edges are produced by hardware**, free of software jitter.
5. After the falling edge of bit 15, OC4C is disconnected again before the next period begins.

`limparLatchOC4C()` forces the OC4C output latch LOW (via `FOC4C`) before the timer is started, so the first period never begins with a spurious HIGH level.

### Menus

All menus use the same generic routine (`menuEscolher()`) with the button on pin 22:

| Interaction | Duration | Action |
|---|---|---|
| Short press | < 800 ms | Next option (wraps around) |
| Long press | ≥ 1000 ms | Confirm. A progress bar fills the bottom of the screen during the hold. |

Each menu waits for the button to be released before it starts, so a long press that confirms one menu cannot also confirm the next. Pin 8 is held LOW (`saidaParar()`) while the menus are shown.

Menu sequence:

```mermaid
flowchart TD
    A["Splash screen (2 s)"] --> B["Protocolo: PWM / DShot150 / DShot300"]
    B -->|PWM| D["Escolha o ESC: Uni-dir / Bi-dir"]
    B -->|DShot| C["DShot: Controlar / Bipe no ESC / Ativar 3D / Desativar 3D"]
    C -->|Controlar| D
    C -->|"Bipe / Ativar 3D / Desativar 3D"| T["Run DShot tool (motor does not spin)"]
    T --> B
    D --> E["Output starts with the stop command (2 s)"]
    E --> F["Control loop"]
```

> [!IMPORTANT]
> ESCs detect the protocol at power-up. **After changing the protocol, power-cycle the ESC battery.** The firmware reminds the operator with the screen "Trocou o prot.? Religue o ESC".

### DShot Tools

Available in the DShot sub-menu. None of them spin the motor:

| Tool | DShot command(s) | Sequence |
|---|---|---|
| **Bipe no ESC** (beacon) | `1` (beacon 1), 3× | Confirms digital communication without spinning the motor: the ESC beeps 3 times. |
| **Ativar 3D** | `10` (3D mode on) ×10, then `12` (save settings) ×10 | Required before using **Bi-dir** with DShot. |
| **Desativar 3D** | `9` (3D mode off) ×10, then `12` (save settings) ×10 | Restores normal (unidirectional) mode. |

Each tool first sends frames with value 0 for 3 s so the ESC arms, then sends the commands with the telemetry bit set (as the DShot specification requires for commands), stops the output, and asks the operator to power-cycle the ESC.

### Arming Sequence

After the direction menu, `saidaIniciar()` starts the signal already carrying the stop command of the selected protocol:

| Protocol | Uni | Bi |
|---|---|---|
| PWM | 1000 µs | 1500 µs |
| DShot150 / DShot300 | 0 | 0 |

Most commercial ESCs need to receive this stop/neutral signal for a while after power-up before they accept throttle commands. The firmware holds it for 2 s before entering the control loop.

### Safety Layer

**1. Potentiometer disconnection detection**

At the end of each `loop()` iteration, the ADC reading (`leituraAtual`) is stored as `leituraInicial`. If the next reading differs by 512 or more (half the 0–1023 range), the system latches into `LOCKED`. This catches sudden, physically implausible jumps typical of a disconnected or broken analog input.

```
|leituraAtual - leituraInicial| ≥ 512  →  LOCKED
```

While locked, the firmware outputs the **stop command of the active protocol** (1000 µs for PWM Uni, 1500 µs for PWM Bi, 0 for DShot) and shows an error screen.

> [!NOTE]
> The previous (PWM-only) firmware sent 1000 µs in `LOCKED` regardless of mode. For a bidirectional ESC, 1000 µs means **maximum reverse**. This has been fixed: the lock now always sends the protocol- and mode-specific stop command.

**2. Arming requirement**

The motor ignores the potentiometer until `motorArmado` is set. This happens only when the ADC reading drops below 50 (throttle near 0 %, potentiometer turned fully left), so the operator must physically zero the throttle first. This prevents the motor from starting at an arbitrary throttle at boot or after a reset.

**3. Bidirectional neutral lock**

In Bi mode, an extra flag (`sinalLiberado`) requires the potentiometer to pass through the center (ADC within ±30 of 512) before free control is granted. Until then, the firmware outputs the stop command (1500 µs for PWM, 0 for DShot) and reports `WAITING_NEUTRAL`. Arming requires ADC < 50, which in Bi mode corresponds to near-maximum reverse, so this lock prevents the motor from starting in reverse right after arming.

### Control Loop

```
1. Read the potentiometer (ADC 0–1023)
2. Reset button pressed? → send stop, call setup() (back to the menus)
3. Check the disconnection delta → latch LOCKED if exceeded
4. Send the CSV header once per session
5. If LOCKED:
     - Output the stop command, show the error screen, report LOCKED
6. Otherwise:
     a. ADC < 50 → armed
     b. If armed:
          - Compute throttle % (Uni: 0..100, Bi: -100..100)
          - Bi and neutral not yet reached → output stop, report WAITING_NEUTRAL
          - Otherwise → compute the protocol command (calcularSinal),
            write it to the output layer, update the display, report ARMED
     c. If not armed:
          - Output stop, show the arming prompt, report DISARMED
7. Store the current ADC reading as reference for the next iteration
8. Delay 10 ms
```

The control loop only updates the **command** (`OCR4C` for PWM, `quadroAtual` for DShot). The waveform itself runs independently in hardware at 50 Hz (PWM) or 1 kHz (DShot).

---

## Protocols

### Analog PWM

The standard hobby RC protocol: the ESC measures only the **duration** of each pulse and maps it to a motor command through its own firmware.

```
1000 µs ←————————————— 1500 µs ————————————→ 2000 µs
   |                       |                       |
minimum                  center                 maximum
```

The physical meaning depends on the ESC type: 1000 µs is "stopped" on a unidirectional ESC and "maximum reverse" on a bidirectional one. The signal is identical; only the ESC firmware's interpretation differs.

On this bench, PWM is generated by Timer4 at **50 Hz**, the same rate as the `Servo` library used previously, with a timer resolution of **0.5 µs**. The pulse width written to the hardware is constrained to 1000–2000 µs.

### DShot150 and DShot300

DShot is a digital protocol. Each frame has 16 bits, sent MSB first:

```
[ 11-bit value ][ 1 telemetry bit ][ 4-bit CRC ]
```

- **Value** 0 = stop (disarmed), 1–47 = special commands, 48–2047 = throttle.
- **Telemetry bit** = 0 for throttle frames on this bench; 1 for special commands.
- **CRC** = `(v ^ (v >> 4) ^ (v >> 8)) & 0x0F`, where `v = (value << 1) | telemetry`.

Each bit has a fixed period; a **"1"** is HIGH for 75 % of the period and a **"0"** for 37.5 %. Because one Timer4 tick is 62.5 ns, the times are rounded to whole ticks:

| | Spec bit period | Implemented bit period | T1H ("1") | T0H ("0") | Frame length (16 bits) |
|---|---|---|---|---|---|
| **DShot150** | 6.667 µs | 107 ticks = **6.6875 µs** (+0.31 %) | 80 ticks = 5.00 µs | 40 ticks = 2.50 µs | 107 µs |
| **DShot300** | 3.333 µs | 53 ticks = **3.3125 µs** (−0.63 %) | 40 ticks = 2.50 µs | 20 ticks = 1.25 µs | 53 µs |

T1H and T0H match the specification exactly. Only the bit period is slightly quantized, well within the tolerance of DShot receivers, which decode bits by the ratio of HIGH time to bit period. Frames are repeated every **1 ms (1 kHz)**.

Example (potentiometer at mid-travel, ADC 511, Uni): value 946 → `v = 946 << 1 = 0x764`, CRC = `0x4 ^ 0x6 ^ 0x7 = 0x5` → frame **`0x7645`**.

Reference: Betaflight DShot documentation — https://betaflight.com/docs/development/API/Dshot ; ATmega640/1280/2560 datasheet, chapter 17 "16-bit Timer/Counter".

---

## Signal Mapping

The potentiometer reading is converted by integer linear interpolation (`map()`):

| Protocol / mode | ADC → command | Stop | Resolution |
|---|---|---|---|
| **PWM Uni** | 0–1023 → 1000–1900 µs | 1000 µs | ~0.88 µs per ADC step |
| **PWM Bi** | 0–1023 → 1000–2000 µs | 1500 µs | ~0.98 µs per ADC step |
| **DShot Uni** | 0 → 0; 1–1023 → 49–1847 (`48 + map(adc, 0, 1023, 0, 1799)`) | 0 | ~1.76 DShot steps per ADC step |
| **DShot Bi (3D)** | center ±30 → 0; below center → 48–1047; above center → 1048–2047 | 0 | ~2.08 DShot steps per ADC step |

The throttle percentage shown on the display and logged in `throttle_pct` is protocol-independent: `map(adc, 0, 1023, 0, 100)` in Uni and `map(adc, 0, 1023, -100, 100)` in Bi.

### 90 % throttle cap (Uni)

In Uni mode, both protocols are intentionally capped at **90 % of the full range** as a bench safety margin:

- PWM: maximum 1900 µs = 900 of the 1000 µs range.
- DShot: maximum 1847 = 48 + 1799 ≈ 90 % of the 1999-step throttle range (48–2047).

Besides limiting the maximum power, the cap gives finer control: each 1 % of potentiometer travel corresponds to ~9 µs of PWM. Bi mode uses the full range in both protocols to keep the two directions symmetric.

### Bidirectional details

**PWM Bi** — symmetric around 1500 µs:

```
1000 µs → -100 % (maximum reverse)   distance from neutral: 500 µs
1500 µs →    0 % (neutral / stopped) distance from neutral:   0 µs
2000 µs → +100 % (maximum forward)   distance from neutral: 500 µs
```

Each 1 % of potentiometer travel corresponds to ~5 µs, so Bi control is more sensitive per unit of potentiometer movement than Uni. A reading of −100 % producing 1000 µs (a lower number for higher reverse power) is not a design flaw: it is the RC PWM convention, kept on the display and in the CSV for traceability between the raw signal and the ESC behavior.

**DShot Bi (3D mode)** — DShot has no negative values, so the ESC in 3D mode splits the throttle range into two halves. In each half, the lowest value is the slowest speed:

```
ADC 0 ............ 482 | 483 ... 541 | 542 ............ 1023
DShot 1047 ......... 48 |      0      | 1048 ............ 2047
(one direction, faster ←)   (stop)     (→ faster, other direction)
```

Unlike PWM Bi, which is linear across the whole travel once released, **DShot Bi keeps a ±30 ADC dead zone around the center** that outputs 0 (stop). This is needed because neither half of the 3D range contains a "zero speed" value.

---

## Display States

| State | Trigger | Content |
|---|---|---|
| **Splash** | Boot / reset | `MOTOR TEST` / `ESC Bench` (2 s) |
| **Protocol menu** | `setup()` | `Protocolo:` PWM / DShot150 / DShot300, with progress bar |
| **DShot menu** | DShot selected | `DShot:` Controlar / Bipe no ESC / Ativar 3D / Desativar 3D |
| **DShot tool screens** | Tool running | `Ligue o ESC` → `Bipe no ESC 1/3…` or `Ativar/Desativar 3D` → `Pronto. Desligue e religue o ESC` |
| **Direction menu** | After protocol | `Escolha o ESC:` Uni-dir / Bi-dir |
| **Signal ready** | After the menus (2 s) | Protocol, direction, `Sinal ativo.`, `Trocou o prot.? Religue o ESC` |
| **Arming prompt** | Not armed | Instructions to turn the potentiometer to the minimum |
| **Neutral lock warning** | Bi, center not reached | `Bi-dir: va ao centro (0%)`, current %, stop command |
| **Telemetry** | `ARMED` | Protocol + direction, `Pot: %`, `PWM: xxxxus` or `DShot: value`, `Quadro: hex` (DShot only), `ADC: raw` |
| **Error** | `LOCKED` | `!! ERRO !!` / `Pot desconectado` / `Pressione reset` |

---

## Serial Output

The firmware sends CSV at **115200 baud**. A header is sent once per session (after the menus or after a reset), followed by one line per loop iteration.

### CSV Format

```
timestamp_ms,pwm_us,adc_raw,throttle_pct,esc_type,system_state,protocol,dshot_value,dshot_frame
```

| Field | Description | Example |
|---|---|---|
| `timestamp_ms` | Time since boot (`millis()`) | `8040` |
| `pwm_us` | PWM pulse width in µs. **Empty in DShot sessions.** | `1449` |
| `adc_raw` | Raw potentiometer ADC reading (0–1023) | `511` |
| `throttle_pct` | Throttle percentage (Uni 0–100, Bi −100–100) | `49` |
| `esc_type` | Direction mode | `UNI` / `BI` |
| `system_state` | Safety state | `ARMED`, `DISARMED`, `WAITING_NEUTRAL`, `LOCKED` |
| `protocol` | Active protocol | `PWM`, `DShot150`, `DShot300` |
| `dshot_value` | DShot value 0–2047. **Empty in PWM sessions.** | `946` |
| `dshot_frame` | 16-bit DShot frame in hex. **Empty in PWM sessions.** | `0x7645` |

### Example Output

```
timestamp_ms,pwm_us,adc_raw,throttle_pct,esc_type,system_state,protocol,dshot_value,dshot_frame
8040,1000,0,0,UNI,ARMED,PWM,,
8119,1449,511,49,UNI,ARMED,PWM,,
```

```
timestamp_ms,pwm_us,adc_raw,throttle_pct,esc_type,system_state,protocol,dshot_value,dshot_frame
9120,,0,0,UNI,ARMED,DShot300,0,0x0000
9199,,511,49,UNI,ARMED,DShot300,946,0x7645
```

> [!NOTE]
> **Command log vs. signal.** The CSV records the **command** computed in each loop iteration, not the electrical signal. Software-SPI display refresh and serial printing make each iteration take about 80 ms (≈ 12.5 lines/s in the recorded PWM `ARMED` samples), while the hardware keeps transmitting the latest command at 50 Hz (PWM) or 1 kHz (DShot). The electrical signal is verified separately with an oscilloscope (see [Oscilloscope Verification](#oscilloscope-verification)).

CSVs recorded with the previous PWM-only firmware have only the first six columns. `analise.py` still reads them and treats them as PWM.

---

## Data Acquisition and Analysis

### Acquisition — `aquisicao.py`

1. Flash the firmware and **close the Arduino IDE Serial Monitor**. The port can only be opened by one program at a time.
2. Set `PORTA` at the top of the script (Linux `/dev/ttyUSB0` or `/dev/ttyACM0`; Windows `COM3`, `COM4`…).
3. Run, from the repository root or from `Motor_test/`:

```bash
python3 Motor_test/aquisicao.py
```

- Each CSV header received from the Arduino starts a **new file** `data/raw/teste_YYYY-MM-DD_HH-MM-SS.csv`. Every session (protocol + direction, after the menus or after a reset) therefore goes to its own CSV, with no repeated headers in the middle of a file.
- Lines received before the first header (while the Arduino is in the menus) are ignored.
- Each line is echoed to the terminal. `Ctrl+C` closes the current file and the serial port cleanly.

### Analysis — `analise.py`

```bash
python3 Motor_test/analise.py
```

The script reads files from `data/raw/`. To re-analyze a curated sample, copy it from `data/samples/` to `data/raw/` first. Only `ARMED` rows are used, and time is shifted to start at t = 0.

**Mode 1 — Individual plot.** Asks for a CSV name and a label. Generates a three-panel plot vs. time:

1. Native command: `PWM (us)` or `DShot value (0-2047)`, with R² in the legend;
2. Throttle (%);
3. ADC raw.

The plot is saved next to the CSV as a PNG.

**Mode 2 — Comparison.** Asks for two CSVs and two labels. Both datasets are aligned at t = 0 and clipped to the shorter duration.

- **Same protocol** (e.g., PWM Uni × PWM Bi): the first panel shows the native command.
- **Different protocols** (e.g., PWM × DShot300): the first panel shows both as **Command (% of range)** using `command_pct()`.

The output is saved as `data/raw/comparison_<file1>_vs_<file2>.png`.

**Normalization `command_pct()`** — puts every protocol on the same scale:

| Protocol / mode | Formula | Result at firmware limits |
|---|---|---|
| PWM Uni | `(us − 1000) / 1000 × 100` | 1900 µs → 90 % |
| PWM Bi | `(us − 1500) / 500 × 100` | 1000/2000 µs → −100/+100 % |
| DShot Uni | `0 → 0`; `(v − 48) / 1999 × 100` | 1847 → 90 % |
| DShot Bi (3D) | `0 → 0`; `v ≥ 1048: (v − 1048) / 999 × 100`; `48–1047: −(v − 48) / 999 × 100` | 2047 → +100 %, 1047 → −100 % |

**R² metric.** R² is the squared Pearson correlation between `adc_raw` and `command_pct` over the whole `ARMED` segment (computed before the time clipping in mode 2). It is printed with 5 decimal places for use in the paper text and shown with 3 in the legend.

> [!IMPORTANT]
> R² measures how linear the firmware's ADC → command **mapping** is. It does not measure how steady the manual actuation was, nor the motor response. Because the command is a deterministic function of the ADC, R² is expected to be ≈ 1. Deviations come only from integer rounding in `map()` and, in DShot, from the stop value 0 inside the Bi dead zone and at ADC = 0 in Uni.

### Standardized Test Protocols

| Test | Description | Applicable modes |
|---|---|---|
| **Manual ramp** | Rotate the potentiometer gradually from 0 % to 100 % (or −100 % to +100 %) over ~5–10 s | Uni, Bi |
| **Step (positive)** | Hold at stop/neutral for ~3 s, then turn abruptly to maximum forward | Uni, Bi |
| **Step (negative)** | Hold at neutral for ~3 s, then turn abruptly to maximum reverse | Bi only |

Repeat each test for PWM, DShot150 and DShot300 to compare protocols. Copy the most representative CSVs and PNGs from `data/raw/` to `data/samples/` for publication.

---

## Oscilloscope Verification

The electrical signal on pin 8 is verified with an oscilloscope, and a screenshot or photo of the waveform is recorded as evidence.

**Setup:** probe tip on pin 8, ground clip on GND, probe at ×10.

| Protocol | Time base | Trigger | Notes |
|---|---|---|---|
| PWM | 500 µs/div (pulse) or 5 ms/div (period) | Rising edge | — |
| DShot300 | 10 µs/div | Rising edge, **Single** | ≥ 50 MSa/s |
| DShot150 | 20 µs/div | Rising edge, **Single** | ≥ 50 MSa/s |

**Expected waveform with the potentiometer at mid-travel (ADC 511, Uni):**

| Protocol | Display | Expected on the oscilloscope |
|---|---|---|
| PWM | `PWM: 1449us` | ~1449 µs HIGH pulse every 20 ms (50 Hz) |
| DShot150 | `DShot: 946` / `Quadro: 7645` | bit 6.69 µs; "1" = 5.0 µs HIGH; "0" = 2.5 µs HIGH; frame ≈ 107 µs; one frame per 1 ms |
| DShot300 | `DShot: 946` / `Quadro: 7645` | bit 3.31 µs; "1" = 2.5 µs HIGH; "0" = 1.25 µs HIGH; frame ≈ 53 µs; one frame per 1 ms |

The frame `0x7645` = `0111 0110 0100 0101`, which reads as value `01110110010` = 946, telemetry `0`, CRC `0101`. Reading the 16 bits from the captured waveform (long HIGH = 1, short HIGH = 0) and comparing them with the `Quadro:` field on the display validates the frame encoding end to end.

---

## Test Procedure

Recommended validation order after flashing:

1. **PWM Uni** — potentiometer to zero (arms), then increase. Behavior must match the previous PWM-only version.
2. **DShot300 → Bipe no ESC** — the ESC must beep 3 times. This confirms digital communication without spinning the motor.
3. **DShot300 Uni** — potentiometer to zero, then increase. The display shows `DShot:` (value) and `Quadro:` (hex).
4. **DShot150 Uni** — same as step 3.
5. **DShot Bi** — first run **Ativar 3D** and power-cycle the ESC. Then choose Bi-dir: potentiometer at center = stopped, below = one direction, above = the other.
6. **PWM Bi** — requires a bidirectional PWM ESC (or an ESC configured for bidirectional PWM).

Remember to **power-cycle the ESC whenever the protocol changes**, and to run **Desativar 3D** before going back to DShot Uni on an ESC that was put in 3D mode.

---

## Known Limitations

- **`setup()` called from `loop()`.** The reset button calls `setup()` directly instead of performing a hardware reset. Now that the output is generated by `saida_esc`, `setup()` starts with `saidaParar()` and `saidaIniciar()` fully reconfigures Timer3/Timer4, so the timer state is consistent. Global state outside these modules is still not reinitialized as it would be on a true reset (watchdog or the `RESET` pin).
- **`LOCKED` is irreversible** without pressing reset. This is intentional as a safety measure.
- **No EEPROM persistence.** Protocol and direction must be selected again after every power cycle. The last selection is preserved only across the reset button.
- **ESC protocol detection at power-up.** ESCs latch the protocol at boot, so changing the protocol in the menu requires power-cycling the ESC.
- **DShot Bi depends on ESC configuration.** The ESC must be put in 3D mode (DShot command 10 + save). An ESC left in 3D mode will misinterpret DShot Uni commands until 3D is disabled.
- **Blocking DShot ISR.** Each frame is transmitted inside the Timer3 ISR, with interrupts disabled for the frame plus the synchronization periods, about 17–18 bit periods (≈ 112–119 µs for DShot150, ≈ 55–59 µs for DShot300, every 1 ms; roughly 12 % and 6 % of CPU time). This keeps the bit timing exact, but delays other interrupts (`millis()`, serial) by up to that amount. Nothing is lost at 115200 baud, but timestamps carry this small jitter.
- **Timers 3 and 4 are reserved.** `analogWrite()` on pins 2, 3, 5 (Timer3) and 6, 7, 8 (Timer4) and the `Servo` library cannot be used together with this firmware.
- **No DShot telemetry readback.** Throttle frames are sent with the telemetry bit = 0, and bidirectional DShot (eRPM feedback) is not implemented.
- **Bit-period quantization.** With a 16 MHz clock, DShot bit periods are 6.6875 µs (+0.31 %) and 3.3125 µs (−0.63 %) instead of the nominal 6.667/3.333 µs. T1H/T0H are exact.
- **Logging rate.** The CSV is written once per loop iteration (≈ 80 ms, limited by the software-SPI display and serial output). It characterizes the command sequence, not fast transients of the signal, which are verified with the oscilloscope.
- **Bidirectional neutral dead zone.** The neutral lock requires the ADC to be within ±30 of 512 before control is released, and in DShot Bi the same ±30 band keeps outputting 0 after release. Tests that start near neutral may show small plateaus or oscillations at the beginning; account for this when interpreting Bi results.
- **Open-loop architecture.** The bench generates and records command signals but has no feedback from the motor or ESC (no RPM, current or thrust sensing). It characterizes the command behavior of the system, not the mechanical response.
- **Single serial port.** The acquisition script and the Arduino IDE Serial Monitor cannot use the port simultaneously.
