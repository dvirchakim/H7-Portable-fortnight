[← Back to the main README](../../README.md)

# Silkscreen

All text is 1.0 mm / 0.16 mm stroke (0.8 mm where it is tight), clear of pads, holes (vias included), parts and the edge.
Test pads carry their function; connectors their name and reference; the 2 x 3 pad block
(S5 S6 LED / BUZ +5V GND) has each label right above its pad. The battery pads are marked "- BAT +" with larger signs.

A part label is only printed if it sits nearer to its own part than to any other. These have no room for one: C2, C4, C5, C7,
C19, C20, C28, C29, D3, F1, R1, R9, R12, R14, R18. Find them by position in `bom_placement.csv`.
The bottom carries the board ID and a 10.9 mm QR code for https://github.com/dvirchakim
(`scripts/qr.py`), decode-checked from the finished board.
