[← Back to the main README](../../README.md)

# BOM and cost

Parts only (fabrication and assembly labour not included), JLCPCB prices of 2026-12-23
(parts used only in rev 0.1: 2026-11-14), `scripts/bom_cost.py` -> `fab/bom_cost.csv`:

| Boards | Rev 0.1 | Rev 0.6 | Per board (rev 0.6) |
|---|---|---|---|
| 5 | $220.16 | $142.97 | $28.59 |
| 10 | $385.86 | $222.66 | $22.27 |
| 30 | $1004.54 | $529.69 | $17.66 |

Rev 0.6 adds the boot switch (about $0.90 a board at 10 boards, setup fee included). Rev 0.5 adds the plug-in damper (R16 and C28: about $0.45 a board at 10 boards, setup fee included). Rev 0.4 swaps the barometer ($4.38 -> $1.94), and the ICM-45686 got cheaper ($10.22 -> $6.87 at 10):
$27.21 -> $20.92 a board at 10 boards. Rev 0.3 had added the REF3125 ADC reference
($0.88 plus one more extended-part setup fee) and four capacitors over rev 0.2's $25.81.
`scripts/bom_cost.py` reads the current `fab/jlcpcb_bom.csv`.

| Part | Choice | Why |
|---|---|---|
| U1 buck | TI LMR33630ADDAR | as before |
| R16 damper | YAGEO PE1206FRF470R2L ($0.08) | 0.2 ohm, 1 W, 1206; the simulation passes from 0.16 to 0.24 ohm |
| U2 sensor LDO | TI TPS7A2033PDBVR ($0.21) | replaced the LP5907MFX-3.3, out of stock on 2026-12-23. Same SOT-23-5 pinout, 7 µVrms noise, 300 mA, 49k in stock |
| U6 CAN | TI SN65HVD230DR | JLCPCB preferred part: no setup fee |
| U3 IMU | TDK ICM-45686 ($6.87 at 10) | kept in rev 0.4: every cheaper IMU at JLCPCB (ICM-42670-P $1.84, BMI270, ICM-42607, MPU-6500, IIM-42652) is flagged "processing of this component is difficult" (2026-11-27). The ICM-42670-P fits the same pads if that changes |
| U4 baro | Bosch BMP581 ($1.94) | 16k in stock, ArduPilot driver (`AP_Baro_BMP581`), lower noise than the MS5607 it replaced, 2 x 2 mm. JLCPCB rates **every** barometer it stocks "Assembly Difficulty: High" (BMP581, MS5607, MS5611, BMP388, BMP280, DPS368, ICP-20100, LPS22HH), so the BOM tool leaves U4 unticked: tick it to have it placed. The BMP581 is also flagged "processing difficult" (the MS5607 was not) |
| L1 | KOHER MDA5030-6R8M ($0.49) | MPS MPL-AL5050-6R8 also fits the pads ($1.78, 19 in stock) |
| Q1, D3, D5, R2/R3 | 2N7002, red / white LEDs, 51k / 12k | JLCPCB basic parts (no setup fee); 51k/12k gives 5.25 V |

Further savings if wanted: XYECONN clones of the JST GH/SH connectors (about $2 per board).
