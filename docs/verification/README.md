[← Back to the main README](../../README.md)

# Must verify before ordering

1. ~~J1/J2 pin-1 orientation vs the H7.~~ **Verified 2026-11-14** against Arduino's own
   Portenta Breakout (ASX00031) Altium layout, which uses the same DF40HC(3.5)-80DS-0.4V(51)
   sockets. All 160 pads land in the same place (0.000 mm difference, measured from J1 towards
   J2, seen from the top), with the same 0.2 x 0.7 mm pads and 43.18 mm spacing. All 57 H7 pins
   this board uses carry the same signal on Arduino's board: +5V on J1-21/32/41/48, +3V3 on
   J2-23/34/43, the GND pins, the UARTs, I2C0, CAN1, the SD card, SWD/reset, SPI1, PWM0-9 and
   A6/A7. Re-check after any footprint change: `scripts/check_sockets.py`.
2. ~~Socket keep-out.~~ **Checked 2026-11-15** against Hirose drawing EDC-337747-51-01 (from hirose.com, not in the repo):
   - Pads match the recommended pattern: 0.2 x 0.7 mm at 0.4 mm pitch, 15.6 mm end to end,
     outer ends 3.78 mm apart and inner ends 2.38 mm apart.
   - Note 2's hatched area is each pad column extended inwards to 0.46 mm off the centre line
     (0.92 MAX). Only the same circuit may have copper there. J1 and J2 have no foreign copper
     there on F.Cu.
   - The `SOCKET_KEEPOUT` rule areas (2.2 x 18.6 mm, no F.Cu tracks, vias or pour) cover all of
     it, plus the 0.92 mm centre strip, so this is stricter than Hirose asks. The only F.Cu
     copper under a socket body is a CURR_SENSE track and a +5V pour edge at J2's short ends,
     beyond the last pad column and outside the hatched area.
   - `scripts/check_sockets.py` now checks this too. A track planted in the hatched area makes
     it fail.
