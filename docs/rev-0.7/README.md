[← Back to the main README](../../README.md)

# What changed in rev 0.7 (battery protection, 2026-12-24)

Up to rev 0.6 a battery connected the wrong way round would have destroyed the board, and nothing limited the current of a
short circuit. Now both battery inputs, the pads and the ESC cable, pass a fuse and a reverse-battery switch first.

**Build rev 0.7 only.** No earlier revision was ever made, and every Gerber zip made before 11:00 on 2026-12-24 has a short
between +5V and GND ([details](../rev-0.6/README.md)).

![The battery corner of the board, seen from below](battery_input.png)

| Part | Job |
|---|---|
| F1: 4 A fast fuse, 1206 (prosemi 1206FA-4A, C2937379) | opens if something on the board shorts. The board itself draws 1.9 A at most |
| Q2, Q3: P-channel transistors side by side (onsemi NTTFS5116PL, C513050) | conduct when the battery is the right way round, block when it is reversed |
| R18, R19 (10 k) and C29 (100 nF 50 V) | turn Q2 and Q3 on within 1 ms, and hold them off while a reversed pack makes contact |
| TP1, TP2: battery pads | moved from the USB-side corner to the ESC connector, marked "- BAT +". The old pads went straight to the regulator |

## What it covers

- **Reversed battery**, at the pads or at the ESC: the regulator sees 0 V and no current flows. Turn the battery round and the
  board works.
- **Short circuit on the board:** F1 opens for good. Replace it with any 4 A fast 1206 fuse rated 32 V or more.
- **Plug-in:** at most 27 V at the regulator from a 6S pack (limit 38 V), because the current now also passes F1, Q2, Q3 and
  42 mm of track.
- **A failed gate part in flight:** Q2 and Q3 then carry the current through their built-in diodes, so the board stays powered.

It costs $1.46 a board at 10 boards and 0.09 V of battery voltage from 6S (0.2 V from a flat 3S).

## What it does not cover

- **Battery + and - swapped inside the ESC cable** (J10 pins 1 and 2). GND is shared with the signal wires, so current would
  flow back through the motor outputs. Check that cable with a meter before the first use.
- **A flat battery.** There is no cut-off on purpose: it would switch the drone off in the air. Set ArduPilot's battery failsafe.
- **A good pack swapped for a reversed one within 0.3 s**, before the board has discharged.
- **More than 6S**, and the ESC and motors: their current does not pass this board.
- **A short right behind the fuse.** A strong 6S pack could push more current there than F1 can safely break (150 A at 32 V, 300 A at 24 V).
  Shorts at the regulator end stay under 150 A, because 42 mm of thin track is in the way.

Connect the battery in one place only, the ESC cable or the pads. The pads must not feed the ESC through J10.

## Copper away from the board edge

The board is smaller than 70 x 70 mm, so JLCPCB adds break-off strips for assembly. Along a V-cut edge they want 0.4 mm of bare
board ([capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)). The pours ended 0.25 to 0.30 mm from the edge and the
battery pads 0.35 mm, so a groove slightly off its line could have cut into +5V and GND. All copper now keeps 0.45 mm or more
(`scripts/r07_edge.py`), and `gerber_netcheck.py` refuses files that don't.

**Taking the strips off:** hold the board flat right next to the groove and bend the strip, not the board. Bending the board
can crack its ceramic capacitors.

## Checks

DRC 0 unconnected, 2 intended courtyard overlaps and 3 edge vias that meet only one plane; ERC clean (90 symbols, 417 pins, 69
nets); sockets PASS; wiring rebuilt from the Gerbers PASS; placement 0.000 mm for 73 parts; 91 simulations, 8 outside limits
([which ones](../simulation/README.md)). Copper changed only around J10, at the two old pads (`scripts/r07_battery.py`) and along the board edge.

**First power-up:** see the [bring-up list](../verification/README.md#bring-up--production-test), which starts with a reversed
12 V supply limited to 100 mA.
