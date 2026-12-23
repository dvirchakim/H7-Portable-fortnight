"""R0.5 battery plug-in damper: C2 + C28 (10 uF each) behind R16 (0.2 ohm) on the battery input, see
docs/simulation.  Moves C1, C2 and R1, adds C28 and R16 between D1 and U1, and lays their copper by hand.
Run once on the R0.4 board (kept as the record), after updating design.py."""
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
if b.FindFootprintByReference('R16'):
    raise SystemExit('already done')
b.Add(pcbnew.NETINFO_ITEM(b, 'VBAT_DAMP'))
LAY = {'F': pcbnew.F_Cu, 'In2': pcbnew.In2_Cu, 'B': pcbnew.B_Cu}


def near(p, x, y):
    return abs(T(p.x) - x) < 0.02 and abs(T(p.y) - y) < 0.02


GONE = [('GND', 'B', 10.47, 10.3), ('GND', 'B', 10.47, 7.9), ('UART1_RX', 'B', 12.45, 7.5),
        ('VBAT', 'B', 7.53, 10.3), ('VBAT', 'B', 7.53, 7.9), ('VBAT', 'B', 7.36, 4.59), ('VBAT', 'B', 5.86, 10.54),
        ('VBAT', 'B', 14.0, 12.91)]
VIAS = [('GND', 11.925, 7.9), ('GND', 11.925, 10.3), ('VBAT', 5.86, 10.54)]
dead = []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        hit = any(t.GetNetname() == n and near(t.GetPosition(), x, y) for n, x, y in VIAS)
    else:
        hit = any(t.GetNetname() == n and t.GetLayer() == LAY[l] and (near(t.GetStart(), x, y) or near(t.GetEnd(), x, y))
                  for n, l, x, y in GONE)
    if hit:
        dead.append(t)

TOP = {'C1': 'VBAT', 'C2': 'GND', 'C28': 'GND', 'R16': 'VBAT', 'R1': 'BUCK_EN'}     # net of the pad nearest y = 0
for ref in ('C1', 'C2', 'C28', 'R16', 'R1'):
    p = next(q for q in D.PARTS if q['ref'] == ref)
    old = b.FindFootprintByReference(ref)
    lib, name = p['fp'].split(':')
    fp = pcbnew.FootprintLoad(os.path.join(STD, lib + '.pretty'), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(p['value'])
    fp.SetPosition(V(p['x'], p['y']))
    fp.SetPath(old.GetPath() if old else pcbnew.KIID_PATH('/' + str(uuid.uuid5(NS, 'sym/' + ref))))
    b.Add(fp)
    fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(p['rot'])                    # as gen.py: the angle after flipping
    for q in fp.Pads():
        q.SetNet(b.FindNet(p['nets'][q.GetNumber()]))
    top = min(fp.Pads(), key=lambda q: q.GetPosition().y)
    assert top.GetNetname() == TOP[ref], (ref, top.GetNetname(), p['rot'])
    if old:
        dead.append(old)


def trk(net, lay, w, *pts):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(LAY[lay]); t.SetNet(b.FindNet(net))
        b.Add(t)


def via(net, x, y, d=0.5, h=0.2):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(MM(d)); v.SetDrill(MM(h)); v.SetNet(b.FindNet(net))
    b.Add(v)


HI, LO = 8.025, 10.975                                     # y of the capacitors' upper and lower pads
trk('VBAT', 'B', 1.0, (7.45, 4.5), (6.9, 5.05), (6.6, HI))
trk('VBAT', 'B', 0.8, (6.6, HI), (6.6, 9.5))
via('VBAT', 6.6, 9.5, 0.7, 0.35)
trk('VBAT', 'In2', 0.8, (5.86, 9.5), (6.6, 9.5))
trk('VBAT', 'B', 0.9, (13.52, 8.08), (13.98, 7.95), (14.95, 7.41))
via('VBAT', 14.95, 7.41, 0.7, 0.35)
trk('VBAT', 'B', 0.5, (13.73, 13.18), (13.96, 13.27))
trk('BUCK_EN', 'B', 0.15, (14.0, 11.89), (13.96, 12.25))
trk('VBAT_DAMP', 'B', 1.0, (8.92, LO), (11.24, LO), (13.52, LO))
trk('GND', 'B', 1.0, (8.92, HI), (11.24, HI))
for x, y in ((8.92, 9.5), (10.1, 9.5), (11.24, 9.8)):
    via('GND', x, y)
trk('GND', 'B', 0.6, (8.92, HI), (8.92, 9.5))
trk('GND', 'B', 0.6, (10.1, HI), (10.1, 9.5))
trk('GND', 'B', 0.6, (11.24, HI), (11.24, 9.8))
via('GND', 7.35, 10.0)
trk('GND', 'B', 0.4, (7.35, 10.0), (7.05, LO))
trk('UART1_RX', 'B', 0.15, (12.45, 9.8), (12.36, 9.6), (12.36, 7.54), (14.4, 5.5), (14.45, 5.5))
for d in dead:
    b.Remove(d)
b.BuildListOfNets()
pcbnew.SaveBoard(PCB, b)
print('damper placed; removed %d old items' % len(dead))
