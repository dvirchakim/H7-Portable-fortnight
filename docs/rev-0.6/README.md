[← Back to the main README](../../README.md)

# What changed in rev 0.6 (Portenta X8 support, 2026-12-24)

**Never built. Order [rev 0.7](../rev-0.7/README.md) instead:** it adds battery protection.

One board now takes a Portenta H7 or X8, with the same port layout for both. Details: [H7 and X8](../portenta-x8/README.md).

| Item | Change |
|---|---|
| SW1 (new, bottom) | 2-pole DIP switch, DSHP02TSGET (C40735): 1 = BOOT SEL (J2-3), 2 = BOOT (J2-1) |
| R17 (new, top) | 1 k between +3V3 and SW1 |
| J1-67 | tied to GND: microSD card detect on the X8, not connected on the H7 |
| J6, J7 | roles swapped, copper unchanged: **J7 is RC, J6 is the console** on both modules. J7's pins are 5V TX RX GND, where J6's are 5V RX TX GND: wire the receiver cable for J7 |
| Silkscreen | new J6 and J7 names on both sides; "OFF=FLY" beside SW1 |

No existing part or track moved. The copper is recorded in `scripts/r06_x8.py`.

## Copper pour fixes (2026-12-24, after the first JLCPCB order was set up)

**Gerber zips made before 11:00 on 2026-12-24 have a dead short between +5V and GND. Never order them.** That is every zip since
rev 0.3, including commit c69ba6e and the first JLCPCB order, which was cancelled.

![Before and after](pour_fix.png)

*Bottom copper along the top edge, seen through the board from above.*

- **The short:** on B.Cu the +5V pour lay on top of the GND edge ring over 22.7 mm2. Both had the same outline and relied on
  zone priority; KiCad 7.0.2 fills this case wrongly, and its DRC does not compare pours of different priority, so DRC, ERC
  and DFM were all clean. The pour now ends 0.3 mm inside the ring. (F.Cu is filled correctly and still relies on
  priority, because TP7 needs the pour inside the ring; the new check below watches it.)
- **Under the screws:** +5V and GND pours both ran under every screw head, nut and spacer with only solder mask between.
  F.Cu and B.Cu now have no pour within 3.6 mm of the M3 holes and 2.5 mm of the M2 holes.
- Both changes are in `scripts/r06_pour_fix.py`. They only remove copper from the two outer layers; every other Gerber, the drill
  files, the BOM and the CPL draw exactly the same as before.
- **New check:** `scripts/gerber_netcheck.py` rebuilds the wiring from the Gerber zip alone and compares it with `design.py`.
  It fails the old zip and passes the new one.

**Checks:** DRC 0 unconnected, 1 sliver, 2 intended courtyard overlaps and 3 edge GND vias that now meet only the In1 plane; ERC clean; DFM 0 dangers; sockets PASS;
the 81 simulations give the same result as rev 0.5 (D2 runs 2-3 °C warmer since the pour fixes). **SW1 rotation:** JLCPCB's
preview showed it 90 degrees off, so the placement file was corrected (270 to 180). Look at it once more in the
preview: its four legs must sit on the four pads (seen correct on 2026-12-24).

**Via drills:** 278 vias went from 0.2 to 0.3 mm (`scripts/r06_via_drill.py`) to avoid a $37 surcharge. Pads are the same
size; the smallest ring is now 0.075 mm on 64 vias, which JLCPCB's 0.3 mm option allows but `scripts/dfm.py` flags (limit 0.10 mm).
The socket check and the 81 simulations are unchanged by the drill size.
