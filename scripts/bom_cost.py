"""Parts cost of the JLCPCB assembly order: 'before' = the rev 0.1 BOM (kept as the reference),
'after' = the current order, read from fab/jlcpcb_bom.csv (run scripts/jlc.py first).

  python scripts/bom_cost.py        -> prints the comparison, writes fab/bom_cost.csv

Prices are JLCPCB's part prices (USD) read from their parts library on 2026-12-23 (parts only in the rev 0.1 BOM: 2026-11-14), as price breaks
{min quantity: unit price}.  EXT_FEE is the setup fee JLCPCB charges once per order for each unique
extended part (basic and preferred-extended parts have none) - check the current figure in their quote.
Board fabrication and assembly labour are not included.
"""
import os
import csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT_FEE = 3.0
# LCSC: (description, class, price breaks)   class: B basic, P preferred extended, E extended
P = {
    'C13585': ('10uF 50V 1206', 'B', {1: 0.0715, 100: 0.0583, 300: 0.0516}),
    'C14663': ('100nF 50V 0603', 'B', {1: 0.0044, 1000: 0.0034}),
    'C52923': ('1uF 0402', 'B', {1: 0.004, 1000: 0.0031}),
    'C1525': ('100nF 0402', 'B', {1: 0.0023, 1000: 0.0018}),
    'C45783': ('22uF 0805', 'B', {1: 0.0489, 200: 0.0396, 600: 0.0349}),
    'C12530': ('2.2uF 0402', 'B', {1: 0.0044, 1000: 0.0033}),
    'C15850': ('10uF 0805', 'B', {1: 0.022, 200: 0.0167, 600: 0.0141}),
    'C123820': ('SMBJ26A TVS', 'E', {1: 0.0596, 100: 0.0499, 300: 0.045}),
    'C8678': ('SS34', 'B', {1: 0.0342, 200: 0.0272, 600: 0.0243}),
    'C2288': ('LED blue KT-0603B', 'E', {1: 0.0106}),
    'C12624': ('LED green KT-0603G', 'E', {1: 0.0119}),
    'C2286': ('LED red KT-0603R', 'B', {1: 0.0076, 1000: 0.0058}),
    'C2290': ('LED white KT-0603W', 'B', {1: 0.0122, 500: 0.0094}),
    'C81598': ('1N4148W', 'B', {1: 0.0122, 500: 0.0096}),
    'C3641790': ('Hirose DF40HC(3.5)-80DS socket', 'E', {1: 1.6717, 10: 1.421, 30: 1.2827, 100: 1.1264, 500: 1.0564, 1000: 1.0255}),
    'C160407': ('JST SH 8p', 'E', {1: 0.3118, 50: 0.2468, 150: 0.2152, 500: 0.1871}),
    'C585350': ('Molex microSD', 'E', {1: 0.6642, 10: 0.5339, 30: 0.4688, 100: 0.4037, 500: 0.3451, 1000: 0.324}),
    'C133065': ('JST GH 6p', 'E', {1: 0.2595, 50: 0.213, 150: 0.1929, 500: 0.1681}),
    'C189895': ('JST GH 4p', 'E', {1: 0.3038, 50: 0.2673, 150: 0.2517, 500: 0.2322}),
    'C3224327': ('MPS MPL-AL5050-6R8', 'E', {1: 1.7834, 100: 1.3829}),
    'C2847478': ('KOHER MDA5030-6R8M', 'E', {1: 0.6137, 10: 0.49, 30: 0.4265, 100: 0.3647, 500: 0.35, 1000: 0.3305}),
    'C94638': ('Infineon BSS138N', 'E', {1: 0.0945, 50: 0.0774}),
    'C8545': ('2N7002', 'B', {1: 0.0153, 500: 0.0116}),
    'C25741': ('100k 0402', 'B', {1: 0.0009, 1000: 0.0007}),
    'C327362': ('23.7k 0402', 'E', {1: 0.0019}),
    'C25794': ('51k 0402', 'B', {1: 0.0011, 1000: 0.0008}),
    'C25752': ('12k 0402', 'B', {1: 0.0009, 1000: 0.0007}),
    'C25744': ('10k 0402', 'B', {1: 0.0009, 1000: 0.0007}),
    'C25879': ('2.2k 0402', 'B', {1: 0.001, 1000: 0.0008}),
    'C25079': ('120R 0402', 'B', {1: 0.0011, 1000: 0.0009}),
    'C11702': ('1k 0402', 'B', {1: 0.001, 1000: 0.0008}),
    'C841384': ('TI LMR33630ADDAR', 'E', {1: 0.6088, 10: 0.5046, 30: 0.4298, 100: 0.3679, 500: 0.35, 1000: 0.3386}),
    'C80670': ('TI LP5907MFX-3.3', 'E', {1: 0.1649, 50: 0.1272}),
    'C2862740': ('TI TPS7A2033PDBVR', 'E', {1: 0.2071, 50: 0.1581, 150: 0.1342, 500: 0.1129}),
    'C723709': ('YAGEO 0.2 ohm 1 W 1206', 'E', {1: 0.0816}),
    'C2937379': ('prosemi 1206FA-4A fuse', 'E', {1: 0.0435, 100: 0.0352, 300: 0.031, 3000: 0.0256}),              # 2026-12-24
    'C513050': ('onsemi NTTFS5116PL', 'E', {1: 0.521, 10: 0.4038, 30: 0.3533, 100: 0.2915, 500: 0.2638}),       # 2026-12-24
    'C307331': ('100nF 50V 0402', 'B', {1: 0.0085, 1000: 0.0063}),                                              # 2026-12-24
    'C40735': ('KINGTEK DSHP02TSGET DIP switch', 'E', {1: 0.5909}),
    'C1850418': ('TDK ICM-42688-P', 'E', {1: 21.6263, 30: 20.6152}),
    'C2988404': ('TDK IIM-42652', 'E', {1: 11.1273}),
    'C3232508': ('Infineon DPS368XTSA1', 'E', {1: 4.1313, 10: 3.5177, 30: 3.1529}),
    'C22459454': ('TDK ICM-45686', 'E', {1: 8.0768, 10: 6.8739, 30: 6.1414, 100: 5.5278, 102: 5.5278, 104: 5.5278}),
    'C97627': ('TE MS5607-02BA03', 'E', {1: 4.375}),
    'C3288646': ('TDK ICM-42670-P', 'E', {1: 2.0763, 10: 1.8351, 30: 1.6633}),   # 2026-11-27
    'C5362283': ('Bosch BMP581', 'E', {1: 2.1991, 10: 1.9354, 30: 1.7482, 100: 1.4292, 500: 1.3511, 1000: 1.3185}),
    'C12084': ('TI SN65HVD230DR', 'P', {1: 0.5681, 10: 0.4705, 30: 0.4005, 100: 0.3435, 500: 0.3256, 1000: 0.3142}),
    'C33297': ('TI REF3125 2.5 V reference', 'E', {1: 1.0044, 10: 0.7993, 30: 0.6983, 100: 0.5958, 500: 0.5356, 1000: 0.5046}),
}
# (LCSC, quantity per board)
BEFORE = [('C13585', 2), ('C14663', 1), ('C52923', 4), ('C1525', 10), ('C45783', 3), ('C12530', 1), ('C15850', 1),
          ('C123820', 1), ('C8678', 1), ('C2288', 1), ('C81598', 1), ('C12624', 1), ('C3641790', 2), ('C160407', 1),
          ('C585350', 1), ('C133065', 2), ('C189895', 4), ('C3224327', 1), ('C94638', 1), ('C25741', 3),
          ('C327362', 1), ('C25744', 3), ('C25879', 3), ('C25079', 1), ('C11702', 3), ('C841384', 1),
          ('C80670', 1), ('C1850418', 1), ('C3232508', 1), ('C12084', 1)]
