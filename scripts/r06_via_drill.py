"""R0.6 via drills 0.2 -> 0.3 mm (run once). Pads stay 0.45 / 0.50 mm, so no copper moves.

JLCPCB makes 0.3 mm holes with 0.4/0.45 mm pads at no extra cost; 0.2 mm holes added $36.98 to a 5-board
order on 2026-12-24 (via charge, Kelvin test, TG155 material).  Smallest ring: 0.075 mm.
"""
import os
import pcbnew
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'portenta_drone_fc.kicad_pcb')
b = pcbnew.LoadBoard(PCB)
n = 0
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T and t.GetDrillValue() < pcbnew.FromMM(0.3):
        t.SetDrill(pcbnew.FromMM(0.3))
        n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
b = pcbnew.LoadBoard(PCB)
pcbnew.WriteDRCReport(b, os.path.join(ROOT, 'out', 'drc.rpt'), pcbnew.EDA_UNITS_MILLIMETRES, True)
print(n, 'vias now 0.3 mm')
