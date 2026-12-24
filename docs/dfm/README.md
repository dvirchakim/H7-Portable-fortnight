[← Back to the main README](../../README.md)

# DFM (JLCDFM)

`scripts/dfm.py` repeats JLCDFM's measurements with its limits (it measures rounded pads as
rectangles and also checks gaps within one net, as JLCDFM does) -> `out/dfm.rpt`.

- **Danger: 0 in the copper and silkscreen.** The last one, an SDC_D0 trace passing a corner of U2's +5V pad at 0.084 mm by the
  rectangle measure, was fixed on 2026-11-24 by moving the trace's jog away from the pad corner.
- **Via rings:** 63 vias have a 0.075 mm ring, which the script flags (limit 0.10 mm) but JLCPCB's "0.3mm/(0.4/0.45mm)" via
  option allows. The other 215 small vias have 0.10 mm.
- Warnings: 86 copper spacings between 0.10 and 0.15 mm (mostly tight escapes at the 0.4 mm-pitch
  sockets). Silkscreen: none.
- **Board edge:** copper keeps 0.45 mm or more (JLCPCB: 0.2 mm for a milled edge, 0.4 mm for a V-cut one). Checked by
  `scripts/gerber_netcheck.py`.
