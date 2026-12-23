"""Battery hot-plug: what does U1's VIN pin (38 V absolute maximum) see when a pack is connected?  ngspice.
Lead inductance rings with the input ceramics, whose capacitance falls with voltage; D1 clamps, and since R0.5
R16 (0.2 ohm) in series with C2 + C28 damps the ringing.  damper=False is the R0.4 board (C1 + C2 straight on VBAT)."""
import json, os, sys
import numpy as np
import spice
LIMIT = 38.0
V0 = {'typical': 22.6, 'none': 1e6, 'strong': 15.0}         # C = C0/(1+(V/V0)^2): typical = 45 % left at 25 V (assumed)
TVS = {'typical': (30.4, 0.50), 'worst': (31.9, 0.71)}      # SMBJ26A: 28.9-31.9 V at 1 mA, 42.1 V at 14.3 A


def sim(vbat, l_nh, r_mohm, bias='typical', tvs='typical', bulk=None, esc=None, t='60u', damper=True, rd=0.2):
    vbr, rz = TVS[tvs]
    v0 = V0[bias]
    n = '''Vb bat 0 PULSE(0 %g 1u 20n 20n 1 2)
Rb bat b1 %g
Lb b1 vin %gn
C1 vin c1e Q='%gu*%g*atan(v(vin,c1e)/%g)'
Re c1e 0 3m
Rl vin 0 200
Dz1 vin z DT
Vz z zz %g
Rz zz 0 %g
.model DT D(IS=1e-9 N=0.5 RS=1m)
''' % (vbat, r_mohm / 1e3, l_nh, 10.1 if damper else 20.1, v0, v0, vbr - 0.35, rz)
    if damper:
        n += "Ld vin d1 5n\nRd d1 d2 %g\nC2 d2 d3 Q='20u*%g*atan(v(d2,d3)/%g)'\nRe9 d3 0 2m\n" % (rd, v0, v0)
    if bulk:                                                # (uF, ohm) on the board's battery pads
        n += 'Cbk vin bk %gu\nRbk bk 0 %g\n' % bulk
    if esc:                                                 # the pack feeds the ESC; a thin harness feeds the board
        (cb, rbk), l1, r1 = esc
        n = n.replace('Rb bat b1', 'Rp bat p1 %g\nLp p1 e %gn\nCe e e1 %gu\nRe2 e1 0 %g\nCc e e2 4u\nRe3 e2 0 4m\nRb e b1' % (r1 / 1e3, l1, cb, rbk))
    tt, v, i = spice.run(n + '.ic v(vin)=0\n.options reltol=1e-4\n.tran 5n %s 0 10n uic' % t, 'v(vin)', 'i(vz)')
    return tt, v, i


H = dict(l_nh=110, r_mohm=85)          # 10 cm ESC harness: 2 x 100 mm 28 AWG + contacts
D = dict(l_nh=150, r_mohm=35)          # pack wired straight to the pads: 2 x 200 mm 18 AWG, connector, 6 cells
W = dict(D, tvs='worst')
rows = []
for name, vb, kw in [
        ('6S pack straight to the pads', 25.2, D),
        ('6S, worst-case TVS', 25.2, W),
        ('6S, no capacitance loss with voltage', 25.2, dict(W, bias='none')),
        ('6S, strong capacitance loss', 25.2, dict(W, bias='strong')),
        ('6S on 1 m leads', 25.2, dict(l_nh=700, r_mohm=60, tvs='worst')),
        ('6S, R16 20 % low', 25.2, dict(W, rd=0.16)),
        ('6S, R16 20 % high', 25.2, dict(W, rd=0.24)),
        ('6S through ESC with 470 uF', 25.2, dict(H, esc=((470, 0.03), 120, 20), tvs='worst')),
        ('6S through ESC without bulk cap', 25.2, dict(H, esc=((0.01, 0.03), 120, 20), tvs='worst')),
        ('5S pack straight to the pads', 21.0, W),
        ('4S pack straight to the pads', 16.8, W),
        ('3S pack straight to the pads', 12.6, W)]:
    t, v, i = sim(vb, **kw)
    ov = float(np.sum(np.diff(t)[v[1:] > LIMIT]) * 1e6)
    rows.append(dict(case=name, vbat=vb, peak=round(float(v.max()), 1), us_over_38=round(ov, 2), tvs_A=round(float(i.max()), 1), ok=bool(v.max() < LIMIT)))
    print('%-46s peak %5.1f V  above 38 V %5.2f us  TVS %5.1f A  %s' % (name, v.max(), ov, i.max(), 'pass' if v.max() < LIMIT else 'FAIL'))


def sweep(vbat, damper, n=300):
    """share of random set-ups (leads, contacts, capacitor loss, TVS spread) that exceed 38 V"""
    rng = np.random.default_rng(7)
    pk = []
    for k in range(n):
        V0['r'] = rng.uniform(15, 35)
        f = rng.uniform()
        TVS['r'] = (28.9 + 3 * f, rng.uniform(0.45, 0.8))
        pk.append(sim(vbat, rng.uniform(60, 400), rng.uniform(25, 110), 'r', 'r', damper=damper, rd=rng.uniform(.19, .22), t='25u')[1].max())
    return np.array(pk)


sw = []
for vb, dm, nm in [(v, d, '%s, %s' % (k, 'R0.5' if d else 'R0.4 without damper')) for k, v in (('4S', 16.8), ('5S', 21.0), ('6S', 25.2)) for d in (False, True)]:
    p = sweep(vb, dm)
    sw.append(dict(case=nm, over_pct=round(float((p > LIMIT).mean() * 100), 1), median=round(float(np.median(p)), 1), p95=round(float(np.percentile(p, 95)), 1), worst=round(float(p.max()), 1)))
    print('sweep, straight to the pads, 300 set-ups:', sw[-1])
if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'out', 'sim')
    json.dump(dict(cases=rows, sweep=sw), open(os.path.join(out, 'hotplug.json'), 'w'), indent=1)
    np.savez(os.path.join(out, 'hotplug.npz'), **{k: np.array(sim(25.2, **dict(W, damper=d))[:2]) for k, d in (('bare', False), ('damped', True))})
