"""All simulation tests (about a minute):  python scripts/sim/run_all.py   (numpy, scipy, matplotlib, Pillow + KiCad 7)"""
import json, os, subprocess as sp, sys
H = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(H, '..', '..', 'out', 'sim')
os.makedirs(OUT, exist_ok=True)
sp.run([r'C:\Program Files\KiCad\7.0\bin\python.exe', os.path.join(H, 'extract.py')], check=True, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
ps = [(n, sp.Popen([sys.executable, os.path.join(H, n + '.py')], stdout=open(os.path.join(OUT, n + '.txt'), 'w', encoding='utf8'), stderr=sp.STDOUT, env=dict(os.environ, PYTHONIOENCODING='utf8'))) for n in ('hotplug', 'buck', 'signals', 'copper')]
bad = [n for n, p in ps if p.wait()]
if bad:
    raise SystemExit('crashed: %s (see out/sim/*.txt)' % bad)
sp.run([sys.executable, os.path.join(H, 'figures.py')], check=True)
R = lambda n: json.load(open(os.path.join(OUT, n + '.json')))
c, s, b = R('copper'), R('signals'), R('buck')
h = R('hotplug')
T = [('hot-plug: ' + r['case'], r['ok'], '%.1f V, %.0f A per transistor' % (r['peak'], r['per_fet_A'])) for r in h['cases']]
T += [('reversed: ' + r['case'], r['ok'], '%.2f V at U1' % (r['low'] + 0.0)) for r in h['reversed']]
T += [('reversed: 6S ' + r['case'], r['ok'], '%.2f V at U1' % r['low']) for r in h['swap']]
T += [('buck: %s %.1f A, coil peak' % (r['pack'], r['iout']), r['il_peak'] < 3.5, '%.2f A' % r['il_peak']) for r in b['steady']]
T += [('buck: step %s at %.1f V, %s capacitance' % (r['step'], r['vin'], r['cout']), r['v5_min'] > 4.1, '%.2f V' % r['v5_min']) for r in b['step']]
T += [('buck: start-up at %.1f V' % r['vin'], r['overshoot_mV'] < 150, '%d mV over' % r['overshoot_mV']) for r in b['start']]
T += [('signals: ' + r['test'], r['ok'], r['result']) for r in s['tests']]
T += [('copper: ' + r['test'], r['ok'], '%.1f mV' % r['drop_mV']) for r in c['drop']] + [('heat: ' + r['case'], r['ok'], 'D2 %d C' % r['D2_Tj']) for r in c['thermal']]
f = [t for t in T if not t[1]]
open(os.path.join(OUT, 'summary.txt'), 'w', encoding='utf8').write('\n'.join('%-4s %-75s %s' % ('pass' if o else 'FAIL', n, v) for n, o, v in T) + '\n')
print('%d tests, %d outside limits:' % (len(T), len(f)))
for n, o, v in f:
    print('  ', n, v)
