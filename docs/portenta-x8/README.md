[← Back to the main README](../../README.md)

# Using a Portenta X8 on this carrier (rev 0.6)

The same board takes a Portenta H7 or a Portenta X8. Outline, mounting holes and connectors are identical
(66.04 × 25.40 mm, connectors 17.15 mm from the USB edge and 43.18 mm apart), so nothing on the carrier changes
except the boot switch. **The wiring is compatible; the flight software is not:** the ArduPilot port in
[firmware](../firmware/) is for the H7 only (see [Software](#software)). Nothing here has been tested on a built board.

## The boot switch (SW1, bottom side)

Same job as the BOOT switch on Arduino's Max Carrier and Breakout. **Both OFF to fly.** There is no "H7 or X8"
setting: the switch only matters when you flash the module.

| SW1 | Pin | Portenta H7 | Portenta X8 |
|---|---|---|---|
| 1 = BOOT SEL | J2-3 | not used, leave OFF | OFF: start from eMMC. ON: start from microSD |
| 2 = BOOT | J2-1 | ON: ROM bootloader (DFU) | ON: USB flashing mode |

To flash an X8: battery off, both ON, connect USB, flash, both OFF, restart. Arduino's Max Carrier manual names only
BOOT SEL for this, but the X8 schematic (V4.5) shows that BOOT selects USB flashing, so set both.

R17 (1 k) is an addition to Arduino's circuit: a switch left ON cannot short the 3.3 V rail through a pin that
firmware drives low. The module still sees 2.75 V or more.

## What each port becomes

The X8 has two processors. Linux runs on the i.MX 8M Mini; a separate STM32H747 handles motors, ADC, CAN and GPIO.

| On the carrier | H7 | X8 processor | X8 name |
|---|---|---|---|
| J5 TELEM1 | UART1 | Linux | `/dev/ttymxc1` (UART2) |
| J4 GPS | UART0 | STM32 | `/dev/ttyX0` (PD5 / PD6) |
| **J6 RC** | UART2 | Linux | **`/dev/ttymxc2`, the boot console: do not connect a receiver** |
| **J7 UART3** | UART3 | Linux | `/dev/ttymxc3` (UART4): **put the RC receiver here** |
| IMU (SPI) | SPI1 | Linux | ECSPI1 |
| Barometer, compass (I2C) | I2C0 | Linux | `/dev/i2c-2` (I2C3) |
| IMU interrupt, status LED | PD4, PD5 | STM32 | PF3, PF4 (GPIO 162, 163) |
| microSD | SDMMC2 | Linux | `/dev/mmcblk1` |
| CAN | FDCAN1 | STM32 | `can1` (FDCAN2) |
| M1, M2, M3, M4 | PK1, PJ11, PC6, PC7 | STM32 | PD15, PA11, PA9, PA10 |
| ESC telemetry | PA8 | STM32 | PC7 (also USART6 RX) |
| LED strip, S5, S6, buzzer | PJ10, PH6, PH15, PJ7 | STM32 | PC9 (tied to PA12), PC8, PA8, PC6 |
| Battery, current | PA4, PA6 | STM32 | A6 = PF9, A7 = PF5 |

- **Why not RC on J6:** the X8's bootloader listens there. Bytes from a receiver can stop Linux from starting.
- **LED strip:** use PC9 (TIM3 or TIM8 channel 4) and leave PA12 as an input; the X8 joins the two pins.
- The 2.5 V ADC reference works on both: each module only pulls that pin up weakly (100 k).
- TP9 and TP10 (SWDIO, SWCLK) reach the i.MX JTAG pins on the X8, not the STM32. TP11 acts as the X8's power button.

## Differences to plan for

- **microSD is always reported as present** (card detect, J1-67, is tied to GND). Insert the card before power-up and
  do not swap it while running. Card speed stays at the 3.3 V modes, as in Arduino's own overlay.
- **Heat:** the X8 uses more power than the H7, and its main processor sits on the underside, close above the IMU. The
  thermal simulation does not include this. Give the module airflow and watch the IMU temperature (limit 85 °C).
- **Supply:** the 5 V rail is inside the X8's 4.1-6 V range. Arduino's datasheet gives no maximum power figure, so
  measure it. Stay within [1.5 A in still hot air](../simulation/README.md), including everything on the ports.

## Software

- **There is no ArduPilot build for this board with an X8.** The motors hang on the STM32 while the IMU hangs on
  Linux, so it needs its own port: ArduPilot for Linux plus motor output through the STM32, or custom M4 firmware.
- To enable the ports with Arduino's stock overlays, set these in the X8's boot environment (names checked in Arduino's
  source, not tried):

```
carrier_custom=1
overlays=ov_som_lbee5kl1dx ov_som_x8h7 ov_carrier_breakout_uart1 ov_carrier_breakout_uart3 ov_carrier_breakout_spi1 ov_carrier_breakout_sdc
```

- `ov_carrier_breakout_spi1` limits the IMU bus to 1 MHz. A flight build needs its own overlay with a higher speed.

## Sources

Arduino's X8 schematic V4.5, X8 pinout and datasheet (ABX00049), Breakout schematic V1.3 (ASX00031), H7 schematic
(ABX00042), Max Carrier manual, the X8 device tree in `arduino/meta-partner-arduino`, and the X8 pin table in
`arduino/ArduinoCore-mbed`. The X8 pinout PDF lists the console UART on the same processor pins as the IMU's SPI bus;
the device tree and the schematic show separate pins, so there is no conflict.
