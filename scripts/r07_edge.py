"""R0.7: all copper at least 0.45 mm from the board edge (pours 0.5 mm).

The board is smaller than 70 x 70 mm, so JLCPCB adds break-off rails for assembly.  Along a V-cut edge they want 0.4 mm of bare
board (https://jlcpcb.com/capabilities/pcb-capabilities, "Outline"); the pours ended 0.25 - 0.30 mm and the battery pads
0.35 mm from it.  Run once after r07_battery.py (kept as the record); gen.py, stitch.py and emi_fix.py now draw the pours
like this, and gerber_netcheck.py refuses files that break the rule.
"""
import os
import sys
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'portenta_drone_fc.kicad_pcb')
T, MM = pcbnew.ToMM, pcbnew.FromMM
IN = 0.5
b = pcbnew.LoadBoard(PCB)
for z in b.Zones():
    if z.GetZoneName() in ('GND_RING_F', 'GND_RING_B', '+5V_POUR_F', 'GND_PLANE', '+5V_PLANE'):
        o = z.Outline().Outline(0)
        for i in range(o.PointCount()):
            p = o.CPoint(i)
            q = (min(max(T(p.x), IN), D.BOARD_W - IN), min(max(T(p.y), IN), D.BOARD_H - IN))
            z.Outline().SetVertex(i, pcbnew.VECTOR2I(MM(q[0]), MM(q[1])))
        r = z.Outline().BBox()
        print(z.GetZoneName(), [round(T(v), 3) for v in (r.GetX(), r.GetY(), r.GetRight(), r.GetBottom())])
for ref in ('TP1', 'TP2'):
    p = next(q for q in D.PARTS if q['ref'] == ref)
    f = b.FindFootprintByReference(ref)
    f.SetPosition(pcbnew.VECTOR2I(MM(p['x']), MM(p['y'])))
    f.SetFPID(pcbnew.LIB_ID(*p['fp'].split(':')))
    f.FindPadByNumber('1').SetSize(pcbnew.VECTOR2I(MM(2.2), MM(2.35)))
    for d in f.GraphicalItems():                              # outline and courtyard: 0.075 mm shorter at both ends
        if d.GetClass() == 'MGRAPHIC':
            for get, put in ((d.GetStart, d.SetStart), (d.GetEnd, d.SetEnd)):
                v, c = get(), f.GetPosition().y
                put(pcbnew.VECTOR2I(v.x, v.y - (1 if v.y > c else -1) * MM(0.075)))
b.GetDesignSettings().m_CopperEdgeClearance = MM(0.4)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print('copper pulled back from the edge')
