# A 25 euro motor controller for the hoverboard motor

**Short version:** don't build a controller from scratch. Use the
**hoverboard's own mainboard**, flash it with the open-source
[hoverboard-firmware-hack-FOC](https://github.com/EFeru/hoverboard-firmware-hack-FOC)
in **torque mode**, and let the Teensy tell it how hard to push over a 3-wire
serial cable. The Teensy code for this is already in this repo
(`HoverboardDriver.h`); you switch to it with one line in `config.h`.

## Why this design

A brushless hub motor needs a proper 3-phase controller: six power
transistors (MOSFETs), gate drivers, current sensors and a fast
microcontroller doing "field oriented control" (FOC). Building that yourself
for 25 euro is not realistic for a first project, and a mistake at 36 V and
15 A burns parts quickly. The options:

| Option | Cost | Max voltage | Encoder input | Effort | Verdict |
|---|---|---|---|---|---|
| **Hoverboard mainboard + FOC firmware** | **0 to 20 euro** (free if you still have the hoverboard) + ST-Link ~5 euro | 42 V (10S) | no, uses the motor's hall sensors | flash once, edit a config file | **chosen** |
| ST B-G431B-ESC1 + SimpleFOC | ~22 euro incl. VAT (RS, often backordered) | 25 V (6S) | yes | write/port motor firmware yourself | good upgrade later |
| Flipsky Mini FSESC6.7 (VESC) | ~57 dollar | 60 V | yes | easy (VESC Tool) | over budget |
| Own PCB (DRV830x + MOSFETs + MCU) | 30 euro+ in parts, more for assembly | your choice | yes | weeks of design, risky | not worth it |

The hoverboard board was literally designed for this exact motor: it already
has the right MOSFETs, current sensors, the hall sensor connector, and it runs
on the 36 V hoverboard battery.

## How it works

1. **The hall sensors.** Inside the hub motor are 3 small magnetic sensors.
   Together they tell the board which of 6 "sectors" the rotor magnets are in.
   A hoverboard motor has 15 magnet pairs, so that is 90 steps per turn.
2. **FOC (field oriented control).** 16,000 times a second, the board measures
   the current in the motor windings and sets the voltage on the 3 phases so
   the magnetic field always pulls the rotor at 90 degrees. That is the angle
   that turns current into the most torque. Between hall steps it
   interpolates the angle, so the force feels smooth.
3. **Torque mode.** Normally the firmware treats your input as "go this fast".
   In torque mode (`TRQ_MODE`) the input means "push with this much current",
   and motor torque is proportional to current. That is exactly what force
   feedback needs: the game says "push left with 40 %", the Teensy sends -400,
   the board makes 40 % of the current limit flow.
4. **The serial link.** Every 2 ms the Teensy sends 8 bytes: a start marker
   (0xABCD), the command for the left motor (-1000..+1000), 0 for the right
   motor, and a checksum so a garbled message is ignored. Every 5 ms the
   board sends back motor speed, battery voltage and temperature. The bytes
   are described in `HoverboardProtocol.h`.
5. **Steering position** still comes from the Teensy's own sensor (the pot
   now, an encoder later). The board only knows the 90 hall steps, which is
   too coarse for steering, and its firmware doesn't send them anyway.

## Parts list

| Part | Price | Notes |
|---|---|---|
| Hoverboard mainboard (single board with STM32F103RCT6 or GD32F103RCT6) | 0 euro from your hoverboard, 10 to 20 euro used | **Check the chip before buying.** See "Which boards work" below. |
| ST-Link V2 clone (USB programmer) | 3 to 6 euro | Only needed once, to flash the board. |
| 4-pin JST cable or 3 dupont wires | 1 to 2 euro | Teensy to the board's left sensor cable. |
| Power: the hoverboard's 36 V battery | 0 euro | Best choice, see "Power supply" below. |
| **Total** | **about 5 to 25 euro** | |

### Which boards work

