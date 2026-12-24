"""R0.6 fixes to the copper pours, 2026-12-24 (run once; kept as the record).  No part, track or via moves.

1. +5V to GND short on B.Cu.  The +5V pour and the GND edge ring had the same outer outline and relied on zone priority
   to stay apart.  KiCad 7.0.2 leaves the pour on top of the ring's inner strip (x 17-58, y 1.7-2.4, cut off by the
   UART1_RX track): 22.7 mm2 of +5V on GND in every Gerber since rev 0.3.  KiCad's DRC does not compare pours of
   different priority.  The +5V pour now ends 0.3 mm inside the ring, so the outlines never overlap.
2. Mounting hardware.  +5V and GND pours both ran under every screw head, nut and spacer with only solder mask between.
   The outer layers now have no pour within 3.6 mm of the M3 holes (7 mm washer) and 2.5 mm of the M2 holes.
"""
import os
import sys
import math
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'portenta_drone_fc.kicad_pcb')
MM = pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
pours = {z.GetZoneName(): z for z in b.Zones() if not z.GetIsRuleArea()}

# 1. pull the +5V pour back inside the ring
hole, gap = pours['GND_RING_B'].Outline().Hole(0, 0).BBox(), MM(0.3)
x0, y0, x1, y1 = hole.GetLeft() + gap, hole.GetTop() + gap, hole.GetRight() - gap, hole.GetBottom() - gap
ol = pours['+5V_POUR_B'].Outline()
ol.RemoveAllContours()
ol.NewOutline()
for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
    ol.Append(x, y)

# 2. no pour under the mounting hardware (outer layers only; the inner planes stay whole)
if not any(z.GetZoneName() == 'SCREW_NO_POUR' for z in b.Zones()):
    for holes, r in ((D.M3_HOLES, 3.6), (D.M2_HOLES, 2.5)):
        for hx, hy in holes:
            z = pcbnew.ZONE(b)
            z.SetIsRuleArea(True)
            z.SetDoNotAllowCopperPour(True)
            z.SetDoNotAllowTracks(False)
            z.SetDoNotAllowVias(False)
            z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)
            ls = pcbnew.LSET()
            ls.AddLayer(pcbnew.F_Cu)
            ls.AddLayer(pcbnew.B_Cu)
            z.SetLayerSet(ls)
            z.SetZoneName('SCREW_NO_POUR')
            ol = z.Outline()
            ol.NewOutline()
            R = r / math.cos(math.pi / 32)                                     # 32 sides, drawn round the circle
            for i in range(32):
                ol.Append(MM(hx + R * math.cos(2 * math.pi * i / 32)), MM(hy + R * math.sin(2 * math.pi * i / 32)))
            b.Add(z)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    p, q = (z for z in pours.values() if z.IsOnLayer(layer))
    both = pcbnew.SHAPE_POLY_SET(p.GetFilledPolysList(layer))
    both.BooleanIntersection(q.GetFilledPolysList(layer), pcbnew.SHAPE_POLY_SET.PM_FAST)
    print('%s: %s on %s, overlap %.3f mm2' % (b.GetLayerName(layer), p.GetZoneName(), q.GetZoneName(), both.Area() / 1e12))
b.Save(PCB)
b = pcbnew.LoadBoard(PCB)
pcbnew.WriteDRCReport(b, os.path.join(ROOT, 'out', 'drc.rpt'), pcbnew.EDA_UNITS_MILLIMETRES, True)
