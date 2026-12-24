"""Battery plug-in, right way round and reversed: what do U1's VIN pin (38 V absolute maximum), the protection transistors
Q2 / Q3 and the fuse F1 see?  ngspice.

Lead inductance rings with the input ceramics, whose capacitance falls with voltage; D1 clamps, and since R0.5 R16
(0.2 ohm) in series with C2 + C28 damps the ringing.  Since R0.7 every battery passes F1 and Q2 || Q3 first (sim), whose
body diodes carry the plug-in surge.  board() is the circuit before R0.7, kept for the comparison in docs/simulation.

The transistor model is fitted to onsemi's NTTFS5116PL data sheet: on-resistance, capacitances, body diode, 5.3 ohm gate.
Copper resistances come from copper.py's mesh of the real board (J10 / TP1 -> F1 -> Q2, Q3 -> C1, U1)."""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import spice
LIMIT = 38.0
IDM, VDS_MAX, VGS_MAX, FUSE_I2T = 76.0, 60.0, 20.0, 1.745   # NTTFS5116PL: 76 A for 10 us, 60 V, 20 V; 1206FA-4A melting I2t
V0 = {'typical': 22.6, 'none': 1e6, 'strong': 15.0}         # C = C0/(1+(V/V0)^2): typical = 45 % left at 25 V (assumed)
TVS = {'typical': (30.4, 0.50), 'worst': (31.9, 0.71)}      # SMBJ26A: 28.9-31.9 V at 1 mA, 42.1 V at 14.3 A
CLAMP = '''Dz1 %s z DT
Vz z zz %g
Rz zz 0 %g
.model DT D(IS=1e-9 N=0.5 RS=1m)
'''


def fet(name, vth):
    return ('.model %s VDMOS(Pchan Vto=-%g Kp=20 Rd=12m Rs=12m Rg=5.3 Rb=4.85m Is=4.7e-13 N=1 Cgs=1.17n Cgdmax=0.42n Cgdmin=0.07n '
            'A=0.35 Cjo=0.32n Vj=0.6 M=0.45 BV=66 IBV=250u TT=15n Mtriode=1 Lambda=0.01)\n' % (name, vth))


def sim(pack, l_nh=150, r_mohm=35, bias='typical', tvs='worst', esc=None, vth=2.3, c29=100e-9, rg=10e3, rd=0.2, load=0.5,
        t=60e-6, step=10e-9, maxstep=20e-9):
    """R0.7.  pack: volts, or [(time, volts or None = unplugged), ...].  Returns a dict of waveforms."""
    seq = pack if isinstance(pack, list) else [(1e-6, pack)]
    vbr, rz = TVS[tvs]
    v0 = V0[bias]
    vp, cp, on, now = ['0 0'], ['0 0'], 0, 0
    for tt, v in seq:                                       # an ideal pack behind a contact
        if v is None:
            cp += ['%g %g' % (tt, on), '%g 0' % (tt + 2e-8)]
            on = 0
        else:
            vp += ['%g %g' % (tt - 2e-7, now), '%g %g' % (tt - 1e-7, v)]
            cp += ['%g %g' % (tt, on), '%g 1' % (tt + 2e-8)]
            on, now = 1, v
    cold = 0.865                                            # copper at 20 C against the 60 C of copper.py: more surge
    n = 'Vb bat 0 PWL(%s)\nVctl ctl 0 PWL(%s)\nSb bat b0 ctl 0 CON\n.model CON SW(Vt=.5 Vh=.05 Ron=1m Roff=20Meg)\n' % (' '.join(vp), ' '.join(cp))
    if esc:                                                 # the pack feeds the ESC; a thin harness feeds the board
        (cb, rbk), l1, r1 = esc
        n += 'Rp b0 p1 %g\nLp p1 e %gn\nCe e e1 %gu\nRe2 e1 0 %g\nCc e e2 4u\nRe3 e2 0 4m\nRb e b1 %g\n' % (r1 / 1e3, l1, cb, rbk, r_mohm / 1e3)
    else:
        n += 'Rb b0 b1 %g\n' % (r_mohm / 1e3)
    n += '''Lb b1 b2 %gn
Vm b2 vin 0
Csn vin 0 100p
Rf vin f2 %g
Lf f2 f3 3n
Rda f3 d2 %g
Rdb f3 d3 %g
Va d2 d2x 0
Vc d3 d3x 0
MQ2 d2x g s2 s2 QA
MQ3 d3x g s3 s3 QA
Rsa s2 s3a %g
Lsa s3a s3 2n
R18 g s3 %g
R19 g 0 %g
C29 g s3 %g
Rt1 s3 t1 %g
Lt1 t1 vd 16n
Rt2 vd t2 %g
Lt2 t2 vb 6n
C1 vb c1e Q='10.1u*%g*atan(v(vb,c1e)/%g)'
Re c1e 0 3m
Bl vb 0 I=0.5*(1+tanh((v(vb)-3.9)/0.08))*%g/(1+abs(v(vb)-1))
Rbl vb 0 110k
Dz2 0 vb DF
.model DF D(IS=1e-9 N=1.3 RS=15m)
Ld vd d1 5n
Rd d1 d2r %g
C2 d2r d3r Q='20u*%g*atan(v(d2r,d3r)/%g)'
Re9 d3r 0 2m
''' % (l_nh, 15e-3 + 3.1e-3 * cold, 1.7e-3 * cold, 2.9e-3 * cold, 3.2e-3 * cold, rg, rg, c29, .0902 * cold, .0347 * cold,
       v0, v0, load, rd, v0, v0) + CLAMP % ('vb', vbr - .35, rz) + fet('QA', vth)
    n += '.options reltol=2e-3 abstol=1e-9 method=gear\n.tran %g %g 0 %g uic' % (step, t, maxstep)
    return dict(zip(('t', 'u1', 's', 'd', 'g', 'fuse', 'q2', 'q3'), spice.run(n, 'v(vb)', 'v(s3)', 'v(f3)', 'v(g)', 'i(vm)', 'i(va)', 'i(vc)')))


