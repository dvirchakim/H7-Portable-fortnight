[← Back to the main README](../../README.md)

# Ordering from JLCPCB

| Upload | File |
|---|---|
| Gerbers + drill | `fab/portenta_drone_fc_gerbers.zip` |
| BOM | `fab/jlcpcb_bom.csv` |
| Placement (CPL) | `fab/jlcpcb_cpl.csv` |

**Before every upload run `python scripts/gerber_netcheck.py`; it must say PASS.** Order **rev 0.7** or later: Gerber zips made before
11:00 on 2026-12-24 have +5V shorted to GND ([details](../rev-0.6/README.md)), and rev 0.6 has no battery protection.
An old quote that JLCONE reopens still holds the old files: start a new one and upload all three.

**PCB:** 4 layers (6 would cost more even with its own $35 coupon: $32 instead of $8 for 5 boards, 7-8 days instead of 3, only one coupon per order, and a new layout), 68 x 40 mm, 1.6 mm, 1 oz outer / 0.5 oz inner, default stackup
(JLC04161H-7628). **Dark solder mask with white silkscreen** (the QR code prints its light
squares). ENIG recommended for the 0.4 mm-pitch sockets and LGA sensors (HASL lead-free works).
Smallest features: 0.127 mm track/space, 0.45–0.50 mm vias with 0.3 mm drill (0.2 mm drills
added $37 to a 5-board quote on 2026-12-24; choose "0.3mm/(0.4/0.45mm)" in the order form).

**Cheapest options (JLCONE quote, 2026-12-24):** green, OSP finish (flat, no charge; ENIG was +$16.90, black +$8),
FedEx ($30.59 with 2 or 5 boards assembled; DHL was $115.58 and is preselected, also after each re-upload or quantity change).
Total for 5 boards with 2 assembled, incl. FedEx: **$222.84 for rev 0.7**, $202.84 after the $20 assembly coupon (chosen on the payment page).
Rev 0.6 was $215.50 before the coupon, and $284.35 with 5 assembled.

**Assembly:** Standard PCBA, both sides. JLCPCB adds break-off strips round the board (78 x 70 mm in all) and leaves them on unless
"Depanel boards & edge rail" is chosen; [how to take them off](../rev-0.7/README.md#copper-away-from-the-board-edge).
- **U4 (BMP581 barometer) shows unticked in JLCPCB's BOM tool. Tick it.** JLCPCB rates every
  barometer it stocks "Assembly Difficulty: High" and leaves those lines unticked by default; the
  part is in stock (16k, 2026-11-27). The BMP581 is also flagged "processing difficult" and is a
  Standard-PCBA-only part, which this order is anyway.
- **Re-check stock just before ordering**, thinnest first (counts of 2026-12-23):
  - **U3 (ICM-45686, C22459454): 135 on 2026-12-24** (207 the day before).
  - **J1/J2 sockets (C3641790): 1,274 on 2026-12-24**, at $1.42 each for 10 or more. JLCPCB had none in November, so
    consigning is no longer needed.
  - **L1 (C2847478): 2,258.** New in rev 0.7 (2026-12-24): Q2/Q3 (C513050) 6,485, F1 (C2937379) 7,808. Every other part has 10,000 or more.
- **If the sockets run out again, consign them.** Mouser and Digi-Key listed the same
  DF40HC(3.5)-80DS-0.4V(51) at about $2.51 each (search snapshots of 2026-11-24; confirm on their
  pages): buy 2 per board plus 2 spares and ship them to JLCPCB through Parts Manager -> Consign parts.
  Nothing else in JLCPCB's stock substitutes (DF40C-80DS mates at 1.5 mm, too low). JLCPCB's
  global-sourcing quote (2026-11-16) was $0.71 each but **145 business days** lead time.
- R11, U5 and C15 (U5's capacitor) are deliberately not fitted. The list lives in `scripts/design.py` (`DNP`). Test pads, the CAN jumper JP1, fiducials and holes are
  not parts. The Portenta H7 itself is not in the order.
- In JLCPCB's placement preview, check the bottom-side polarised parts against [verification item 8](../verification/README.md), especially **U6 and J11**, the only parts where the bottom-rotation
  conventions disagree, and **Q2 and Q3** (new in rev 0.7).
