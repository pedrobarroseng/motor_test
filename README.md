# Motor Test — Open-Source Multi-Protocol ESC Actuation & Characterization Bench

An affordable, open-source embedded test bench based on the **Arduino Mega 2560 (ATmega2560)** for actuating, calibrating, and characterizing brushless Electronic Speed Controllers (ESCs) under **PWM (50 Hz)**, **DShot150**, and **DShot300** protocols in both **unidirectional** and **bidirectional** modes.

The platform combines hardware-timer signal generation (`Timer4`/`Timer3`), a Nokia 5110 LCD operator interface, a layered firmware safety architecture (including software fault injection and a serial watchdog), automated software trajectories (`SET PCT`, `STEP`, `RAMP`, and standalone `Patamares`), and a Python acquisition/analysis pipeline (`115200 baud` CSV telemetry).

---

## Table of Contents

- [Key Features](#key-features)
- [Hardware Requirements](#hardware-requirements)
- [Pin Mapping](#pin-mapping)
- [Dependencies](#dependencies)
- [System Architecture](#system-architecture)
  - [Hardware Signal Generation (`saida_esc`)](#hardware-signal-generation-saida_esc)
  - [Menu Navigation & Guided PWM Calibration](#menu-navigation--guided-pwm-calibration)
  - [Layered Safety Architecture](#layered-safety-architecture)
  - [Control Loops & Effective Rates](#control-loops--effective-rates)
- [Signal Mapping](#signal-mapping)
- [Serial Protocol (Telemetry & Commands)](#serial-protocol-telemetry--commands)
- [Python Pipeline & Usage](#python-pipeline--usage)
- [Repository Structure](#repository-structure)
- [Experimental Validation Summary](#experimental-validation-summary)
- [Physical Safety Guidelines](#physical-safety-guidelines)
- [Known Limitations](#known-limitations)

---

## Key Features

- **Multi-protocol hardware output on a single pin (`D8` / `OC4C`):** supports **PWM 50 Hz**, **DShot150**, and **DShot300** (unidirectional and bidirectional / 3D mode) directly via ATmega2560 `Timer4` and `Timer3` registers — no `Servo.h` dependency.
- **Guided ESC PWM calibration & DShot tools:** step-by-step `0 V → 2000 µs → 1000 µs → 0 V` PWM range calibration and DShot special commands (`Beep`, `3D On`, `3D Off`).
- **Automated & repeatable test profiles:** firmware-timed `RAMP`, `STEP`, and smooth `SET PCT` (`1% / 150 ms`) trajectories via serial (`ensaios.py`) as well as standalone display-driven `Patamares` (`10%` steps), eliminating human potentiometer tremor.
- **Layered safety & fault-injection verification:** mandatory zero-throttle arming (`DISARMED`), bidirectional neutral lock (`WAITING_NEUTRAL`), abrupt ADC jump lock (`LOCKED`), `1500 ms` serial heartbeat watchdog (`SERIAL_TIMEOUT`), safe disarm on automated exit, and serial `FAULT` / `UNLOCK` hooks for reproducible safety testing.
- **Oscilloscope trigger output (`D24`):** emits a `50 µs` HIGH pulse on Reset, `LOCKED`, `STEP` transitions, `STOP`, and `SERIAL_TIMEOUT` for direct two-channel hardware latency measurement.
- **Python automation & statistical analysis:** interactive test runner (`ensaios.py`), continuous logger (`aquisicao.py`), and multi-trial Mean ± 1 SD repeatability plotting (`analise.py`).

---

## Hardware Requirements

### Core Bench (~USD 40)

| Component | Description |
|---|---|
| Arduino Mega 2560 (ATmega2560, 16 MHz) | Main microcontroller (`Timer4`/`Timer3`, extended I/O) |
| Nokia 5110 LCD (PCD8544, 84×48) | Local operator status, menus, and live telemetry |
| 10 kΩ Linear Potentiometer | Analog throttle input for manual mode |
| 2× Momentary Push Buttons | Menu/step control (`D22`) and reset (`D23`) |
| 10×15 cm Double-Sided Perfboard | Point-to-point soldered assembly (solid-core UTP Cat6 wiring) |
| Custom 3D-Printed PLA Enclosure | Electrical insulation & operator protection (CAD files in `CAD/`) |

> **Note on external equipment:** The core bench (~USD 40) excludes the ESC under test, brushless motor, LiPo battery, and external laboratory instrumentation used for experimental validation (oscilloscope, optical tachometer, DC clamp meter). Pin assignments (`D8` = `OC4C`, `D22–D24`) are specific to the Arduino Mega 2560.

---

## Pin Mapping

| Pin | MCU Function | Role | Mode |
|---|---|---|---|
| `A0` | `ADC0` | Potentiometer (manual throttle) | `INPUT` (10-bit ADC) |
| `8` | `OC4C` (`PH5`) | ESC signal output (PWM / DShot150 / DShot300) | `OUTPUT` (Timer4 hardware) |
| `9` | Digital | Nokia 5110 — `RST` | `OUTPUT` |
| `10` | Digital | Nokia 5110 — `CE` | `OUTPUT` |
| `11` | Digital | Nokia 5110 — `DC` | `OUTPUT` |
| `12` | Digital | Nokia 5110 — `DIN` | `OUTPUT` |
| `13` | Digital | Nokia 5110 — `CLK` | `OUTPUT` |
| `22` | Digital | Menu selection / standalone `Patamares` button | `INPUT_PULLUP` |
| `23` | Digital | System reset button (pulses `D24`, stops signal, re-enters menu) | `INPUT_PULLUP` |
| `24` | Digital | Hardware trigger output (`PIN_TRIGGER`) for oscilloscope Ch2 | `OUTPUT` (`LOW` idle, `50 µs` HIGH pulse) |

---

## Dependencies

### Arduino Firmware (`Motor_test/`)
- `SPI.h` *(Arduino built-in)*
- `Adafruit_GFX.h` *(Arduino Library Manager: `Adafruit GFX Library`)*
- `Adafruit_PCD8544.h` *(Arduino Library Manager: `Adafruit PCD8544 Nokia 5110 LCD library`)*
- `saida_esc.h` / `saida_esc.cpp` *(included locally in `Motor_test/`; replaces `Servo.h`)*

### Python Pipeline
```bash
pip install pyserial pandas numpy matplotlib --break-system-packages
```

---

## System Architecture

### Hardware Signal Generation (`saida_esc`)

All ESC waveform generation is encapsulated in [`Motor_test/saida_esc.h`](Motor_test/saida_esc.h) and [`Motor_test/saida_esc.cpp`](Motor_test/saida_esc.cpp). The Arduino `Servo` library was removed because it only supports 50 Hz PWM and cannot generate sub-microsecond DShot edges. Instead, **Timer4** (16-bit, Fast PWM Mode 14, `TOP = ICR4`, double-buffered `OCR4C` on `D8`) generates every edge directly in hardware:

| Protocol | Timer4 Prescaler | Tick | Bit / Frame Period | High Times | Refresh Rate | ISR CPU Load |
|---|---|---|---|---|---|---|
| **PWM** | `8` | `0.5 µs` | `40000 ticks` (`20.00 ms`) | `1000–2000 µs` (`OCR4C`) | `50.00 Hz` | `0%` (pure hardware) |
| **DShot150** | `1` | `62.5 ns` | `107 ticks` (`6.69 µs`, `149.53 kHz`) | `T0H = 2.50 µs` (`40`), `T1H = 5.00 µs` (`80`) | `1 kHz` (Timer3 ISR) | `~12%` (`~112–119 µs/ms`) |
| **DShot300** | `1` | `62.5 ns` | `53 ticks` (`3.31 µs`, `301.89 kHz`) | `T0H = 1.25 µs` (`20`), `T1H = 2.50 µs` (`40`) | `1 kHz` (Timer3 ISR) | `~6%` (`~55–59 µs/ms`) |

Each 16-bit DShot frame is assembled as `[11-bit throttle (0–2047)][1-bit telemetry][4-bit XOR CRC]`, where `CRC = (v ^ (v >> 4) ^ (v >> 8)) & 0x0F`. Between frames, `OC4C` is disconnected so pin `D8` remains `LOW`. Special DShot commands (`1–47`, e.g., Beep, 3D On/Off, Save) are sent as repeated frames at 1 kHz via `saidaComandoDShot()`.

---

### Menu Navigation & Guided PWM Calibration

Navigation on the Nokia 5110 uses a single button (`D22`): **short press** cycles options; **long press (`≥ 1000 ms`, progress bar)** confirms. Each menu waits for the button to be released before starting, and pin `D8` is held `LOW` (`saidaParar()`) while navigating menus.

```mermaid
flowchart TD
    A["Splash screen (2 s)"] --> B["Protocolo: PWM / DShot150 / DShot300"]
    B -->|PWM| P["PWM: Controlar / Calibrar"]
    P -->|Calibrar| CAL["Guided PWM Calibration (0 V -> 2000 us -> 1000 us -> 0 V)"]
    CAL --> B
    P -->|Controlar| D["Direcao: Uni-dir / Bi-dir"]
    B -->|DShot150 / DShot300| C["DShot: Controlar / Bipe / Ativar 3D / Desativar 3D"]
    C -->|Controlar| D
    C -->|"Bipe / Ativar 3D / Desativar 3D"| T["Run DShot tool (motor does not spin)"]
    T --> B
    D --> M["Modo: Manual (Pot) / Patamares / Degrau Auto / Rampa Auto"]
    M --> E["Output starts with protocol stop command"]
    E --> F["Control loop (Manual or Automated)"]
```

> [!IMPORTANT]
> Commercial ESCs detect their input protocol at power-up. **After switching protocols, power-cycle the ESC battery.** Note also that some ESC firmwares (e.g., Bluejay) support only digital DShot300/600 and safely ignore analog PWM and DShot150.

**Guided PWM Calibration (`Calibrar`):** keeps `D8` at `LOW` (`0 V`) while prompting the operator to remove the propeller and keep the ESC unpowered → starts `2000 µs` and prompts to power the ESC → waits for button confirmation → drops to `1000 µs` → stops signal (`0 V`) upon confirmation.

**Standalone `Patamares` mode (no PC required):** steps through fixed `10%` increments (`0..100%` Uni; `0..100, 0..-100%` Bi) using smooth `1% / 150 ms` ramping. A short press (`< 700 ms`) on `D22` advances to the next step; holding `D22` (`≥ 700 ms`) smoothly ramps back down to `0%`.

---

### Layered Safety Architecture

The bench separates **logical/firmware safety** (implemented in software) from **physical operator safety** (propeller removal, rigid motor mount, protective enclosure, eye protection). The state transitions and interlocks are summarized below:

```mermaid
flowchart TD
    START["Session Start (stop signal)"] --> DIS["DISARMED (hold stop)"]
    DIS -->|"ADC < 50 (zero throttle)"| CHK{"Bidirectional mode?"}
    CHK -->|No| ARM["ARMED (potentiometer active)"]
    CHK -->|Yes| NEUT["WAITING_NEUTRAL (hold 1500 us / 0)"]
    NEUT -->|"abs(ADC - 512) < 30 (+-5.86%)"| ARM
    ARM -->|"abs(dADC) >= 512"| LOCK["LOCKED (pulse D24, hold stop)"]
    DIS -->|"abs(dADC) >= 512"| LOCK
    NEUT -->|"abs(dADC) >= 512"| LOCK
    LOCK -->|"Reset (D23) or serial UNLOCK"| DIS
    ARM -->|"Serial SET PCT / STEP / RAMP"| AUTO["AUTO (millis() trajectory, 50 Hz log)"]
    DIS -->|"Serial SET PCT / STEP / RAMP"| AUTO
    NEUT -->|"Serial SET PCT / STEP / RAMP"| AUTO
    AUTO -->|"Profile finished"| DONE["AUTO_DONE -> encerrarAuto()"]
    AUTO -->|"Serial STOP"| STOP["AUTO_STOP (pulse D24) -> encerrarAuto()"]
    AUTO -->|"No PING > 1500 ms"| WDG["SERIAL_TIMEOUT (pulse D24) -> encerrarAuto()"]
    DONE --> DIS
    STOP --> DIS
    WDG --> DIS
```

The firmware implements five logical safeguards:

1. **Mandatory Zero-Throttle Arming (`DISARMED`):** in manual mode, motor output is held at the protocol stop value until `ADC < 50` (~0% throttle), preventing spin-ups if powered on with a displaced potentiometer.
2. **Bidirectional Neutral Lock (`WAITING_NEUTRAL`):** in bidirectional mode, the output is held at neutral (`1500 µs` PWM / `0` DShot) until the potentiometer passes within `±30` ADC counts of center (`512`), corresponding to **±5.86%** of the bipolar command scale (`±30 / 512`, or `±2.93%` of full potentiometer travel).
3. **Abrupt ADC Jump / Disconnection Lock (`LOCKED`):** compares consecutive ADC readings in manual mode:
   ```
   |ADC_t - ADC_{t-1}| >= 512  =>  LOCKED
   ```
   Upon triggering, it pulses `PIN_TRIGGER` (`D24`), forces the protocol-appropriate stop signal (`1000 µs` PWM Uni, `1500 µs` PWM Bi, `0` DShot), displays an error screen, and requires a physical reset (or `UNLOCK` during controlled serial fault-injection tests).
4. **Serial Heartbeat Watchdog (`SERIAL_TIMEOUT`):** when controlled via serial (`autoPorSerial = true`), the host must transmit `PING` periodically (every `400 ms` in `ensaios.py`). If more than **`1500 ms`** elapse without a valid command/heartbeat, the firmware pulses `D24`, immediately cuts output to stop, reports `SERIAL_TIMEOUT`, and halts.
5. **Safe Exit from Automated Mode (`encerrarAuto()`):** when any automated sequence ends (`AUTO_DONE`, `AUTO_STOP`, `SERIAL_TIMEOUT`), both `motorArmado` and `sinalLiberado` are cleared to `false`, preventing the motor from jumping to whatever position the physical potentiometer was left in.

---

### Control Loops & Effective Rates

- **Manual mode (`Manual (Pot)`):** refreshes the Nokia 5110 (software SPI) every iteration, yielding a measured loop period of **`~80 ms` (`~12.5 Hz`)**.
- **Automated mode (`AUTO_SET`, `AUTO_STEP`, `AUTO_RAMP`):** decouples display updates to every `250 ms` and targets `50 Hz` (`20 ms`) CSV logging. Because the DShot `Timer3` ISR blocks the CPU during each 16-bit frame, the measured effective logging rates are:
  - **PWM:** `40.1–40.2 Hz`
  - **DShot300:** `38.9–39.2 Hz` (`-3.1%` vs. PWM)
  - **DShot150:** `36.2–36.5 Hz` (`-9.9%` vs. PWM)

---

## Signal Mapping

| Mode | Command Scale | PWM Output (`50 Hz`) | DShot Output (`1 kHz`) | Stop / Neutral |
|---|---|---|---|---|
| **Unidirectional** | `0% .. 100%` *(90% command-range cap)* | `1000 .. 1900 µs` (`9 µs / %`) | `0` (stop), `48 .. 1847` | `1000 µs` / `0` |
| **Bidirectional** | `-100% .. 0% .. +100%` | `1000 .. 1500 .. 2000 µs` (`5 µs / %`) | `0` (stop), `48..1047` (−), `1048..2047` (+) | `1500 µs` / `0` |

> **Clarification on the unidirectional cap:** `1900 µs` (PWM) and `1847` (DShot) represent **90% of the nominal ESC command range** (`1000–2000 µs` / `48–2047`), not necessarily 90% of rated mechanical/electrical power (which is nonlinear with propeller load).

---

## Serial Protocol (Telemetry & Commands)

Baud rate: **`115200 baud`**, newline-terminated (`\n`), case-insensitive inbound commands.

### Outbound CSV Telemetry (9 columns)

```csv
timestamp_ms,pwm_us,adc_raw,throttle_pct,esc_type,system_state,protocol,dshot_value,dshot_frame
```

| Field | Description | Example |
|---|---|---|
| `timestamp_ms` | Arduino `millis()` timestamp | `12450` |
| `pwm_us` | Pulse width in µs (PWM only; empty in DShot) | `1500` |
| `adc_raw` | Raw 10-bit ADC (`0–1023` manual; `-1` automated) | `512` |
| `throttle_pct` | Command percentage (`0..100` Uni; `-100..100` Bi) | `50` |
| `esc_type` | `UNI` or `BI` | `UNI` |
| `system_state` | `DISARMED`, `WAITING_NEUTRAL`, `ARMED`, `LOCKED`, `AUTO`, `AUTO_DONE`, `AUTO_STOP`, `SERIAL_TIMEOUT` | `AUTO` |
| `protocol` | `PWM`, `DShot150`, or `DShot300` | `DShot300` |
| `dshot_value` | 11-bit DShot command (`0` or `48–2047`; empty in PWM) | `957` |
| `dshot_frame` | 16-bit DShot frame in hex including telemetry + CRC | `0x77AA` |

### Inbound Serial Commands

| Command | Description |
|---|---|
| `PING` | Resets the `1500 ms` serial watchdog timer during automated control |
| `STOP` | Immediate stop: pulses `D24`, sets stop signal, disarms, emits `AUTO_STOP` |
| `SET PCT <p>` | Enters smooth `AUTO_SET` toward target `<p>` (`1% / 150 ms` ramp rate) |
| `STEP <ini> <alvo> <hold_ini_ms> <hold_alvo_ms>` | Automated step profile; pulses `D24` at step and end edges, emits `AUTO_DONE` |
| `RAMP <ini> <fim> <dur_ms> <hold_ini_ms> <hold_fim_ms>` | Automated linear ramp profile; emits `AUTO_DONE` on completion |
| `FAULT <0..1023>` | Software fault injection: replaces `analogRead(A0)` before the safety layer |
| `FAULT OFF` | Restores physical potentiometer reading and updates reference |
| `UNLOCK` | Clears `LOCKED` state during automated fault-injection batteries |

---

## Python Pipeline & Usage

1. **Flash** [`Motor_test/Motor_test.ino`](Motor_test/Motor_test.ino) (with `saida_esc.h` and `saida_esc.cpp` in the same folder) via Arduino IDE, then close the Serial Monitor.
2. **Run the automated test panel (`ensaios.py`):**
   ```bash
   python3 Motor_test/ensaios.py
   ```
   Select `Protocol → Controlar → Direction → Manual (Pot)` on the Nokia 5110 display. `ensaios.py` auto-detects `/dev/ttyACM*` or `/dev/ttyUSB*`, maintains the `PING` heartbeat, sends `STOP` on `Ctrl+C`, and provides 5 modes:
   - **Option 1 — Smooth `%` control (`SET PCT`):** interactive steps for RPM/Current characterization and 1%-step deadband search.
   - **Option 2 — Automated `RAMP` battery:** runs $N$ identical repetitions and saves one CSV per trial in `data/raw/`.
   - **Option 3 — Automated `STEP` battery:** runs $N$ identical repetitions and saves one CSV per trial in `data/raw/`.
   - **Option 4 — Fault-injection battery (`FAULT_INJ`):** runs 7 controlled scenarios (abrupt jumps, slow drift, alternating noise `±50` to `±300`) × $N$ trials and exports CSV + Markdown tables.
   - **Option 5 — Serial watchdog test (`SERIAL_TIMEOUT`):** measures detection rate and response latency over $N$ heartbeat cuts.
3. **Run manual acquisition (optional):**
   ```bash
   python3 Motor_test/aquisicao.py
   ```
4. **Analyze and generate plots (`analise.py`):**
   ```bash
   python3 Motor_test/analise.py
   ```
   - **Mode 1:** Individual session plot with $R^2$, duration, sample count, and effective sampling rate.
   - **Mode 2:** Time-aligned comparison of two CSV sessions.
   - **Mode 3:** Multi-trial statistical overlay (**Mean ± 1 SD** shaded band across all $N$ repetitions).

---

## Repository Structure

```text
motor_test/
├── Motor_test/
│   ├── Motor_test.ino             # Main Arduino Mega 2560 firmware
│   ├── saida_esc.h                # Hardware signal-generation API (PWM / DShot)
│   ├── saida_esc.cpp              # Timer4 / Timer3 register implementation
│   ├── ensaios.py                 # Automated test runner (SET PCT, RAMP, STEP, FAULT_INJ, Watchdog)
│   ├── aquisicao.py               # Simple continuous CSV logger for manual sessions
│   └── analise.py                 # Statistical analysis and plotting (Modes 1–3)
├── CAD/
│   ├── Part Studio 1 - Part 1.step
│   └── Part Studio 1 - Part 2.step
├── data/
│   ├── raw/                       # Local raw session CSVs & plots (gitignored)
│   └── samples/                   # Curated datasets and plots for publication
├── RESULTADOS_OSCILOSCOPIO.md                  # Oscilloscope validation (unloaded + loaded) & latency
├── RESULTADOS_ENSAIOS_AUTO_E_SEGURANCA.md      # Fault injection, watchdog, N=5 trajectories & physical safety
├── RESULTADOS_CARACTERIZACAO_ESTATICA.md       # Static RPM/current load tests on 2 real ESCs
├── Datasheet_BCube_Mark4_4in1_ESC_e_Bateria_Multistar.md
└── README.md
```

---

## Experimental Validation Summary

All validation campaigns were executed on the physical Arduino Mega 2560 prototype and are fully documented in the linked reports:

### 1. Electrical Validation & Reset Latency ([RESULTADOS_OSCILOSCOPIO.md](RESULTADOS_OSCILOSCOPIO.md))
Measured with a **Minipa MVB DSO 100 MHz** oscilloscope (10× probes, DC coupling), both unloaded and connected to two powered real ESCs (**B-Cube Mark4 / Bluejay** and **Blue Robotics Basic ESC 500 — Standard**):

| Metric | PWM (`50 Hz`) | DShot150 (`1 kHz`) | DShot300 (`1 kHz`) |
|---|---|---|---|
| **Measured Frequency / Bit Rate** | `50.00 Hz` (`0.00%` error) | `149.52 kHz` (`-0.32%`) | `301.84–301.93 kHz` (`+0.61–0.64%`) |
| **Pulse / Bit Timing** | `1.00 / 1.50 / 1.90 ms` (`±0.00 ms`) | `6.69 µs` (`T0H=2.50`, `T1H=5.00 µs`) | `3.31 µs` (`T0H=1.25`, `T1H=2.50 µs`) |
| **Frame Integrity (16/16 bits + CRC)** | Calib. `0V→2.00ms→1.00ms→0V` | `0x77AA` (DShot `957`, CRC `A` OK) | `0x7766` (unloaded) & `0x77AA` / `0x0000` (with ESC) |
| **Reset Stop Latency (`CH2→CH1`)** | `11.92 ± 5.16 ms` ($N=10$) | **`0.524 ± 0.256 ms`** ($N=10$, **22.7× faster**) | **`0.498 ± 0.316 ms`** ($N=11$, **23.9× faster**) |

### 2. Automated Trajectory Repeatability ([RESULTADOS_ENSAIOS_AUTO_E_SEGURANCA.md](RESULTADOS_ENSAIOS_AUTO_E_SEGURANCA.md))
Across 6 batteries × $N=5$ repetitions (30 valid runs; 1 aborted zero-row DShot150 timeout trial excluded by *a priori* criterion and re-run):
- **Linearity:** $R^2 = 1.000000$ across all protocols and profiles.
- **Inter-trial repeatability:** mean SD between **`0.0053%`** and **`0.0456%`** of full scale; duration dispersion `± 0.00 s`.
- **Measured ISR CPU overhead:** effective logging rate drops from `40.1 Hz` (PWM) to `38.9 Hz` (DShot300, `-3.1%`) and `36.2 Hz` (DShot150, `-9.9%`).

| Automated Ramp — PWM Uni ($N=5$, Mean ± 1 SD) | Automated Step — DShot300 Uni ($N=5$, Mean ± 1 SD) |
| :---: | :---: |
| ![Automated Ramp PWM Uni](data/samples/automated_ramps_steps/stats_ramp_PWM_UNI_2026-12-18_15-08-33.png) | ![Automated Step DShot300 Uni](data/samples/automated_ramps_steps/stats_step_DShot300_UNI_2026-12-18_15-20-06.png) |

### 3. Safety & Fault-Injection Validation ([RESULTADOS_ENSAIOS_AUTO_E_SEGURANCA.md](RESULTADOS_ENSAIOS_AUTO_E_SEGURANCA.md))
- **Software fault injection (`FAULT_INJ`, $N=20$/scenario, 140 trials):** `100%` detection on abrupt jumps (`+823` and `-800`, CSV latency `122.5 ± 34.2 ms`), `0%` false positives under alternating noise up to `±250`, `100%` lock at `±300` (`Δ = 600 ≥ 512`), and empirical confirmation of `0%` detection on slow drift (`+100/step`).
- **Serial watchdog (`SERIAL_TIMEOUT`):** `10/10 (100%)` in **`1516.2 ± 2.9 ms`** (min `1508`, max `1518 ms`).
- **Physical safety & ESC power-cycle checks:** startup off-zero blocked `12/12`; abrupt human potentiometer twist `0/10` false positives; bidirectional neutral lock `15/15` (release at `~±6%`, matching `±5.86%`); incompatible protocol rejection on Bluejay `2/2`; ESC power-cycle with zero command (`3/3` B-Cube + `3/3` BESC500) and active command (`3/3` blocked at `30%` on B-Cube/Bluejay; `6/6` blocked at `±30%` on Blue Robotics BESC500).

### 4. Static Propulsion Characterization with Real Load ([RESULTADOS_CARACTERIZACAO_ESTATICA.md](RESULTADOS_CARACTERIZACAO_ESTATICA.md))
Tested with a **DJI 2312 960 KV (CW)** motor, **DJI 9450** CW propeller on a rigid 3D-printed mount, **Turnigy Multistar 5200 mAh 4S 10C LiPo**, **testo 470** optical tachometer, and **Minipa ET-3177** DC clamp meter:
- **B-Cube Mark4 / Bluejay (`DShot300 Uni`):** continuous start-up deadband at **`2%`** (`DShot 83`, `3/3`); repeatable static curve `10–60%` ($N=3$, $R^2=0.9969$, `1303 ± 5` to `6254 ± 38 RPM`, `0.09` to `4.55 A`); commutation **desync detected at `70%`** (`6405 RPM`, current jumping to `8.34 A`).
- **Blue Robotics BESC500 (`PWM Bi` CW):** bidirectional deadband measured unloaded on a DJI 2212 920 KV (`3/3`): starts at **`+5%` (`1525 µs`)** / **`-3%` (`1485 µs`)** with `10–15 µs` stop hysteresis; under DJI 9450 load ($N=1$), accelerated smoothly without desync up to **`80%` (`1900 µs` = 100% forward): `9046 RPM`, `19.63 A` (~290 W)** before motor winding thermal limit at `90%` saturation.
- **Unified aerodynamic load law:** stable points from both ESCs collapse onto $I \approx 0.02486 \cdot (\text{RPM}/1000)^3$ (**$R^2 = 0.9886$**), clearly isolating the Bluejay `70%` desync anomaly.

![Static Characterization Comparison: RPM and DC Current vs. Command](data/samples/static_characterization/caracterizacao_estatica_comparativa.png)

![Aerodynamic Load Curve and Bluejay Desync Detection](data/samples/static_characterization/caracterizacao_corrente_vs_rpm.png)

---

## Physical Safety Guidelines

- **Remove the propeller** for all protocol verification, PWM calibration, bidirectional/reverse tests, automated `STEP`/`RAMP` profiles, power-cycle tests, and fault-injection runs.
- **Self-tightening CW shafts (e.g., DJI 2312 CW):** never apply reverse (CCW) rotation with a propeller mounted.
- **Loaded tests:** bolt the motor to a rigid stand, stay clear of the propeller plane, use eye protection, and monitor motor temperature and current closely when testing 3S-recommended motor/propeller sets on 4S LiPo.

---

## Known Limitations

- **Slow-drift analog faults:** the derivative threshold `|ADC_t - ADC_{t-1}| ≥ 512` detects abrupt open/short transitions (`100%`) while avoiding human false positives (`0/10`), but does not detect slow floating-pin drift (`0/20`). Hardware pull-down/redundancy is recommended for safety-critical setups.
- **Open-loop command bench:** the microcontroller does not read ESC bus voltage, current, temperature, or RPM internally; mechanical/electrical load characterization relies on external instrumentation (or future I2C/UART sensor integration).
- **DShot CPU overhead on 8-bit AVR:** Timer3 ISR transmission consumes ~6% (DShot300) to ~12% (DShot150) CPU on the 16 MHz ATmega2560, precluding DShot600+ or bidirectional DShot telemetry without migrating to an ARM/DMA microcontroller.
- **Edge ringing at 300 kHz:** long bench jumpers without series damping showed narrow overshoot/undershoot spikes (`5.7 V / -1.6 V`) on DShot300 with the ESC connected (no bit/CRC errors); a **`100–220 Ω` series resistor** at pin `D8` and a tight twisted GND return are recommended for future PCB revisions.
- **Software reset via `setup()` & no EEPROM:** pressing `D23` invokes `setup()` after stopping timers (`saidaParar()`) rather than a hardware MCU reset, and menu choices are not stored in EEPROM across power cycles.
- **Single serial port access:** close the Arduino IDE Serial Monitor before running `ensaios.py` or `aquisicao.py`.
