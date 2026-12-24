"""R0.7 battery protection: fuse F1, reverse-polarity transistors Q2 + Q3 with R18, R19 and C29; see docs/rev-0.7.

Both battery inputs now meet beside the ESC connector and pass the protection before anything else.  The battery pads
TP1 / TP2 moved there from the USB-side corner, where TP1 went straight to the regulator.  From the transistors on, the
battery supply uses the R0.6 copper unchanged.  Run once on the R0.6 board (kept as the record), after updating design.py.
"""
import os
import sys
import uuid
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'portenta_drone_fc.kicad_pcb')
STD = r'C:\Program Files\KiCad\7.0\share\kicad\footprints'
NS = uuid.UUID('5f0f6a34-3c0e-4d55-9b0e-0d6a5a1f7e11')          # as gen.py
T, MM = pcbnew.ToMM, pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
b = pcbnew.LoadBoard(PCB)
if b.FindFootprintByReference('F1'):
    raise SystemExit('already done')
LAY = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}
for n in ('VBAT_IN', 'VBAT_FUSED', 'VBAT_GATE'):
    b.Add(pcbnew.NETINFO_ITEM(b, n))


def near(p, x, y):
    return abs(T(p.x) - x) < 0.03 and abs(T(p.y) - y) < 0.03


# ---------------------------------------------------------------- old copper that goes: (net, layer, end point) and vias
GONE = [('VBAT', 'F', 26.0, 34.033), ('VBAT', 'F', 31.125, 28.908),                       # J10-1 -> old via at 34.93, 28.91
        ('VBAT', 'B', 2.3, 4.5), ('GND', 'B', 2.3, 13.6),                                 # old battery pads
        ('GND', 'F', 27.343, 35.98), ('GND', 'F', 26.15, 38.575)]                         # J10-2 and the shell tab
VIAS = [('GND', 4.35, 13.6), ('GND', 27.343, 35.98), ('GND', 26.15, 38.575), ('GND', 23.5, 39.15), ('GND', 26.75, 39.15),
        ('ESC_TLM', 30.5, 35.85)]
dead = []
for t in b.GetTracks():
    n = t.GetNetname()
    if t.Type() == pcbnew.PCB_VIA_T:
        hit = any(n == m and near(t.GetPosition(), x, y) for m, x, y in VIAS)
    else:
        hit = any(n == m and t.GetLayer() == LAY[l] and (near(t.GetStart(), x, y) or near(t.GetEnd(), x, y)) for m, l, x, y in GONE)
        if n == 'ESC_TLM' and max(T(t.GetStart().x), T(t.GetEnd().x)) < 37.75:            # J10-4 -> 37.7, 33.75
            hit = True
    if hit:
        dead.append(t)
print('removed: %d tracks, %d vias' % (sum(t.Type() != pcbnew.PCB_VIA_T for t in dead), sum(t.Type() == pcbnew.PCB_VIA_T for t in dead)))

