"""JLCPCB assembly files from bom_placement.csv and the kicad-cli position export.

  kicad-cli pcb export pos -o fab/pos_raw.csv --format csv --units mm --side both portenta_drone_fc.kicad_pcb
  python scripts/jlc.py        -> fab/jlcpcb_bom.csv   (then scripts/jlc_place.py -> fab/jlcpcb_cpl.csv)

LCSC numbers below were looked up in JLCPCB's parts library on 2026-11-13 (stock noted then).
"""
import os
import sys
import csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_PREFIX = ('TP', 'H', 'JP', 'FID')   # pads, holes, solder jumper, fiducials: nothing to place
DNP = set(D.DNP)                         # not fitted: see design.py
MPN_BY_FP = {                            # parts whose MPN is implied by the footprint
    'JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal': 'SM04B-GHS-TB',
    'JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal': 'SM06B-GHS-TB',
    'JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal': 'SM08B-SRSS-TB',
}

LCSC = {                                 # BOM comment -> LCSC part (all prices / stock re-checked 2026-12-23 / 24)
    # basic parts (no setup fee)
    '100n': 'C1525', '1u': 'C52923', '2.2u': 'C12530', '10u': 'C15850', '22u 25V': 'C45783',   # Samsung CL21A226MAQNNNE, 25 V X5R
    '100n 50V': 'C14663', '10u 50V': 'C13585', 'CL05B104KB54PNC': 'C307331',   # the last one: 100n 50 V in 0402
    '1k': 'C11702', '2.2k': 'C25879', '10k': 'C25744', '10k 1%': 'C25744', '100k': 'C25741',
    '100k 1%': 'C25741', '120R': 'C25079', '51k 1%': 'C25794', '12k 1%': 'C25752',
    '0R': 'C17168',
    'SS34': 'C8678', '1N4148W': 'C81598', '2N7002': 'C8545', 'RED': 'C2286', 'WHITE': 'C2290',
    # preferred extended (no setup fee)
    'SN65HVD230DR': 'C12084',
    # extended (setup fee per unique part)
    'SMBJ26A': 'C123820', 'LMR33630ADDAR': 'C841384', 'TPS7A2033PDBVR': 'C2862740',   # TI LDO, 48.9k in stock 2026-12-23
                                             # (replaced the pin-identical LP5907MFX-3.3 C80670: 0 in stock)
    'ICM-45686': 'C22459454',                # TDK IMU, not flagged by JLCPCB. Every cheaper IMU there is flagged
                                             # 'processing difficult' (checked 2026-11-27: ICM-42670-P C3288646 $1.84
                                             #  fits the same pads; BMI270, ICM-42607, MPU-6500, IIM-42652 ...);
                                             #  ICM-42688-P C1850418 is $25, 11 in stock; cheap '42688' = HXY copies
    'PE1206FRF470R2L': 'C723709',            # YAGEO 0.2 ohm 1 W 1206, plug-in damper (19.5k in stock 2026-12-24)
    '1206FA-4A': 'C2937379',                 # prosemi 4 A 72 V fast fuse, melting I2t 1.745 A2s, opens up to 150 A at 32 V (7.8k in
                                             #  stock 2026-12-24); same size: Littelfuse 0466004.NRHF C187596, 32 V, 50 A
    'NTTFS5116PLTAG': 'C513050',             # onsemi P-channel -60 V 52 mohm, reverse-battery pair (6.5k in stock 2026-12-24)
    'DSHP02TSGET': 'C40735',                 # 2-pole DIP switch (10.1k in stock 2026-12-24)
    'REF3125AIDBZR': 'C33297',               # TI 2.5 V series reference for ADC VREF+ (29.9k in stock 2026-11-15)
    'BMP581': 'C5362283',                    # Bosch barometer (R0.4, replaced the TE MS5607 C97627 on cost). JLCPCB
                                             #  rates every barometer it stocks 'Assembly Difficulty: High' (BMP581,
                                             #  MS5607, MS5611, BMP388, DPS368, ICP-20100 ... checked 2026-11-27): the
                                             #  BOM tool leaves the line unticked until you tick it. The BMP581 is
                                             #  also 'processing difficult' (componentProductType 2), the MS5607 not
    'MDA5030-6R8M': 'C2847478',              # KOHER 6.8 uH (MPS MPL-AL5050-6R8 C3224327 also fits: $1.78, 19 in stock)
    '104031-0811': 'C585350', 'SM04B-GHS-TB': 'C189895', 'SM06B-GHS-TB': 'C133065', 'SM08B-SRSS-TB': 'C160407',
    'DF40HC(3.5)-80DS-0.4V(51)': 'C3641790', # 1280 in stock 2026-12-23 (was 0 in November): re-check, else consign
}

parts = list(csv.DictReader(open(os.path.join(ROOT, 'bom_placement.csv'), encoding='utf8')))
keep = [p for p in parts if not p['Ref'].startswith(SKIP_PREFIX) and p['Ref'] not in DNP]
groups = {}
for p in keep:
    fp = p['Footprint'].split(':')[-1]
    mpn = p['MPN'] or MPN_BY_FP.get(fp, '')
    comment = mpn if mpn else p['Value']
    if fp.startswith('JST_'):
        comment = mpn
    groups.setdefault((LCSC[comment], fp), []).append((p['Ref'], comment))   # one BOM line per LCSC part
with open(os.path.join(ROOT, 'fab', 'jlcpcb_bom.csv'), 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f)
    w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    def natural(r):
        return (r.rstrip('0123456789'), int(r[len(r.rstrip('0123456789')):] or 0))
    for (lcsc, fp), items in sorted(groups.items(), key=lambda x: natural(min(x[1], key=lambda i: natural(i[0]))[0])):
        refs = sorted((r for r, _ in items), key=natural)
        comment = max((c for _, c in items), key=len)        # e.g. "100k 1%" covers the plain "100k" too
        w.writerow([comment, ','.join(refs), fp, lcsc])
    assert len(set(k[0] for k in groups)) == len(groups)       # JLCPCB rejects one part on two lines

print('BOM lines:', len(groups), 'parts:', len(keep), 'not fitted:', sorted(DNP))
# the placement file comes from scripts/jlc_place.py (corrected to JLCPCB's part footprints)
