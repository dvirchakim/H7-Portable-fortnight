[← Back to the main README](../../README.md)

# What changed in rev 0.5 (battery plug-in damper, 2026-12-24)

[Simulation](../simulation/README.md) showed that plugging a 5S or 6S pack straight into the battery pads could ring
past U1's 38 V limit. Rev 0.5 damps it.

| Part | Rev 0.4 | Rev 0.5 |
|---|---|---|
| R16 (new) | - | 0.2 ohm 1 W 1206 (YAGEO PE1206FRF470R2L, C723709), VBAT to VBAT_DAMP |
| C2 | 10 µF on VBAT | 10 µF on VBAT_DAMP |
| C28 (new) | - | 10 µF 50 V on VBAT_DAMP (same part as C1 and C2) |
| C1, R1 | | moved to make room; same nets |

- C1, C2, C28 and R16 stand side by side between D1 and U1 on the bottom. Nothing is taller than the parts already there.
- C1 and C3 stay straight on VBAT, so the buck still has its 10 µF input capacitor and hot-loop capacitor.
- One big capacitor (100 µF 50 V) would damp it as well, but is about 10 mm tall on the side facing the ESC.
- UART1_RX was moved by up to 0.1 mm to pass between C28 and R16.
- The copper is recorded in `scripts/r05_damper.py`.

**Checks:** DRC 0 unconnected with the same 1 sliver and 2 intended courtyard overlaps; ERC clean; DFM 0 dangers;
sockets PASS; placement self-check 0.000 mm; all 12 plug-in simulations pass. Board ID "FC CARRIER R0.5".
C1 and C2 have no silkscreen label (no room).