def board(vbat, l_nh, r_mohm, bias='typical', tvs='typical', t='60u', damper=True, rd=0.2):
    """before R0.7: the pack straight on C1, D1 and U1; damper=False is R0.4 (C1 + C2 straight on VBAT)"""
    vbr, rz = TVS[tvs]
    v0 = V0[bias]
    n = '''Vb bat 0 PULSE(0 %g 1u 20n 20n 1 2)
Rb bat b1 %g
Lb b1 vin %gn
C1 vin c1e Q='%gu*%g*atan(v(vin,c1e)/%g)'
Re c1e 0 3m
Rl vin 0 200
''' % (vbat, r_mohm / 1e3, l_nh, 10.1 if damper else 20.1, v0, v0) + CLAMP % ('vin', vbr - .35, rz)
    if damper:
        n += "Ld vin d1 5n\nRd d1 d2 %g\nC2 d2 d3 Q='20u*%g*atan(v(d2,d3)/%g)'\nRe9 d3 0 2m\n" % (rd, v0, v0)
    return spice.run(n + '.ic v(vin)=0\n.options reltol=1e-4\n.tran 5n %s 0 10n uic' % t, 'v(vin)')


H = dict(l_nh=110, r_mohm=85)                               # 10 cm ESC harness: 2 x 100 mm 28 AWG + contacts
STIFF = dict(l_nh=60, r_mohm=25)                            # short thick leads, strong pack
LONG = dict(l_nh=700, r_mohm=60, t=100e-6)                  # 1 m leads
RIGHT = [('6S pack straight to the pads', 25.2, {}),
         ('6S, no capacitance loss with voltage', 25.2, dict(bias='none')),
         ('6S, strong capacitance loss', 25.2, dict(bias='strong')),
         ('6S on 1 m leads', 25.2, LONG),
         ('6S on short thick leads', 25.2, STIFF),
         ('6S full to 26.1 V, short thick leads, no capacitance loss', 26.1, dict(STIFF, bias='none')),
         ('6S, R16 20 % low', 25.2, dict(rd=0.16)),
         ('6S, R16 20 % high', 25.2, dict(rd=0.24)),
         ('6S through ESC with 470 uF', 25.2, dict(H, esc=((470, 0.03), 120, 20))),
         ('6S through ESC without bulk cap', 25.2, dict(H, esc=((0.01, 0.03), 120, 20))),
         ('5S pack straight to the pads', 21.0, {}),
         ('4S pack straight to the pads', 16.8, {}),
         ('3S pack straight to the pads', 12.6, {})]
BACK = [('6S reversed', -25.2, {}),                         # vth 1.0 = the easiest transistor to turn on that onsemi ships
        ('6S reversed, lowest threshold', -25.2, dict(vth=1.0)),
        ('6S reversed, short thick leads, lowest threshold', -26.1, dict(STIFF, vth=1.0)),
        ('6S reversed on 1 m leads, lowest threshold', -26.1, dict(LONG, vth=1.0)),
        ('6S reversed through the ESC, lowest threshold', -25.2, dict(H, esc=((470, 0.03), 120, 20), vth=1.0))]
SWAP = [('typical', 2.3, .02), ('lowest', 1.0, .02), ('lowest', 1.0, .3), ('lowest', 1.0, 1.0)]


def plug(case):
    name, v, kw = case
    o = sim(v, **kw)
    vds, vgs = o['d'] - o['s'], o['g'] - o['s']
    r = dict(case=name, vbat=v, peak=round(float(o['u1'].max()), 1), low=round(float(o['u1'].min()), 2), fuse_A=round(float(np.abs(o['fuse']).max()), 1),
             i2t=round(float(np.sum(np.diff(o['t']) * o['fuse'][1:] ** 2)), 4), per_fet_A=round(float(max(np.abs(o['q2']).max(), np.abs(o['q3']).max())), 1),
             vds=round(float(np.abs(vds).max()), 1), vgs=round(float(np.abs(vgs).max()), 2))
    r['ok'] = bool(r['peak'] < LIMIT and r['low'] > -0.3 and r['per_fet_A'] < IDM and r['vds'] <= VDS_MAX and r['i2t'] < 0.2 * FUSE_I2T)
    return r