# ---------------------------------------------------------------- parts
b.FindFootprintByReference('J10').FindPadByNumber('1').SetNet(b.FindNet('VBAT_IN'))
for ref in ('TP1', 'TP2', 'F1', 'Q2', 'Q3', 'R18', 'R19', 'C29'):
    p = next(q for q in D.PARTS if q['ref'] == ref)
    old = b.FindFootprintByReference(ref)
    lib, name = p['fp'].split(':')
    fp = pcbnew.FootprintLoad(os.path.join(ROOT, 'fc.pretty') if lib == 'fc' else os.path.join(STD, lib + '.pretty'), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(p['value'])
    fp.SetPosition(V(p['x'], p['y']))
    fp.SetPath(old.GetPath() if old else pcbnew.KIID_PATH('/' + str(uuid.uuid5(NS, 'sym/' + ref))))
    b.Add(fp)
    fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(p['rot'])                    # as gen.py: the angle after flipping
    for q in fp.Pads():
        if q.GetNumber():
            q.SetNet(b.FindNet(p['nets'][q.GetNumber()]))
        print(ref, q.GetNumber() or 'paste', q.GetNetname(), '(%.3f, %.3f)' % (T(q.GetPosition().x), T(q.GetPosition().y)))
    if old:
        dead.append(old)


def trk(net, lay, w, *pts):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(LAY[lay]); t.SetNet(b.FindNet(net))
        b.Add(t)


def via(net, x, y, d=0.5, h=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(MM(d)); v.SetDrill(MM(h)); v.SetNet(b.FindNet(net))
    b.Add(v)


# ---------------------------------------------------------------- battery side: J10-1 and TP1 -> F1
trk('VBAT_IN', 'F', 0.9, (26.0, 34.4), (22.9, 34.4))
for y in (34.0, 34.9):
    via('VBAT_IN', 22.75, y, 0.6, 0.3)
    trk('VBAT_IN', 'F', 0.6, (22.75, y), (22.9, 34.4))
    trk('VBAT_IN', 'B', 0.6, (22.75, y), (23.9, y))
trk('VBAT_IN', 'B', 1.4, (23.9, 34.7), (23.9, 38.2))
# ---------------------------------------------------------------- F1 -> drains of Q2 and Q3
trk('VBAT_FUSED', 'B', 1.0, (26.7, 34.6), (27.45, 36.1), (30.0, 36.4))
trk('VBAT_FUSED', 'B', 1.4, (29.9, 36.6), (34.6, 36.6))
# ---------------------------------------------------------------- sources -> the R0.6 supply track at (34.93, 28.91)
trk('VBAT', 'B', 0.9, (29.98, 33.65), (30.67, 33.65))
trk('VBAT', 'B', 0.5, (29.98, 33.4), (35.3, 33.4))
trk('VBAT', 'B', 0.9, (33.73, 33.65), (34.42, 33.65))
trk('VBAT', 'B', 1.0, (35.3, 33.15), (35.3, 29.5), (34.93, 28.91))
# ---------------------------------------------------------------- gate network
trk('VBAT', 'B', 0.25, (29.98, 33.4), (28.4, 33.4), (28.25, 33.55), (28.25, 33.99))
trk('VBAT', 'B', 0.3, (35.3, 33.3), (36.6, 33.3), (36.74, 33.44), (36.74, 33.72))
trk('VBAT_GATE', 'B', 0.15, (28.25, 35.01), (28.43, 34.83), (36.59, 34.83), (36.74, 34.68))
trk('VBAT_GATE', 'B', 0.15, (31.625, 34.18), (31.625, 34.83))
trk('VBAT_GATE', 'B', 0.15, (35.375, 34.18), (35.375, 34.83))
trk('VBAT_GATE', 'B', 0.15, (36.74, 34.68), (36.74, 35.55))
trk('GND', 'B', 0.25, (36.74, 36.57), (36.74, 38.0))
# ---------------------------------------------------------------- ground of J10 and TP2, stitching vias moved out of the pads
trk('GND', 'F', 0.6, (27.0, 34.9), (27.0, 38.3))
trk('GND', 'B', 0.5, (25.65, 37.2), (25.65, 38.4), (26.6, 38.4))
for x, y in ((25.65, 37.2), (29.0, 38.3), (29.0, 39.15)):
    via('GND', x, y)
# ---------------------------------------------------------------- ESC telemetry goes round the new parts
trk('ESC_TLM', 'F', 0.15, (29.0, 35.2), (29.0, 35.95), (29.4, 36.35), (37.5, 36.35))
via('ESC_TLM', 37.5, 36.35)
trk('ESC_TLM', 'B', 0.15, (37.5, 36.35), (37.47, 36.3), (37.47, 33.98), (37.7, 33.75))

for d in dead:
    b.Remove(d)
b.BuildListOfNets()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
b = pcbnew.LoadBoard(PCB)
pcbnew.WriteDRCReport(b, os.path.join(ROOT, 'out', 'drc.rpt'), pcbnew.EDA_UNITS_MILLIMETRES, True)
print('battery protection placed')
