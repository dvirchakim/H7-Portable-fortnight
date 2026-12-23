[← Back to the main README](../../README.md)

# Simulation tests (rev 0.5, 2026-12-24)

81 tests on the board's real copper and part values, run with `python scripts/sim/run_all.py` (about a
minute; uses the ngspice engine inside KiCad 7). 74 are within limits and 7 are outside (items 2 to 4 below). All results are in
`out/sim/summary.txt`. **These are models, not measurements:** nothing here has been checked on a built board.

## What to act on

1. **Fixed in rev 0.5: battery plug-in spike.** On rev 0.4 a 5S or 6S pack plugged straight into the battery pads
   made the lead inductance ring with the ceramic input capacitors, past U1's 38 V absolute maximum for 1-4 µs. The
   TVS (D1) is too soft to stop it. C2 and C28 now sit behind R16 (0.2 ohm), which absorbs the ringing.
   - It works for any pack from 3S to 6S, straight to the pads or through an ESC, with no hand-soldered capacitor.
   - Why not one big capacitor: a 100 µF 50 V can damps as well, but is about 10 mm tall on the side facing the ESC.
   - **To confirm:** R16 takes a pulse of about 7 mJ in a few µs at each 6S plug-in. YAGEO's pulse limits for it could
     not be read, so check its resistance after a series of plug-ins on the first board.
2. **2 A continuous needs moving air when it is hot.** In still air at 45 °C, D2 reaches about 136 °C and the IMU
   about 83 °C (its limit is 85 °C). In still air at 45 °C, stay at or below 1.5 A.
3. **3 A is for short peaks only.** The coil current peaks at 3.6-3.9 A, above L1's 3.5 A saturation rating, and
   at 6S it passes U1's lowest guaranteed current limit (3.85 A).
4. **Keep the SD and IMU pins at ArduPilot's default drive speed (`SPEED_MEDIUM`).** At `SPEED_HIGH` both clocks
   overshoot by more than 1 V.

![Battery plug-in and load step](power.png)

Random set-ups, pack straight to the pads (300 each: leads, contacts, capacitor loss, TVS and R16 spread):

| Pack | Rev 0.4: over 38 V | Worst peak | Rev 0.5: over 38 V | Worst peak |
|---|---|---|---|---|
| 4S | 1 % | 41 V | **0 %** | 23 V |
| 5S | 27 % | 52 V | **0 %** | 29 V |
| 6S | 65 % | 64 V | **0 %** | 35 V |

The percentages describe the assumed spread of set-ups, not a failure rate.

## What passed

| Area | Result |
|---|---|
| 5 V converter | 5.26 V, ripple 21 mV or less; set point 5.09-5.42 V over tolerance; start-up overshoot 15 mV |
| Load steps | +5V stays at 4.57 V or more on a 1 to 3 A step (the H7 needs 4.1 V) |
| +5V and GND copper | at most 13 mV lost to any port |
| Battery track from J10 | 140 mV and 4.5 °C self-heating at the 3S rating (1.5 A out); only 20 mV from the TP1 pad |
| microSD at 50 MHz | clean levels; write margins 0.9 ns set-up, 5 ns hold; reads need the SDMMC delay block |
| IMU SPI at 16 MHz | clean, 12 ns of read margin |
| DShot600 through 15 cm of wire | settled in 13 ns |
| I2C | 171 ns rise with a GPS on a 30 cm cable (400 kHz limit 300 ns); use 100 kHz with a second long cable |
| CAN 1 Mbit/s, 2 m bus | good levels with both ends or only this board terminated |
| Battery reading | within 2 % before calibration; 2.29 V at the pin on a full 6S |
| Buzzer | Q1 sees 5.8 V at switch-off thanks to D4 |

![Bottom-side temperature](thermal.png)

## How far to trust it

- **Checks on the models:** ngspice matches an RC circuit's exact answer; the copper solver matches a plain strip to
  0.4 %; track impedance is within 10 % of the textbook formula; refining the thermal mesh moves U1 and D2 by about 1 °C.
- **Converter:** TI does not publish the control loop, so it is fitted to TI's measured 1 to 3 A load step
  (LMR33630 datasheet fig. 9-24: about 170 mV; model 166 mV). Losses come from TI's efficiency curves.
- **Assumed, not from a datasheet:** how much the 10 µF capacitors lose with voltage (45 % left at 25 V), the TVS
  and SS34 curves (standard values), pack and lead inductance, H7 pin impedance, 40 mm of track on the H7
  module, card and IMU timing, and air cooling (10 W/m²K still, 25 moving).
- **Left out:** heat from the H7 module (real temperatures will be higher), radiated emissions, vibration and firmware.
- **First bench check:** scope U1's input while plugging in a pack through a current-limited or low-voltage step
  first, then measure D2 and U1 at 1, 1.5 and 2 A.
