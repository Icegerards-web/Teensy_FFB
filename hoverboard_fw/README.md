# Firmware for the hoverboard mainboard

- `ffb-wheel-config.patch`: our settings for
  [EFeru/hoverboard-firmware-hack-FOC](https://github.com/EFeru/hoverboard-firmware-hack-FOC),
  made against commit `4f141cb` (July 2026). Torque mode, left motor only,
  serial control on the left sensor cable, no input rate limit or filter,
  0.1 s serial timeout. The table in `docs/hoverboard-esc.md` explains each line.
- `hover-ffb-4f141cb.bin`: that source + patch, built with `make`
  (arm-none-eabi-gcc 13.2). For boards with an STM32F103RCT6 or GD32F103RCT6.
  Flash it to address 0x08000000.

The firmware is GPL-3.0 licensed; its source is the upstream commit above plus
this patch.
