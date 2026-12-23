"""Board copper for the simulations: pad and pour polygons per net and layer, tracks, vias, pads -> out/sim/board.json (KiCad's Python)."""
import os, json, collections
import pcbnew
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
b = pcbnew.LoadBoard(os.path.join(ROOT, 'portenta_drone_fc.kicad_pcb'))
T = pcbnew.ToMM
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
polys = collections.defaultdict(lambda: [[], [], [], []])


def add(net, li, ps):
    ps = pcbnew.SHAPE_POLY_SET(ps)
    ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        polys[net][li].append([(round(T(o.CPoint(k).x), 4), round(T(o.CPoint(k).y), 4)) for k in range(o.PointCount())])


vias, pads, segs = [], [], []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        vias.append((t.GetNetname(), T(t.GetPosition().x), T(t.GetPosition().y), T(t.GetDrillValue()), T(t.GetWidth())))
    else:
        segs.append((t.GetNetname(), CU.index(t.GetLayer()), T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y), T(t.GetWidth())))
for fp in b.GetFootprints():
    for p in fp.Pads():
        for li, l in enumerate(CU):
            if p.IsOnLayer(l) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                add(p.GetNetname(), li, p.GetEffectivePolygon())
                pads.append((fp.GetReference(), p.GetNumber(), p.GetNetname(), li, T(p.GetPosition().x), T(p.GetPosition().y),
                             T(p.GetBoundingBox().GetWidth()), T(p.GetBoundingBox().GetHeight())))
for z in b.Zones():
    if not z.GetIsRuleArea():
        for li, l in enumerate(CU):
            if z.IsOnLayer(l):
                add(z.GetNetname(), li, z.GetFilledPolysList(l))
json.dump(dict(polys=polys, vias=vias, pads=pads, segs=segs), open(os.path.join(ROOT, 'out', 'sim', 'board.json'), 'w'))
print('nets', len(polys), 'vias', len(vias), 'pads', len(pads), 'segments', len(segs))
