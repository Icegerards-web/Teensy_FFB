# FFB30: a small VESC for the hoverboard motor

A 98 x 74 mm motor controller that runs the open-source VESC firmware, made to be ordered
assembled from PCBWay.

A simpler version that costs about a third to order is in [`../ffb30_lite/`](../ffb30_lite/).

**This is a first version that nobody has built yet.** The connections, the copper and the firmware
build were checked by software. No real board has been powered up. First versions of boards like
this often need a fix, so follow the first power-up steps below and do not start with the battery.

![board](ffb30-board.png)

| | |
|---|---|
| Supply | 14 to 42 V (36 V hoverboard battery, 10S) |
| Motor current | 10 A as delivered, 25 A is the limit in the firmware (heat not tested) |
| Position sensor | 3 hall signals or an ABI encoder, 5 V supply, 3.3 V signals |
| Talks to | computer over USB-C (VESC Tool), Teensy over a serial cable |
| Not on the board | fuse, reverse battery protection, brake resistor, CAN bus |

## How it works

1. **Microcontroller (U1).** Runs the VESC firmware. 25,000 times a second it measures the motor
   current, compares it with the current you asked for, and corrects. Torque follows current, which
   is why this suits a force feedback wheel.
2. **Gate driver (U2).** The microcontroller gives weak 3.3 V signals. This chip turns them into
   strong 12 V pulses that can switch the big transistors quickly.
3. **Six transistors (Q1 to Q6).** Two per motor wire: one connects the wire to battery plus, the
   other to minus. Switching them very fast gives each wire any average voltage in between.
4. **Current sensing (RS1 to RS3, U6 to U8).** The current runs through a tiny 0.002 ohm resistor.
   10 A gives only 0.02 V, so an amplifier makes that 20 times bigger for the microcontroller.
5. **Supplies (U3, U4, U5).** Battery voltage goes down to 12 V (gate driver), 5 V (hall sensors)
   and 3.3 V (microcontroller). With only USB plugged in, the microcontroller works but the motor
   side has no power, which is handy for flashing.

## Ordering from PCBWay

Files are in [`pcbway/`](pcbway/). On pcbway.com choose **PCB instant quote**, tick **Assembly**, and use:

| Setting | Value |
|---|---|
| Size | 98 x 74 mm |
| Layers, thickness, copper | 2 layers, 1.6 mm, 1 oz |
| Quantity | 5 |
| Solder mask, print | green, white |
| Finish | HASL lead-free |
| Smallest track and gap | 6/6 mil |
| Smallest hole | 0.3 mm |
| Assembly | turnkey, top side, 138 parts per board (136 SMD, 2 through-hole) |

Upload:

- `ffb30-gerbers.zip` as the board file
- `ffb30-bom.xlsx` as the parts list
- `ffb30-placement.csv` as the centroid (pick and place) file
- `ffb30-assembly-drawing.pdf` as an extra file

Paste this in the remarks:

> Please check the footprints of U2 (FD6288Q, exposed pad drawn as 2.6 x 2.6 mm, connected to GND)
> and Q1 to Q6 (HYG053N10NS1C2: pins 1-3 source, 4 gate, tab drain) against the parts you
> buy, and send me the assembly photos before soldering all boards. Do not fit J9 and JP1. Please do
> not replace any U or Q part without asking.

The pins of Q1 to Q6 and U2, and the metal pad under U2, were checked against JLCPCB's own drawings of
these parts on 25 December 2026 and match the board. The question to PCBWay is an extra check.

## Ordering from JLCPCB instead