def swap(case):
    """a good 6S pack comes off, a reversed one goes on after the gap"""
    kind, vth, gap = case
    t2 = 20e-3 + gap
    o = sim([(1e-6, 25.2), (20e-3, None), (t2, -25.2)], vth=vth, t=t2 + 8e-3, step=2e-6, maxstep=4e-6)
    m = o['t'] >= t2 - 1e-6
    q = {k: v[m] for k, v in o.items()}
    i = q['q2'] + q['q3']
    r = dict(case='swapped for a reversed pack after %g ms, %s threshold' % (gap * 1e3, kind), left=round(float(q['u1'][0]), 2), low=round(float(q['u1'].min()), 2),
             fuse_A=round(float(np.abs(q['fuse']).max()), 1), mJ=round(float(np.sum(np.diff(q['t']) * np.abs((q['d'] - q['s'])[1:] * i[1:]))) * 1e3, 1))
    r['ok'] = bool(r['low'] > -0.3)
    return r


def share(job):
    """random set-ups (leads, contacts, capacitor loss, TVS spread): peak at U1 with the pack straight on the pads"""
    vbat, kind, seed, n = job
    rng = np.random.default_rng(seed)
    pk = []
    for _ in range(n):
        V0['r'] = rng.uniform(15, 35)
        TVS['r'] = (28.9 + 3 * rng.uniform(), rng.uniform(0.45, 0.8))
        l, r, rd = rng.uniform(60, 400), rng.uniform(25, 110), rng.uniform(.19, .22)
        if kind == 'R0.7':
            o = sim(vbat, l, r, 'r', 'r', rd=rd, t=25e-6)
            pk.append((o['u1'].max(), max(np.abs(o['q2']).max(), np.abs(o['q3']).max())))
        else:
            pk.append((board(vbat, l, r, 'r', 'r', t='25u', damper=False)[1].max(), 0))
    return pk


if __name__ == '__main__':
    N, PART = 300, 50
    jobs = [(v, k, s, PART) for v in (16.8, 21.0, 25.2) for k in ('R0.4', 'R0.7') for s in range(N // PART)]
    with ProcessPoolExecutor(min(6, os.cpu_count() or 2)) as ex:
        a, b, c, d = ex.map(plug, RIGHT), ex.map(plug, BACK), ex.map(swap, SWAP), list(ex.map(share, jobs))
        right, back, swaps = list(a), list(b), list(c)
    for r in right + back:
        print('%-58s U1 %6.2f .. %4.1f V  fuse %5.1f A (I2t %.4f)  each FET %5.1f A  Vds %4.1f V  Vgs %.2f V  %s' % (
            r['case'], r['low'], r['peak'], r['fuse_A'], r['i2t'], r['per_fet_A'], r['vds'], r['vgs'], 'pass' if r['ok'] else 'FAIL'))
    for r in swaps:
        print('%-58s board still at %.2f V, U1 down to %5.2f V, fuse %5.1f A, %5.1f mJ in Q2 + Q3  %s' % (r['case'], r['left'], r['low'], r['fuse_A'], r['mJ'], 'pass' if r['ok'] else 'below -0.3 V'))
    no29 = plug(('6S reversed without C29, lowest threshold', -25.2, dict(vth=1.0, c29=1e-15)))
    print('why C29 is there: without it U1 goes to %.2f V and the pair passes %.0f A' % (no29['low'], no29['fuse_A']))
    g = sim(25.2, t=6e-3, step=2e-6, maxstep=4e-6)
    on = float(g['t'][np.argmax(g['g'] - g['s'] < -4.5)] * 1e3)
    print('6S: gates at -4.5 V after %.2f ms, %.1f V in the end' % (on, (g['g'] - g['s'])[-1]))
    sw = []
    for v, nm in ((16.8, '4S'), (21.0, '5S'), (25.2, '6S')):
        for k in ('R0.4', 'R0.7'):
            p = np.array([q for j, part in zip(jobs, d) if j[:2] == (v, k) for q in part])
            sw.append(dict(case='%s, %s' % (nm, k), over_pct=round(float((p[:, 0] > LIMIT).mean() * 100), 1), median=round(float(np.median(p[:, 0])), 1),
                           p95=round(float(np.percentile(p[:, 0], 95)), 1), worst=round(float(p[:, 0].max()), 1), fet_A=round(float(p[:, 1].max()), 1)))
            print('sweep, straight to the pads, %d set-ups:' % len(p), sw[-1])
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'out', 'sim')
    json.dump(dict(cases=right, reversed=back, swap=swaps, sweep=sw, without_c29=no29, gate_on_ms=on), open(os.path.join(out, 'hotplug.json'), 'w'), indent=1)
    bare = board(25.2, 150, 35, tvs='worst', damper=False)
    now, rev = sim(25.2), sim(-25.2)
    np.savez(os.path.join(out, 'hotplug.npz'), bare=np.array(bare[:2]), now=np.array([now['t'], now['u1']]), rev=np.array([rev['t'], rev['u1']]))