The firmware supports the **single mainboard** found in most 2016 to 2019
hoverboards: one board in the middle with connectors for both motors and
an **STM32F103RCT6** or **GD32F103RCT6** chip. Newer "split" boards (one small
board per wheel, often a GD32F130 chip) need a different firmware
([Hoverboard-Firmware-Hack-Gen2.x](https://github.com/RoboDurden/Hoverboard-Firmware-Hack-Gen2.x))
with a different serial format, so `HoverboardDriver.h` would need changes.
Ask the seller for a photo of the chip, or open your own hoverboard and read
the text on the biggest chip.

## Wiring

```
 Teensy 4.0                Hoverboard board, LEFT sensor cable (USART2)
 ----------                ------------------------------------------
 pin 1 (TX1)  --------->   green wire  (board RX, PA3)
 pin 0 (RX1)  <---------   blue wire   (board TX, PA2)
 GND          ----------   black wire  (GND)
                           red wire    15 V !!  DO NOT CONNECT, insulate it

 Hoverboard board LEFT motor connector:  the hub motor's 3 thick phase wires
 Hoverboard board LEFT hall connector:   the hub motor's 5-wire hall cable
 Hoverboard board battery connector:     36 V battery
 Hoverboard board power button:          keep it, it switches the board on
```

- These are the usual colours from the firmware wiki's "Variant USART" page.
  **On some boards the black wire is the 15 V one.** Measure with a
  multimeter (board on, red probe on each wire, black probe on the battery
  minus) before connecting anything to the Teensy. 15 V on a Teensy pin
  destroys it.
- If it doesn't talk (`motor info` says no reply, or the board beeps), swap
  green and blue. Swapping TX/RX is harmless.
- The left cable is **3.3 V only** (not 5 V tolerant). The Teensy is 3.3 V too,
  so they connect directly with no level shifter.
- Use the **left** cable and the **left** motor connector. The firmware we
  build only drives the left motor.

### Power supply

Use the hoverboard battery if you have it. When you yank the wheel against
the force, the motor acts as a generator and pushes energy back. A battery
simply absorbs it. A mains power supply can't, so its voltage rises, and a
big jolt can trip the supply or damage it. If you use a 36 V power supply,
keep max torque moderate, and add a large capacitor (for example 1000 uF 63 V)
across the board's power input.

Put a **switch or e-stop you can reach** in the battery line. A hub motor at
full current can twist the wheel hard enough to hurt a thumb.

## Setting up the board firmware

You do this once. It replaces the original firmware **permanently** (it can't
be read back first, the chip is locked).

1. Download the firmware source at the tested version:
   `git clone https://github.com/EFeru/hoverboard-firmware-hack-FOC` and
   `git checkout 4f141cb`.
2. Apply our settings: `git apply path/to/teensy_ffb/hoverboard_fw/ffb-wheel-config.patch`.
   (Or use the ready-built `hoverboard_fw/hover-ffb-4f141cb.bin`, built from
   exactly that source and patch.)
3. Build with PlatformIO (open the folder in VS Code) or `make`.
4. Solder header pins to the debug header next to the chip and connect only
   **GND, SWDIO and SWCLK** to the ST-Link. **Do not** connect the ST-Link's
   3.3 V: the firmware wiki says the board must be powered by the 36 V
   battery while flashing.
5. **Hold the power button down the whole time you flash.** The original
   firmware keeps the board on by itself; when it is erased, the board
   switches off unless you hold the button.
6. The first time, the chip is locked: unlock it, then flash. The wiki pages
   "How to Unlock MCU Flash" and "Compiling and flashing the firmware" have
   the exact steps (ST-Link Utility on Windows, or OpenOCD).

### What our patch changes, and why

| Setting | Value | Why |
|---|---|---|
| `VARIANT_USART` | on | Commands come over the left sensor cable. |
| `CTRL_MOD_REQ` | `TRQ_MODE` | The command means torque, not speed. |
| `MOTOR_RIGHT_ENA` | off | Only one motor. |
| `TANK_STEERING` | on | The "steer" number goes straight to the left motor, no mixing. |
| `RATE` | 32767 | The default rate limit takes ~170 ms to go from 0 to full force. FFB needs instant changes; the Teensy already limits how fast force changes. |
| `FILTER` | 65535 | Switches off the board's smoothing filter for the same reason. |
| `SERIAL_TIMEOUT` | 20 (0.1 s) | If the Teensy goes quiet for 0.1 s, the motor stops. Default was 0.8 s. |
| `INACTIVITY_TIMEOUT` | 240 min | Default turned the board off after 8 minutes without movement. |
| `BEEPS_BACKWARD` | off | Otherwise it beeps every time the force points "backwards". |

Left at default: `I_MOT_MAX` 15 A (the board's current limit, "100 %"),
`DIAG_ENA` 1 (motor diagnostics, see below), field weakening off.

## Teensy side

In `firmware/teensy_ffb/config.h`:

```cpp
#define MOTOR_DRIVER MOTOR_HOVERBOARD
```

Upload, open the serial monitor and type `motor info`. You should see
`Hoverboard board: talking`, the battery voltage and the temperature. Then
follow the normal bring-up in [testing-and-tuning.md](testing-and-tuning.md):
`motor on`, `motor test` (if it pushes left first, set `MOTOR_INVERT = true`),
and start with the default `maxtorque 30`.

### Safety, in layers

1. The Teensy's `ForceSafety` (end stops, torque cap, slew limit, PC watchdog,
   sensor fault) works exactly as with the BTS7960.
2. If the Teensy's main loop hangs, it stops sending and the board cuts the
   motor 0.1 s later.
3. If the cable comes loose or the Teensy is being re-programmed, the board
   hears nothing and cuts the motor the same way. Unlike the BTS7960 there is
   no "floating pin" risk.
4. The board limits current to `I_MOT_MAX` whatever the Teensy sends.
5. Your hand on the e-stop / battery switch.

## Things to know

- **Strength.** A hoverboard motor makes very roughly 0.6 to 0.7 Nm per amp,
  so about 8 to 10 Nm at 15 A. That is an estimate from typical hoverboard
  motor speeds, not a measurement. It is a lot for a direct-drive wheel:
  keep `maxtorque` low at first.
- **"Motor blocked" error.** With `DIAG_ENA` on, the board stops with an error
  beep if you ask for more than about 60 % while the motor doesn't move for a
  moment (it thinks the motor is jammed). In FFB that happens when you hold the
  wheel against a strong force. If you hit it, either stay below
  `maxtorque 55`, or set `DIAG_ENA 0` in the board config (you then also lose
  the hall-sensor fault check, so only do it once everything works).
- **Update rate.** The board applies a new command every 5 ms (200 times a
  second). Fine for driving forces and kerbs; a VESC or ODrive reacts faster.
  The current itself is still controlled 16,000 times a second.
- **Feel at standstill.** With only hall sensors, very slow movements can feel
  slightly notchy. An encoder-based controller (the B-G431B-ESC1 or a VESC) is
  the upgrade if that bothers you. Because the motor is behind the
  `MotorDriver` interface, that's a new driver file and a config line.
