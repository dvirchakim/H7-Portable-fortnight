"""Signal tests on the real track lengths: line impedance from a 2-D field solver, then ngspice.
ArduPilot leaves every pin at SPEED_MEDIUM ("default drive"); the HIGH drive cases are what-ifs."""
import json, os
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla
import spice
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'out', 'sim')
B = json.load(open(os.path.join(OUT, 'board.json')))
VIH, VIL = 0.7 * 3.3, 0.3 * 3.3
RES = []


def length(net):
    return sum(np.hypot(x1 - x0, y1 - y0) for n, l, x0, y0, x1, y1, w in B['segs'] if n == net)


def check(name, value, limit, ok, unit=''):
    RES.append(dict(test=name, result='%s%s' % (value, unit), limit=limit, ok=bool(ok), what_if='HIGH drive' in name))
    print('%-58s %10s%-3s  limit %-24s %s' % (name, value, unit, limit, 'pass' if ok else 'FAIL'))


# ---- outer-layer microstrip, JLC04161H-7628: 0.2104 mm prepreg Er 4.4, 0.035 mm copper, 15 um mask Er 3.8
def field(w, gap=None, h=0.2104, t=0.035, d=0.005):
    X, Y = 3.0, 1.4
    nx, ny = int(X / d) + 1, int(Y / d) + 1
    x = (np.arange(nx) - nx // 2) * d
    y = np.arange(ny) * d
    cx = [0.0] if gap is None else [-(w + gap) / 2, (w + gap) / 2]
    cond = np.zeros((ny, nx), int)
    for i, c in enumerate(cx):
        cond[np.ix_((y >= h - 1e-9) & (y <= h + t + 1e-9), np.abs(x - c) <= w / 2 + 1e-9)] = i + 1
    def cap(air):
        ec = np.ones((ny - 1, nx - 1))
        ym = y[:-1] + d / 2
        if not air:
            ec[ym < h] = 4.4
            ec[(ym >= h) & (ym < h + 0.015)] = 3.8
        fixed = (cond > 0)
        fixed[0] = fixed[-1] = True
        fixed[:, 0] = fixed[:, -1] = True
        idx = np.arange(nx * ny).reshape(ny, nx)
        E = np.pad(ec, 1, mode='edge')
        gh = (E[:-1, 1:-1] + E[1:, 1:-1]) / 2                # between (j,i)-(j,i+1)
        gv = (E[1:-1, :-1] + E[1:-1, 1:]) / 2
        a = np.r_[idx[:, :-1].ravel(), idx[:-1].ravel()]
        b = np.r_[idx[:, 1:].ravel(), idx[1:].ravel()]
        g = np.r_[gh.ravel(), gv.ravel()]
        A = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[a, b, a, b], np.r_[a, b, b, a])), shape=(nx * ny,) * 2).tocsr()
        f, u = np.where(fixed.ravel())[0], np.where(~fixed.ravel())[0]
        lu = sla.splu(A[u][:, u].tocsc())
        C = np.zeros((len(cx), len(cx)))
        for i in range(len(cx)):
            v = np.zeros(nx * ny)
            v[cond.ravel() == i + 1] = 1
            v[u] = lu.solve(-(A[u][:, f] @ v[f]))
            q = A @ v
            for j in range(len(cx)):
                C[j, i] = q[cond.ravel() == j + 1].sum() * 8.854e-12
        return C
    C, C0 = cap(False), cap(True)
    return C, np.linalg.inv(C0) / 2.998e8 ** 2


C1, L1 = field(0.15)
Z0, TD = float(np.sqrt(L1[0, 0] / C1[0, 0])), float(np.sqrt(L1[0, 0] * C1[0, 0])) / 1e3      # ohm, s/mm
C2, L2 = field(0.15, 0.13)
print('0.15 mm track: Z0 %.0f ohm, %.2f ps/mm, %.0f fF/mm | pair at 0.13 mm gap: Cm/C %.2f, Lm/L %.2f' % (Z0, TD * 1e12, C1[0, 0] * 1e12, -C2[0, 1] / C2[0, 0], L2[0, 1] / L2[0, 0]))
W, H = 0.15, 0.2104
hj = 60 / np.sqrt((4.4 + 1) / 2 + (4.4 - 1) / 2 / np.sqrt(1 + 12 * H / W)) * np.log(8 * H / W + W / (4 * H))
check('Field solver vs Hammerstad formula (Z0)', round(Z0, 1), '%.1f ohm +-12 %%' % hj, abs(Z0 / hj - 1) < .12, ' ohm')


