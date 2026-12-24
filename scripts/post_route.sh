#!/bin/sh
# Everything after routing, in order (run from the project folder with Git Bash, about a minute).
set -e
K="/c/Program Files/KiCad/7.0/bin/python.exe"
C="/c/Program Files/KiCad/7.0/bin/kicad-cli.exe"
P=portenta_drone_fc.kicad_pcb
L=logs; mkdir -p $L
q() { grep -v "swig/python detected\|no destructor found" || true; }
k() { "$K" "$@" 2>&1 | q; }
"$K" scripts/sync_values.py 2>&1 | q
"$K" scripts/emi_fix.py 2>&1 | q
"$K" scripts/fiducials.py 2>&1 | q
"$K" scripts/vias.py 2>&1 | q
"$K" scripts/finish.py 2>&1 | q
# from here on the board only gets read: checks and exports run side by side
rm -rf fab/gerbers fab/*.zip; mkdir -p fab/gerbers
k scripts/netcheck.py +5V > $L/5v.txt & k scripts/netcheck.py GND > $L/gnd.txt &
k scripts/dfm.py > $L/dfm.txt & k scripts/emi.py > $L/emi.txt &
k scripts/erc.py > $L/erc.txt & k scripts/check_sockets.py > $L/sockets.txt &
"$C" pcb export gerbers -o fab/gerbers/ -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask --no-x2 $P >/dev/null
"$C" pcb export drill -o fab/gerbers/ --format excellon --excellon-units mm --excellon-separate-th --excellon-zeros-format decimal $P >/dev/null
"$C" pcb export pos -o fab/pos_raw.csv --format csv --units mm --side both $P >/dev/null
wait
echo "== DRC"; grep -o "^\[[a-z_]*\]" out/drc.rpt | sort | uniq -c | grep -v "lib_" || true; grep "unconnected" out/drc.rpt
head -2 $L/5v.txt | cut -c1-120; head -2 $L/gnd.txt | cut -c1-120
echo "== DFM"; awk 'NR==1 || $(NF-2)+0>0 || $(NF-1)+0>0' $L/dfm.txt
echo "== EMI"; cat $L/emi.txt
echo "== ERC"; tail -3 $L/erc.txt
echo "== sockets"; tail -3 $L/sockets.txt
"$K" -c "
import zipfile, os
z = zipfile.ZipFile('fab/portenta_drone_fc_gerbers.zip', 'w', zipfile.ZIP_DEFLATED)
for f in sorted(os.listdir('fab/gerbers')):
    if not f.endswith('.gbrjob'):
        z.write(os.path.join('fab/gerbers', f), f)
z.close()
print('gerber zip:', len(zipfile.ZipFile('fab/portenta_drone_fc_gerbers.zip').namelist()), 'files')"
( "$K" scripts/jlc.py && k scripts/jlc_place.py ) > $L/jlc.txt 2>&1 &
for v in "top F.Cu,F.SilkS,Edge.Cuts" "bottom B.Cu,B.SilkS,Edge.Cuts"; do set -- $v
  "$C" pcb export pdf -o out/$1.pdf -l $2 $P >/dev/null; done &
svg() { "$C" pcb export svg -o out/$1.svg -l $2 --page-size-mode 2 --exclude-drawing-sheet $3 $4 $P >/dev/null; }
( svg top F.Cu,F.SilkS,Edge.Cuts; svg bottom B.Cu,B.SilkS,Edge.Cuts --mirror; svg In1 In1.Cu,Edge.Cuts; svg In2 In2.Cu,Edge.Cuts
  svg silk_top F.SilkS,F.Mask,Edge.Cuts --black-and-white; svg silk_bottom B.SilkS,B.Mask,Edge.Cuts --black-and-white --mirror ) &
"$C" sch export pdf -o out/schematic.pdf portenta_drone_fc.kicad_sch >/dev/null 2>&1 &
echo "== wiring rebuilt from the Gerbers (stops here on a short or an open)"
python scripts/gerber_netcheck.py || { wait; echo "DO NOT UPLOAD THIS ZIP"; exit 1; }
wait
cat $L/jlc.txt
echo "== done"
