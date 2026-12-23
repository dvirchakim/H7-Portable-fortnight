"""R0.6 Portenta X8 support: boot switch SW1 + R17, and J1-67 (X8 SD card detect) to GND; see docs/portenta-x8.
Run once on the R0.5 board (kept as the record), after updating design.py."""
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
MM = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
b = pcbnew.LoadBoard(PCB)
if b.FindFootprintByReference('SW1'):
    raise SystemExit('already done')
LAY = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}
for n in ('BOOT', 'BOOT_SEL', 'BOOT_PU'):
    b.Add(pcbnew.NETINFO_ITEM(b, n))
for ref, pin, net in (('J2', '1', 'BOOT'), ('J2', '3', 'BOOT_SEL'), ('J1', '67', 'GND')):
    b.FindFootprintByReference(ref).FindPadByNumber(pin).SetNet(b.FindNet(net))
for ref in ('SW1', 'R17'):
    p = next(q for q in D.PARTS if q['ref'] == ref)
    lib, name = p['fp'].split(':')
    fp = pcbnew.FootprintLoad(os.path.join(STD, lib + '.pretty'), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(p['value'])
    fp.SetPosition(V(p['x'], p['y']))
    fp.SetPath(pcbnew.KIID_PATH('/' + str(uuid.uuid5(NS, 'sym/' + ref))))
    b.Add(fp)
    if p['side'] == 'B':
        fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(p['rot'])                    # as gen.py: the angle after flipping
    for q in fp.Pads():
        q.SetNet(b.FindNet(p['nets'][q.GetNumber()]))
        print(ref, q.GetNumber(), q.GetNetname(), [round(pcbnew.ToMM(v), 3) for v in q.GetPosition()])


def trk(net, lay, w, *pts):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(LAY[lay]); t.SetNet(b.FindNet(net))
        b.Add(t)


def via(net, x, y, d=0.45, h=0.2):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(MM(d)); v.SetDrill(MM(h)); v.SetNet(b.FindNet(net))
    b.Add(v)


HI, LO, XL, XR = 4.49, 12.11, 58.265, 59.535              # SW1's pad rows and columns
trk('+3V3', 'F', 0.25, (65.77, 16.05), (66.2, 15.62), (66.2, 13.09), (65.71, 12.6))
trk('BOOT_PU', 'F', 0.15, (64.69, 12.6), (64.69, 12.0), (64.0, 11.31), (63.0, 11.31), (62.85, 11.16), (62.85, 7.0),
    (62.6, 6.75))
via('BOOT_PU', 62.6, 6.75)
trk('BOOT_PU', 'B', 0.15, (62.6, 6.75), (60.6, 4.75), (59.8, 4.75), (XR, HI), (XL, HI))
trk('BOOT', 'F', 0.15, (62.84, 12.2), (63.65, 12.15))
via('BOOT', 63.65, 12.15)
trk('BOOT', 'B', 0.15, (63.65, 12.15), (63.6, LO), (XR, LO))
trk('BOOT_SEL', 'F', 0.15, (62.84, 12.6), (63.45, 12.6), (63.8, 12.95), (63.95, 12.95))
via('BOOT_SEL', 63.95, 12.95)
trk('BOOT_SEL', 'B', 0.15, (63.95, 12.95), (58.6, 12.95), (XL, 12.615), (XL, LO))
trk('GND', 'F', 0.15, (16.58, 14.6), (16.228, 14.6), (15.828, 14.2), (15.18, 14.2), (14.86, 14.52))
b.BuildListOfNets()
pcbnew.SaveBoard(PCB, b)
print('X8 support placed')