def line(vdrv, rs, tr, td_mm, cl, period, module_mm=40, extra='', n_bits=6):
    """push-pull driver -> module track -> board track -> load."""
    td1, td2 = module_mm * TD, td_mm * TD
    n = '''Vs s 0 PULSE(0 %g 1n %g %g %g %g)
Rs s a %g
T1 a 0 b 0 Z0=55 TD=%g
Cc b 0 0.5p
T2 b 0 c 0 Z0=%g TD=%g
Cl c 0 %gp
%s
.tran 20p %g 0 20p''' % (vdrv, tr, tr, period / 2 - tr, period, rs, td1, Z0, td2, cl, extra, n_bits * period + 1e-9)
    return spice.run(n, 'v(c)')


def swing(name, rs, tr, mm, cl, f):
    T, v = line(3.3, rs, tr, mm, cl, 1 / f)
    p = 1 / f
    m = T > 2 * p
    hi, lo = v[m].max(), v[m].min()
    # ring-back: after each edge has crossed VIH, the lowest value during the high phase (until the next falling edge)
    rb = 9.0
    lowb = -9.0
    dl = (40 + mm) * TD
    for k in range(2, 5):
        t0 = 1e-9 + k * p + dl
        w = (T > t0 + 0.30 * p / 2 + tr) & (T < t0 + p / 2 - 0.05 * p)
        rb = min(rb, v[w].min())
        w = (T > t0 + p / 2 + 0.30 * p / 2 + tr) & (T < t0 + p - 0.05 * p)
        lowb = max(lowb, v[w].max())
    check(name + ': overshoot', round(float(max(hi - 3.3, -lo)), 2), '< 0.6 V beyond the rails', max(hi - 3.3, -lo) < 0.6, ' V')
    check(name + ': high/low when sampled', '%.2f / %.2f' % (rb, lowb), '> 2.31 / < 0.99 V', rb > VIH and lowb < VIL, ' V')
    return T, v


