[← Back to the main README](../../README.md)

# What changed in rev 0.6 (Portenta X8 support, 2026-12-24)

The carrier now takes a Portenta H7 or X8. How to use it: [Portenta X8](../portenta-x8/README.md).

| Item | Change |
|---|---|
| SW1 (new, bottom) | 2-pole DIP switch, DSHP02TSGET (C40735): 1 = BOOT SEL (J2-3), 2 = BOOT (J2-1) |
| R17 (new, top) | 1 k between +3V3 and SW1 |
| J1-67 | tied to GND: microSD card detect on the X8, not connected on the H7 |
| Silkscreen | "OFF=FLY" beside SW1; J7 marked "UART3/RC X8" on the bottom |

No existing part or track moved. The copper is recorded in `scripts/r06_x8.py`.

**Checks:** DRC 0 unconnected, same 1 sliver and 2 intended courtyard overlaps; ERC clean; DFM 0 dangers; sockets PASS;
the 81 simulations give the same result as rev 0.5. **To check when ordering:** SW1's rotation was not compared with
JLCPCB's own footprint (it could not be read). Look at it in the placement preview; upside down is harmless, sideways
is not.