Files are in [`jlcpcb/`](jlcpcb/). The board file is the same `pcbway/ffb30-gerbers.zip`. On the
[quote page](https://cart.jlcpcb.com/quote) upload it first, choose 5 boards, 1.6 mm, LeadFree HASL, 1 oz,
and switch on **PCB Assembly** (economic, top side, 2 or 5 boards). Then upload `ffb30-jlcpcb-bom.csv` and
`ffb30-jlcpcb-placement.csv`. JLCPCB shows a picture with every part in place. Compare it with
`pcbway/ffb30-assembly-drawing.pdf`: the dot or stripe of each U, Q and D part must be on the
same side. Look closely at the plugs too, these may sit slightly off.

### What it costs

PCBWay's online quote on 25 December 2026 for five boards sent to the Netherlands: $5 for the bare
boards, $128.82 for assembly, shipping free through the discount. That is **$133.82 without the
components**. The parts are about $13 to $18 per board, depending on who sells them, so expect roughly
**$200 to $225 in total, or $40 to $45 per board**, before VAT and import costs. PCBWay sets the final
price after looking at the files.

JLCPCB, worked out from its published fees and part prices of the same day, without shipping, tax or coupons:

| | 2 assembled | 5 assembled |
|---|---|---|
| Bare boards (always 5) | $3.30 | $3.30 |
| Assembly and part loading fees | $79 | $81 |
| Parts | $38 | $92 |
| **Total** | **about $121** | **about $177** |

## First power-up

You need a lab supply with a current limit, and a multimeter. Leave the motor off until step 5.

1. **Look and measure.** With no power, check that BATT + to BATT - is not a short, and neither are
   3V3 to GND and 5V to GND.
2. **USB only.** Plug in USB-C. Measure 3.3 V on the SWD holes marked 3V3 and GND.
3. **Flash.** Unplug, bridge the two BOOT holes, plug in USB. The board now shows up as "DFU" in
   STM32CubeProgrammer. Write `firmware/ffb30.bin` to address `0x08000000`, remove the bridge, replug.
   VESC Tool should now find hardware "FFB30".
4. **Low power.** Set the lab supply to 15 V and 0.1 A and connect it. If it goes into current
   limit and stays there, switch off. Measure 5 V on the hall plug. In VESC Tool the input voltage must read about 15 V
   and all three motor currents about 0 A.
5. **Motor.** Bolt the motor down with nothing on the shaft, set 36 V and 2 A (the firmware cuts
   the motor power below 33 V to protect the battery), and run the FOC motor wizard in VESC Tool with a low current. If the motor measures nonsense or jerks and stops, stop there:
   the direction of the current measurement may be reversed. That is one line in the firmware
   (`INVERTED_SHUNT_POLARITY`).
6. **Battery.** Only after that. Put a 15 A fuse in the plus wire, and check plus and minus twice:
   swapping them destroys the board.

**For the steering wheel:** when you turn the wheel against the motor, energy flows back to the supply.
A battery can take it. A normal power supply cannot, so its voltage climbs until something gives up.
Start with the current low. Keep a way to cut the power within reach, and hands clear of the spokes.
If the Teensy goes quiet for 0.1 s, the firmware lets go of the motor.

## Connectors

| Plug | Pins, as marked on the back |
|---|---|
| J6, JST-PH 6 pins | 5V, TMP (motor temperature), H1, H2, H3, GND |
| J7, JST-PH 4 pins | 5V, GND, TX (to Teensy RX), RX (from Teensy TX) |
| A, B, C | motor wires, M3 ring terminals |

The hoverboard's own hall plug has a different shape, so its five wires need a JST-PH plug.
The Teensy sketch does not speak the VESC serial language yet. That is a separate piece of code.

## Changing the design

Everything is generated by the scripts in `gen/` (KiCad 7). `design.py` holds every part and connection.

    cd gen
    python3 sch.py ../ffb30.kicad_sch   # schematic
    python3 route.py                    # finds a path for every track, about a minute
    python3 build.py                    # board and design rule check
    python3 export.py                   # PCBWay files
    python3 export_jlc.py               # JLCPCB files

If you edit the board by hand in KiCad, do not run `build.py` afterwards: it overwrites your work.

The firmware is [vedderb/bldc](https://github.com/vedderb/bldc) at commit
`87253a999e5a1b48315ca1260bdeacd83d8dc847` plus the two files in `firmware/`. Put those in
`hwconf/other/ffb30/` and run `make fw_ffb30`. It is licensed under GPL-3.0, and so are these two files.