traces = {}
sd = {n: length(n) for n in ('SDC_CLK', 'SDC_CMD', 'SDC_D0', 'SDC_D1', 'SDC_D2', 'SDC_D3')}
print('SD track lengths mm', {k: round(v, 1) for k, v in sd.items()})
traces['sd_fast'] = swing('SD clock 50 MHz, HIGH drive speed (25 ohm, 0.8 ns)', 25, 0.8e-9, sd['SDC_CLK'], 10, 50e6)
swing('SD clock 50 MHz, default drive (45 ohm, 1.5 ns)', 45, 1.5e-9, sd['SDC_CLK'], 10, 50e6)
traces['sd_term'] = swing('SD clock 50 MHz, HIGH drive + 33 ohm series', 58, 0.8e-9, sd['SDC_CLK'], 10, 50e6)
sk = (max(sd.values()) - sd['SDC_CLK']) * TD * 1e12, (min(sd.values()) - sd['SDC_CLK']) * TD * 1e12
# high-speed 50 MHz: card input set-up 6 ns / hold 2 ns; output delay max 14 ns; H7 SDMMC drives data on the falling edge
rt = 2 * (40 + max(sd.values())) * TD * 1e9
check('SD 50 MHz read: card delay + round trip', round(14 + rt, 1), '< 20 ns (needs delay block above)', 14 + rt < 20, ' ns')
hold, setup = 10 - 3 + sk[1] / 1000 - 2, 10 - 3 - sk[0] / 1000 - 6
check('SD 50 MHz write: hold margin at the card', round(hold, 2), '> 0 ns (3 ns H7 output spread)', hold > 0, ' ns')
check('SD 50 MHz write: set-up margin at the card', round(setup, 2), '> 0 ns (3 ns H7 output spread)', setup > 0, ' ns')
spi = length('SPI1_SCK')
traces['spi'] = swing('IMU SPI clock 16 MHz, default drive (45 ohm, 1.5 ns)', 45, 1.5e-9, spi, 5, 16e6)
swing('IMU SPI clock 16 MHz, HIGH drive speed (25 ohm, 0.8 ns)', 25, 0.8e-9, spi, 5, 16e6)
rt = 2 * (40 + max(spi, length('SPI1_CIPO'))) * TD * 1e9
check('IMU SPI read at 16 MHz: IMU 18 ns + round trip', round(18 + rt, 1), '< 31.2 ns (half clock)', 18 + rt < 31.2, ' ns')
m = max(length('M%d' % i) for i in (1, 2, 3, 4))
T, v = spice.run('''Vs s 0 PULSE(0 3.3 1n 2n 2n 1.6u 3.33u)
Rs s a 35
T1 a 0 b 0 Z0=55 TD=%g
T2 b 0 c 0 Z0=%g TD=%g
T3 c 0 e 0 Z0=110 TD=0.75n
Ce e 0 50p
Re e 0 100k
.tran 100p 3.4u 0 100p''' % (40 * TD, Z0, m * TD), 'v(e)')
set_ = float(T[(T < 1.5e-6) & (np.abs(v - 3.3) > 0.33)].max() - 1e-9) * 1e9
check('DShot300/600, 15 cm ESC wire: settled at the ESC after', round(set_, 1), '< 80 ns (5 % of a DShot600 bit)', set_ < 80, ' ns')

# ---- I2C: rise time against bus capacitance, and SDA -> SCL crosstalk where they run side by side
cb = (length('I2C0_SCL')) * C1[0, 0] * 1e9 + 40 * 0.1 + 5 + 5 + 10
for ext, nm in ((0, 'board only'), (60, 'GPS on 30 cm cable'), (160, 'GPS + second I2C device, 80 cm')):
    C = cb + ext
    tr = 0.8473 * 2200 * C * 1e-3
    check('I2C rise time, %s (%.0f pF)' % (nm, C), round(tr), '< 300 ns (400 kHz), < 1000 (100 kHz)', tr < (300 if ext < 100 else 1000), ' ns')
par = 0.0
S = [s for s in B['segs'] if s[0] == 'I2C0_SCL']
D = [s for s in B['segs'] if s[0] == 'I2C0_SDA']
for s in S:
    for k in np.arange(0, np.hypot(s[4] - s[2], s[5] - s[3]), 0.1):
        ln = np.hypot(s[4] - s[2], s[5] - s[3])
        px, py = s[2] + (s[4] - s[2]) * k / ln, s[3] + (s[5] - s[3]) * k / ln
        for q in D:
            if q[1] == s[1]:
                l2 = np.hypot(q[4] - q[2], q[5] - q[3]) or 1e-9
                u = max(0, min(1, ((px - q[2]) * (q[4] - q[2]) + (py - q[3]) * (q[5] - q[3])) / l2 ** 2))
                if np.hypot(px - q[2] - u * (q[4] - q[2]), py - q[3] - u * (q[5] - q[3])) < 0.35:
                    par += 0.1
                    break
cm = -C2[0, 1] * 1e9 * par
T, v = spice.run('''Vd g 0 PULSE(0 1 1u 5n 5n 1u 2u)
S1 sda x g 0 SW
Rx x 0 20
.model SW SW(VT=0.5 RON=5 ROFF=100MEG)
Vp p 0 3.3
R1 p sda 2.2k
R2 p scl 2.2k
C1 sda 0 %gp
C2 scl 0 %gp
Cm sda scl %gp
.tran 1n 1.6u 0 1n''' % (cb, cb, cm + 0.0), 'v(scl)')
dipv = float(3.3 - v[T > 0.9e-6].min())
check('I2C crosstalk SDA->SCL (%.0f mm side by side, %.1f pF)' % (par, cm), round(dipv, 2), '< 0.99 V dip (noise margin)', dipv < 0.99, ' V')

