# FFB30 Lite: the cheapest version of the VESC

A 98 x 74 mm motor controller that runs the open-source VESC firmware. It is a simplified
[FFB30](../ffb30_vesc/), made to be ordered with **2 assembled boards for about $47** at JLCPCB.

**This is a first version that nobody has built yet.** The connections, the copper and the firmware
build were checked by software. No real board has been powered up. First versions of boards like
this often need a fix, so follow the first power-up steps below and do not start with the battery.

![board](ffb30l-board.png)

| | |
|---|---|
| Supply | 24 to 42 V (36 V hoverboard battery, 10S) |
| Motor current | 8 A as delivered, 10 A is the limit in the firmware (heat not tested) |
| Position sensor | 3 hall signals or an ABI encoder |
| Talks to | computer over USB (VESC Tool), Teensy over a serial cable |
| Needs 5 V from | the Teensy or the USB cable. Without it the board does nothing and the motor is free |
| Not on the board | fuse, reverse battery protection, surge protection, brake resistor, CAN bus |

## Why it is cheaper

JLCPCB has a set of common parts that are always loaded in its machines. Every other type of part costs
$3.07 extra per order to load. The first FFB30 used 21 of those, this one uses 3: the microcontroller,
the transistors and the gate drivers.

| First FFB30 | Lite | What you notice |
|---|---|---|
| Three converters make 12, 5 and 3.3 V from the battery | 5 V comes from the Teensy or USB, a simple regulator makes 12 V | The Teensy must be connected and on |
| One precise 0.002 ohm resistor per motor wire | Four ordinary 0.1 ohm resistors side by side | 8 A instead of 10 A as delivered |
| Current sensor chips | Cheap double amplifier chips | Slightly less precise force |
| USB-C socket, plugs | Holes to solder a cable or pins into | Some soldering |
| Real temperature sensor | A diode, its voltage drops as it warms up | Temperature is about 10 degrees off |
| Big capacitors fitted | You solder them | Two parts to buy and solder |

## Ordering

Files are in [`jlcpcb/`](jlcpcb/). On the [quote page](https://cart.jlcpcb.com/quote):

1. Upload `ffb30l-gerbers.zip`. It should show 2 layers and 98 x 74 mm. Keep 5 boards (the minimum),
   1.6 mm, 1 oz and the standard HASL finish.
2. Switch on **PCB Assembly**: Economic, top side, **2 boards**. Click Next.
3. Upload `ffb30l-bom.csv` and `ffb30l-placement.csv`.
4. JLCPCB shows a picture with every part in place. Compare it with `ffb30l-assembly-drawing.pdf`: the
   dot or stripe of each U, Q and D part must be on the same side. U7 may sit slightly off.

Also needed, not from JLCPCB: **2 capacitors of 330 uF, 63 V** (10 mm wide, 5 mm between the legs, 105 C),
an old USB cable to cut, some 2.54 mm pin header or wire, M3 screws with ring terminals, and a 10 A fuse.

### What it costs

Worked out from JLCPCB's published fees and part prices on 25 December 2026. Not a quote, and without
shipping, tax or coupons.

| | 2 assembled boards |
|---|---|
| Bare boards (always 5) | $2 |
| Setup, stencil, soldering | $11 |
| Loading 3 special parts | $9 |
| Parts | $24 to $25 |
| **Total** | **about $47, or $23.50 per board** |

## First power-up

You need a lab supply with a current limit, and a multimeter. Leave the motor off until step 6.

1. **Solder.** CB1 and CB2: the leg marked with a stripe (minus) goes in the round hole, plus in the square
   hole. USB cable at J8: red to 5V, white to D-, green to D+, black to GND. Colours can differ, so check
   with the multimeter against the plug first.
2. **Look and measure.** With no power, check that BATT + to BATT - is not a short, and neither are
   3V3 to GND and 5V to GND.
3. **USB only.** Plug in USB. Measure 3.3 V on the SWD holes marked 3V3 and GND.
4. **Flash.** Unplug, bridge the two BOOT holes, plug in USB. The board now shows up as "DFU" in
   STM32CubeProgrammer. Write `firmware/ffb30l.bin` to address `0x08000000`, remove the bridge, replug.
   VESC Tool should now find hardware "FFB30L".
5. **Low power.** Keep USB in. Set the lab supply to 24 V and 0.1 A and connect it. If it goes into current
   limit and stays there, switch off. Measure 11 to 12.5 V between GND and the metal tab of U7. In VESC
   Tool the input voltage must read about 24 V and all three motor currents about 0 A.
6. **Motor.** Bolt the motor down with nothing on the shaft, set 36 V and 2 A (the firmware cuts
   the motor power below 33 V to protect the battery), and run the FOC motor wizard in VESC Tool with a
   low current. If the motor measures nonsense or jerks and stops, stop there: the direction of the
   current measurement may be reversed. That is one line in the firmware (`INVERTED_SHUNT_POLARITY`).
7. **Battery.** Only after that. Put a 10 A fuse in the plus wire, and check plus and minus twice:
   swapping them destroys the board.

The battery minus and the computer's USB ground are connected through this board. Use a floating supply
or the battery, never a supply whose plus side is earthed.

**For the steering wheel:** when you turn the wheel against the motor, energy flows back to the supply.
A battery can take it. A normal power supply cannot, so its voltage climbs until something gives up.
Start with the current low. Keep a way to cut the power within reach, and hands clear of the spokes.
If the Teensy goes quiet for 0.1 s, the firmware lets go of the motor.

## Connectors

All holes are 2.54 mm apart and marked on both sides.

| Holes | Pins |
|---|---|
| J6, sensors | 5V, TMP (motor temperature), H1, H2, H3, GND |
| J7, Teensy | 5V (from Teensy VIN), GND, TX (to Teensy RX), RX (from Teensy TX) |
| J8, USB cable | 5V, D-, D+, GND |
| A, B, C | motor wires, M3 ring terminals |

The Teensy sketch does not speak the VESC serial language yet. That is a separate piece of code.

## Changing the design

Everything is generated by the scripts in `gen/` (KiCad 7). `design.py` holds every part and connection.

    cd gen
    python3 sch.py ../ffb30l.kicad_sch  # schematic
    python3 route.py                    # finds a path for every track, one to three minutes
    python3 build.py                    # board and design rule check
    python3 export_jlc.py               # JLCPCB files

If you edit the board by hand in KiCad, do not run `build.py` afterwards: it overwrites your work.

The design rule check lists six "courtyards overlap" (the shunt resistors sit 0.4 mm apart on purpose)
and three "solder mask bridge" (the point where the sense track taps the ground side of a shunt).

The firmware is [vedderb/bldc](https://github.com/vedderb/bldc) at commit
`87253a999e5a1b48315ca1260bdeacd83d8dc847` plus the two files in `firmware/`. Put those in
`hwconf/other/ffb30l/` and run `make fw_ffb30l`. It is licensed under GPL-3.0, and so are these two files.