SWAP = {'C2288': 'C2286', 'C12624': 'C2290', 'C3224327': 'C2847478', 'C94638': 'C8545',
        'C1850418': 'C22459454', 'C3232508': 'C5362283', 'C80670': 'C2862740', 'C327362': 'C25752'}
AFTER = []                                                                     # the current order
for r in csv.DictReader(open(os.path.join(ROOT, 'fab', 'jlcpcb_bom.csv'), encoding='utf8')):
    if r['LCSC Part #'] not in P:
        raise SystemExit('no price for %s (%s): add it to P' % (r['LCSC Part #'], r['Comment']))
    AFTER.append((r['LCSC Part #'], len(r['Designator'].split(','))))


def unit(lcsc, qty):
    br = P[lcsc][2]
    return br[max(k for k in br if k <= qty)]


def order(bom, boards):
    parts = sum(unit(c, n * boards) * n * boards for c, n in bom)
    fees = EXT_FEE * len(set(c for c, _ in bom if P[c][1] == 'E'))
    return parts, fees


rows = [('boards', 'BOM', 'parts $', 'setup fees $', 'total $', 'per board $')]
for boards in (5, 10, 30):
    for name, bom in (('before', BEFORE), ('after', AFTER)):
        parts, fees = order(bom, boards)
        rows.append((boards, name, '%.2f' % parts, '%.2f' % fees, '%.2f' % (parts + fees), '%.2f' % ((parts + fees) / boards)))
with open(os.path.join(ROOT, 'fab', 'bom_cost.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerows(rows)
    w.writerow([])
    w.writerow(('LCSC', 'part', 'class', 'qty/board', 'unit $ @10 boards', 'line $/board'))
    for c, n in AFTER:
        w.writerow((c, P[c][0], P[c][1], n, '%.4f' % unit(c, n * 10), '%.3f' % (unit(c, n * 10) * n)))
for r in rows:
    print('%-7s %-7s %-9s %-13s %-8s %s' % r)
print('\nbiggest lines after (per board, 10-board order):')
for c, n in sorted(AFTER, key=lambda x: -unit(x[0], x[1] * 10) * x[1])[:6]:
    print('  %-34s %6.2f' % (P[c][0], unit(c, n * 10) * n))
print('unique extended parts: before %d, after %d' % (len(set(c for c, _ in BEFORE if P[c][1] == 'E')),
                                                       len(set(c for c, _ in AFTER if P[c][1] == 'E'))))