# ---- CAN 1 Mbit/s: SN65HVD230, 2 m bus.  Dominant VOD into the real load, and recessive decay with only our 120 ohm
for far, nm in ((120, 'both ends terminated'), (1e6, 'only this board terminated')):
    T, v = spice.run('''Vt g 0 PULSE(0 1 50n 5n 5n 1u 2u)
Vh h 0 PWL(0 0 50n 0 80n 2.3 1050n 2.3 1080n 0)
Rh h h2 14
S1 h2 can g 0 SW
.model SW SW(VT=0.5 RON=1 ROFF=1MEG)
Rt can 0 120
Cn can 0 40p
T1 can 0 far 0 Z0=120 TD=11n
Rf far 0 %g
Cf far 0 100p
.tran 1n 2u 0 1n''' % far, 'v(can)', 'v(far)')[0::2]
    dom = float(np.interp(0.9e-6, T, v))
    after = T[(T > 1.055e-6) & (v > 0.5)]
    td = float(after.max() - 1.055e-6) * 1e9 if len(after) else 0
    check('CAN dominant level, ' + nm, round(dom, 2), '> 1.2 V (0.9 V detected)', dom > 1.2, ' V')
    check('CAN back to recessive, ' + nm, round(td), '< 200 ns (sample point 750 ns)', td < 200, ' ns')

# ---- battery / current sense: tolerance and filter
rng = np.random.default_rng(1)
n = 20000
r8, r9 = 100e3 * (1 + rng.uniform(-.01, .01, n)), 10e3 * (1 + rng.uniform(-.01, .01, n))
vr = 2.5 * (1 + rng.uniform(-.002, .002, n))
err = (r9 / (r8 + r9)) * 11 * 2.5 / vr - 1
check('Battery voltage reading, worst of 20000 boards', round(float(np.abs(err).max() * 100), 2), '< 2.5 % before calibration', np.abs(err).max() < .025, ' %')
check('Battery pin voltage at 6S full (25.2 V)', round(25.2 / 11, 2), '< 2.50 V ADC reference', 25.2 / 11 < 2.5, ' V')
check('Current input: pin current if the ESC drives 5 V', round((5 - 3.6) / 10e3 * 1e3, 2), '< 5 mA injection limit', (5 - 3.6) / 10e3 < 5e-3, ' mA')
T, v = spice.run('''Vs s 0 AC 1
V1 a 0 PULSE(0 1 1m 1u 1u 1 2)
R1 a b 9.09k
C1 b 0 100n
.tran 5u 9m 0 5u''', 'v(b)')
t63 = float(T[np.argmax(v > 0.632)] - 1e-3) * 1e3
check('Battery filter time constant', round(t63, 2), '0.91 ms by hand', abs(t63 - .909) < .03, ' ms')

# ---- buzzer: 85 mA, coil-type worst case 1 mH through Q1, D4 catches the kick
for d4 in (1, 0):
    T, v = spice.run('''V5 p 0 4.85
Lb p x 1m
Rb x d 50
%s
Cd d 0 30p
S1 d 0 g 0 SW
.model SW SW(VT=0.5 RON=2 ROFF=10MEG)
Vg g 0 PULSE(0 1 1u 50n 50n 200u 400u)
.model DS D(IS=2.5n RS=0.6 N=1.75)
.tran 20n 230u 0 20n''' % ('Dd d p DS' if d4 else ''), 'v(d)')
    if d4:
        check('Buzzer switch-off spike on Q1 (with D4)', round(float(v.max()), 1), '< 60 V (2N7002)', v.max() < 60, ' V')
    else:
        print('  (without D4 it would reach %.0f V)' % v.max())
json.dump(dict(Z0=Z0, ps_per_mm=TD * 1e12, tests=RES), open(os.path.join(OUT, 'signals.json'), 'w'), indent=1)
np.savez(os.path.join(OUT, 'signals.npz'), **{k: np.array(v) for k, v in traces.items()})