3. **Sensor pinouts (rev 0.4).**
   - **ICM-45686** unchanged (checked against TDK's datasheet in rev 0.2).
   - **U2, TPS7A2033PDBVR** (regulator, replaced the LP5907): pinout checked 2026-12-23 against TI SBVS338H.
   - **BMP581**, checked 2026-11-27 against Bosch BST-BMP581-DS004 rev 1.13 (pin table 28, land pattern
     fig. 32): 1 VDDIO, 2 SCK, 3 VSS, 4 SDI, 5 SDO, 6 CSB, 7 INT, 8/9 VSS, 10 VDD. CSB is tied high for I2C
     and SDO low, which gives address 0x46 ("SDO must not be floating"). INT goes to GND, which Bosch
     allows while the interrupt is disabled, and ArduPilot's driver never enables it.
     - The footprint (`fc:Bosch_LGA-10_2x2mm_P0.5mm_BMP581`) uses Bosch's rows 1.525 mm apart, pads
       25 µm larger than the package on the outer ends, and keeps the 0.2 mm gaps.
     - Pin 1 and the pad order match JLCPCB's footprint for C5362283, so its rotation correction is 0.
     - Bosch asks for no tracks or vias under the body: the `U4_KEEPOUT` rule area covers the middle,
       and every pad leaves outwards.
     - Bosch asks for no solder mask under the body: the footprint opens the mask there.
     - C14 (100 nF) sits on the VDD / VDDIO corner.
   - *Rev 0.3, now replaced:* ~~MS5607~~
   **checked 2026-11-14** against TE's MS5607-02BA03 datasheet (06/2017):
   - Pins match (1 VDD, 2 PS, 3 GND, 4/5 CSB, 6 SDO, 7 SDA, 8 SCLK), and pin 1 sits in the same
     corner as TE's top view.
   - PS is tied high, which selects I2C. CSB is tied high rather than left open (TE says never
     leave it open), which gives address 0x76. SDO is unused in I2C mode.
   - Our pads (0.95 x 0.55 mm at ±1.075 mm) cover the package's 0.9 x 0.5 mm pads, slightly
     smaller than TE's suggested 1.1 x 0.6 mm at ±1.1 mm.
   - Two fixes. U4 is rotated 180° so no track or via passes between its pads (TE: "reserved
     area, do not route tracks between pads"), held by a `U4_KEEPOUT` rule area. The 100 nF cap
     C14 moved next to VDD (about 1 mm pad gap, was 4 mm), as TE asks.
4. ~~V_SDCARD (J1-72)~~ **Checked 2026-11-15** against Arduino's Portenta Breakout schematic
   (ASX00031 rev 1.3, sheets 1, 2 and 5):
   - On the Breakout, the H7's VSD pin (J1-72) is the card's only supply: VSD, then R1 (0 Ω),
     then card VDD, with 100 nF (C2) at the card. So VSD is an SD-card supply the H7 puts out.
   - This board powers the card from +3V3 instead (the H7's VCC output, J2-23/34/43) and leaves
     VSD open. That is safe and works whether or not firmware turns VSD on. The card can't be
     power-cycled by software, which a drone logger doesn't need.
   - **Never fit R11.** It would tie the H7's VSD output straight to +3V3, putting two
     regulators in parallel. It is not a way to switch the card to VSD. (The earlier note that
     this matched Arduino's carriers was wrong.)
   - C21 (100 nF) and C22 (10 µF) sit about 15 mm from the card's VDD pin, at the far end of the
     socket. Arduino puts its 100 nF at the card, so **C23 (100 nF, added 2026-11-15)** now does
     the same. It is on the top side at (66.9, 21.1), 0.5 mm from the +3V3 via that drops
     straight to J11-4, about 3 mm of copper in all. Nothing can go beside the pin on the bottom,
     because the card slides in under the board there.
5. ~~microSD pads~~ **Checked 2026-11-14** against Molex drawing SD-104031-001 (recommended PCB
   layout, ±0.05 mm). Our footprint is Molex's layout turned 180°, which is fine.
   - **Signal pads:** sizes and positions match (7 × 0.85 and 1 × 0.75 mm, 1.1 mm pitch). Contact
     No.1 = T1 (DAT2) is the one 3.105 mm from the centre on the card-detect side. Nets match the
     microSD pin map: 1 D2, 2 D3, 3 CMD, 4 VDD, 5 CLK, 6 VSS, 7 D0, 8 D1.
   - **Card-detect pads 9/10 and shell pads G1–G4 (our pad 11):** sizes and offsets from Molex's
     product line all match. Card detect is unused: pad 9 is open and pad 10 is on GND, which is
     harmless.
   - **Slot:** it opens towards the right-hand board edge, about 3.3 mm in from the edge, under
     the board. The path is clear of parts, but the card is pushed with a fingernail.
6. ~~M3 nuts vs the H7 edge~~ **Checked 2026-11-15.** The four M3 holes (30.5 mm pattern) are
   2.55 mm outside the H7's long edges. The H7 covers x 0.98–67.02, y 7.30–32.70, and its
   underside is 3.5 mm above the carrier.
   - On both sides, the nearest part courtyard is at least 3.9 mm from each hole's centre. So
     M3 hex nuts, hex standoffs (5.5 mm across flats, 6.35 mm across corners) and rubber
     grommets up to about 7.5 mm across all sit flat.
   - **Top side:** hardware reaches up to 0.65 mm under the H7's edge, so everything on top,
     including the screw tip, must stay **under 3.5 mm tall**. A standard M3 nut (2.4 mm) or a
     thin one (1.8 mm) is fine. A standoff going up is not: it would hit the H7.
   - **Copper under the hardware (2026-12-24):** none under M3 nuts and standoffs, only GND under M2 screw heads and nuts. Signal
     tracks start 3.2 mm from the M3 hole centres, so use nylon washers rather than wider metal ones.
   - So the carrier is the top board of a stack: standoffs go below it only.
7. ~~Schematic ERC~~ **Checked 2026-11-15** with `scripts/erc.py`. KiCad 7's command line has no
   ERC, and the GUI would pop windows.
   - The generated schematic only has passive pins and labels on pin ends, so the ERC checks
     that can fire on it are checked directly: pins not connected, dangling labels or flags,
     single-pin nets, duplicate references, and symbols that differ from `fc.kicad_sym`.
   - The script also compares every pad's net, value, footprint and schematic link with the PCB.
   - **Result: 0 violations** (rev 0.7, re-run 2026-12-24). 90 symbols, 417 pins, 69 nets and 108 no-connect flags, and
     the schematic and PCB agree pad for pad. A planted fault (one missing no-connect flag and
     one renamed label) is caught.
   - The check found that U4 and C14 had lost their schematic link, which is now fixed, and
     `swap_fp.py` now keeps the link.
   - IC pins left open, reviewed by hand: U1 PG, U2 NC, U3 RESV and INT2,
     U5 INT and DRDY (U5 not fitted), and U6 VREF. All are allowed open by their datasheets.
8. **Bottom-side rotations: confirm in JLCPCB's preview.** The CPL uses
   rotation = 180 − KiCad rotation + JLC footprint offset, viewed from the bottom.
   - The only report from someone who actually looked at JLCPCB's preview with a bottom part at
     90° (kicad-jlcpcb-tools issue #159) matches this rule. The opposite rule (KiCad − 180)
     comes from a 2025 report whose preview "looked messed up".
   - For every bottom part except **U6** (SOIC-8, offset 270) and **J11** (microSD, KiCad
     rotation 90), all the candidate rules give the same answer, so only those two can be wrong.
   - In the preview, described in top-view terms (left = regulator edge, where the module's USB is; right = microSD
     edge, "J5 edge" = y 0):
     - **U1, U2, U6:** pin 1 is at the corner nearest the left edge and away from the J5 edge.
     - **Q1:** gate (pin 1) on the left, drain alone towards the J5 edge.
     - **D1, D2, D4:** cathode band towards the left edge.
     - **Q2, Q3 (rev 0.7):** the four separate legs point towards the J5 edge, the big tab towards the ESC connector's edge,
       pin 1 at the corner nearest the left edge.
     - **J11:** card slot opening towards the right edge.
     - If U6 or J11 shows 180° off, add 180 to that line of `fab/jlcpcb_cpl.csv`.
9. ~~Power stage hand review~~ **Done 2026-11-15**, against TI's LMR33630 layout guidance.
   - **Schematic:** pinout, VCC 1 µF, BOOT 100 nF and the EN pull-up are right. FB 51k/12k
     gives 5.25 V, about 4.85 V after D2, inside the H7's 4.1–6 V.
   - **Input caps:** the 100 nF hot-loop cap C3 sits 1.9 mm from VIN/PGND. The 10 µF cap C1
     is about 6 mm away through the inner layer, which is acceptable at 400 kHz.
   - **Fixed:**
     - U1's exposed pad had **no thermal vias**. It now has 4 GND vias, 0.3 mm drill (0.2 mm before 2026-12-24), into the
       In1 ground plane. The top row would hit the inner-layer battery track.
     - Power tracks were 0.5 mm and are now widened wherever clearance allows, checked against
       the exact pad outlines (`scripts/power_copper.py`):
       - switch node 0.65 mm (limited by U1's exposed-pad corner; a GND via was moved 0.45 mm to
         make room)
       - buck output 0.81 mm average
       - +5V through D2 0.92 mm
       - battery feed 0.9 mm on the bottom and 0.8 mm on the inner main path. Inner tracks are
         capped at 0.8 mm, because wider ones leave slivers in the +5V plane.
       - The EN and battery-sense branches stay at 0.5 mm, since they carry almost no current.
   - **Rating: 5 V at 2 A continuous from 4–6S, about 1.5 A from 3S, 3 A peaks** (the README
     used to say 3 A).
     - D2 (SS34, SMA) drops about 0.45 V and dissipates about 0.9 W at 2 A.
     - The switch node (0.65 mm, 1 oz outer) carries about 2.4 A for a 20 °C rise.
     - The weakest link is the inner battery track (half-ounce copper): 42 mm at 0.5 mm wide from Q2 and Q3 to the regulator,
       then 0.8 mm. At 2 A out it carries about 0.5 A from 6S but about 1.3 A from a flat 3S pack, so 3S is derated.
       Since rev 0.7 all battery current takes this way; it warms by 4.4 °C at the 3S rating, 18 °C at a 3 A peak.
     - For more current, use a bigger Schottky or an ideal-diode controller, and 1 oz inner
       copper, in the next revision.
   - TVS D1 (SMBJ26A) clamps at up to 42 V at its full pulse current, above U1's 38 V absolute
     maximum. A lower TVS would conduct on a full 6S pack (25.2 V). **Simulated 2026-12-24:** the
     input ceramics alone do not absorb a plug-in spike, they cause it. Rev 0.5 added a damper (R16 with
     C2 and C28), and with the protection of rev 0.7 a 6S plug-in stays at 27 V or less. See [Simulation](../simulation/README.md).
   - **Rip-up routes:** UART1 and M1–M4 are DRC-clean and fine at their speeds.
     - UART1 runs 58 mm on In2 (the +5V plane), which cuts slots in the bottom layer's
       reference plane.
     - The motor lines cross 4–5.5 mm of plane gaps each (11–14 % of their length), which is
       harmless at ESC/DShot speeds.
     - The real cost is the SD-card lines. SDC_CLK runs 20 mm over gaps. That is in the
       next-revision EMI list (move UART1 off In2, then re-route the SD bus over solid plane).

10. **Wiring rebuilt from the factory files: done 2026-12-24, and it found a +5V to GND short** in every zip made before then
    (see [rev 0.6](../rev-0.6/README.md)). `python scripts/gerber_netcheck.py` reads only the Gerber and drill files, joins the
    copper through the plated holes and compares all 417 pads and 69 nets with `design.py`. It also checks the gaps
    between nets, hole rings, hole sizes, mask openings, paste, copper under the screws and copper near the board edge.
    - **Result on the current zip: PASS.** Smallest gap 0.11 mm, smallest hole ring 0.073 mm (JLCPCB's 0.3 mm option: 0.075).
    - `--selftest` plants a short, an open, copper at the edge and a missing mask opening; all four are caught.
    - **Run it on every zip before uploading.** KiCad 7's DRC cannot see pours of different priority overlapping.
11. **Pin and part cross-check, 2026-12-24.** All 37 BOM part numbers match JLCPCB's own part descriptions (value, voltage, package;
    R2 51 k and R3 12 k set 5.25 V). Pinouts read again from the makers: TI LMR33630 (DDA), TPS7A20 (DBV), SN65HVD230 (D),
    REF31xx (DBZ); TDK DS-000577 for the ICM-45686; Bosch DS004-13 for the BMP581. The 2N7002 and microSD pins match KiCad's library.
    All 63 module pins used (J1-67, J2-1 and J2-3 included) carry the same signal on Arduino's Portenta Breakout.
12. **Battery protection (rev 0.7), 2026-12-24.** Q2 and Q3 (onsemi NTTFS5116PL, data sheet rev 3): pins 1-3 source, 4 gate, 5-8 and
    tab drain. The drain faces the battery and the source the board, so their built-in diode points towards the board.
    - **Pin order:** seen from above, onsemi's drawing counts 1 to 4 from left to right along the lower edge, and so does JLCPCB's
      footprint. The first draft of ours was mirrored; the comparison with JLCPCB's footprint caught it. Repeat it for every new part.
    - **Limits:** gate at most 13 V (limit 20 V), 58 V across a blocking transistor while the leads ring (limit 60 V, and they are
      rated to absorb far more than this surge), 69 A each at plug-in (limit 76 A for 10 µs).

## Bring-up / production test

1. Unpowered: no short between the BAT+ pad, VBAT (C1), +5V, +3V3, +3V3_SENS and GND. F1 reads under 0.1 ohm.
2. **Reversed supply first:** 12 V, 100 mA limit, + on the "-" pad and - on the "+" pad, no module fitted. The current must be 0
   and VBAT (C1) must stay at 0 V.
3. Right way round, 12 V, 100 mA limit, no module fitted: VBAT within 0.1 V of the supply (0.6 V lower means Q2 and Q3 do not switch on), +5V_BUCK about 5.25 V,
   +5V about 4.9 V (after the SS34), +3V3_SENS 3.3 V; note the idle current.
4. Plug-in test: scope VBAT at U1 while plugging in a 3S, then a 6S pack. Expect 27 V or less, and R16 still 0.2 ohm
   after 20 plug-ins.
5. SW1: both OFF, J2-1 and J2-3 not at 3.3 V; each pole ON, its pin reads 2.75 V or more with a module fitted.
6. H7 fitted: SWD connects; I2C scan finds the BMP581 at 0x46 (CHIP_ID 0x50); IMU WHO_AM_I over SPI; microSD
   write/read; CAN loopback with a second node; UART loopbacks; PWM outputs on a scope;
   calibrate VBAT_SENSE; buzzer and both LEDs.
