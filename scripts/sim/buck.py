"""5.25 V buck (LMR33630A, 400 kHz) cycle by cycle: peak-current-mode control, current limits, soft start, then D2 + C8.
The loop gain is not published, so it is calibrated on TI's own measured 1 -> 3 A load step (datasheet fig. 9-24)."""
import json, os
import numpy as np
L0, DCR, ISAT = 6.8e-6, 0.057, 3.5                  # KOHER MDA5030 (LCSC page)
RH, RL, FS, HS_LIM = 0.095, 0.066, 400e3, 3.85      # datasheet: typ RDSon (DDA), minimum high-side limit
VD0, RD = 0.32, 0.055                               # SS34: about 0.43 V at 2 A (assumed typical curve)


def run(vin, load, t_end, c1=40e-6, c2=10e-6, diode=True, gm=9.0, tz=22e-6, vref=5.25, ss=None, L=L0, n=100, v0=None, lim=HS_LIM):
    """load(t) in A at the output.  gm: A of peak current per V of output error (includes the divider); tz: integrator."""
    dt = 1 / FS / n
    N = int(t_end / dt)
    T = np.arange(N) * dt
    VB, VO, IL = np.empty(N), np.empty(N), np.empty(N)
    vb = vref if v0 is None else v0
    i0 = load(0.0)
    vo = vb - (VD0 + RD * i0 if diode else 0) if v0 is None else 0.0
    il, on, integ = i0, False, (i0 + 0.3) / gm if v0 is None else 0.0
    slope = 0.6 * 5.25 / L0
    ipk = 0.0
    for k in range(N):
        t = T[k]
        ref = vref if ss is None else vref * min(1.0, t / ss)
        ph = k % n
        if ph == 0:
            e = ref - vb
            integ = min(max(integ + e / FS / tz, 0), 6.0 / gm)
            cmd = min(gm * (e + integ), lim)
            on = cmd > 0.05
        if on and (il + slope * ph * dt * 0.5 >= cmd + slope * 0.5 * 5.25 / vin / FS or il >= lim or ph > 0.98 * n):
            on = False
        Leff = L / (1 + (max(il, 0) / (ISAT * 1.35)) ** 6 * 0.6)       # 30 % drop near the rated Isat region
        if on:
            il += (vin - il * (RH + DCR) - vb) / Leff * dt
        elif il > 0 or not ss:
            il += (-vb - il * (RL + DCR)) / Leff * dt
            if il < 0 and i0 < 0.2:
                il = 0
        i_o = load(t) if vo > 1.0 or ss is None else 0.0
        if diode:
            idd = max((vb - vo - VD0) / RD, 0.0)
            vo += (idd - i_o) / c2 * dt
        else:
            idd = i_o
            vo = vb
        vb += (il - idd) / c1 * dt
        VB[k], VO[k], IL[k] = vb, vo, il
    return T, VB, VO, IL


def step(a, b, t0=0.4e-3, tr=2e-6):
    return lambda t: a if t < t0 else min(b, a + (b - a) * (t - t0) / tr)


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'out', 'sim')
    res = {}
    avg = lambda x: np.convolve(x, np.ones(100) / 100, 'same')

    def dip(T, V, t0=0.4e-3):
        a = avg(V)
        m = (T > t0) & (T < T[-1] - 5e-6)
        base = a[(T > t0 - 30e-6) & (T < t0 - 5e-6)].mean()
        d = base - a[m].min()
        rec = T[m][np.where(np.abs(a[m] - a[m][-400:].mean()) > 0.02)[0].max()] - t0 if d > 0.02 else 0
        return base, d, rec
    # calibration: TI's board, 4 x 22 uF 1210 (about 75 uF at 5 V), 8 uH, 12 V, 1 -> 3 A: about 0.17 V, about 40-50 us
    best = None
    for gm in (6, 8, 10, 12, 15):
        for tz in (15e-6, 25e-6, 40e-6):
            T, VB, VO, IL = run(12, step(1, 3), 0.65e-3, c1=75e-6, diode=False, gm=gm, tz=tz, vref=5.0, L=8e-6, n=50, lim=4.5)
            m = T > 0.35e-3
            b, d, r = dip(T, VB)
            cost = abs(d - 0.17) / 0.17 + 0.5 * abs(r - 45e-6) / 45e-6
            if best is None or cost < best[0]:
                best = (cost, gm, tz, d, r)
    _, GM, TZ, d, r = best
    print('calibrated on TI fig. 9-24: gm %.0f A/V, tz %.0f us -> dip %.0f mV (TI about 170), recovery %.0f us (TI about 45)' % (GM, TZ * 1e6, d * 1e3, r * 1e6))
    res['calibration'] = dict(gm=GM, tz_us=TZ * 1e6, dip_mV=round(d * 1e3), recovery_us=round(r * 1e6))
    kw = dict(gm=GM, tz=TZ)
    res['steady'] = []
    for vin, name in ((9.0, '3S empty'), (12.6, '3S full'), (16.8, '4S full'), (25.2, '6S full')):
        for io in (0.5, 2.0, 3.0):
            T, VB, VO, IL = run(vin, lambda t: io, 0.6e-3, **kw)
            m = T > 0.4e-3
            r = dict(vin=vin, pack=name, iout=io, il_peak=round(IL[m].max(), 2), il_ripple=round(np.ptp(IL[m]), 2), buck_ripple_mV=round(np.ptp(VB[m]) * 1e3, 1),
                     v5=round(VO[m].mean(), 3), v5_ripple_mV=round(np.ptp(VO[m]) * 1e3, 1))
            res['steady'].append(r)
            print('%-9s %4.1f A  IL peak %.2f A ripple %.2f A | buck %.3f V, ripple %4.1f mV | +5V %.3f V, ripple %4.1f mV' % (name, io, r['il_peak'], r['il_ripple'], VB[m].mean(), r['buck_ripple_mV'], r['v5'], r['v5_ripple_mV']))
    res['step'] = []
    keep = {}
    for vin, a, b in ((12.6, 0.3, 1.3), (25.2, 0.3, 1.3), (25.2, 0.5, 2.0), (9.0, 0.5, 2.0), (25.2, 1.0, 3.0)):
        for c, tag in ((40e-6, 'typ'), (26e-6, 'low')):
            T, VB, VO, IL = run(vin, step(a, b), 0.9e-3, c1=c, **kw)
            base, d, rec = dip(T, VO)
            m = T > 0.4e-3
            tail = avg(VB)[(T > 0.8e-3) & (T < 0.89e-3)]
            r = dict(vin=vin, step='%.1f->%.1f A' % (a, b), cout=tag, v5_min=round(VO[m].min(), 2), dip_mV=round(d * 1e3), tail_mVpp=round(np.ptp(tail) * 1e3, 1), il_peak=round(IL[m].max(), 2))
            res['step'].append(r)
            print('load step', r)
            if vin == 25.2 and a == 0.5 and tag == 'typ':
                keep['step'] = np.array([T, VB, VO, IL])
    res['start'] = []
    for vin in (12.6, 25.2):
        T, VB, VO, IL = run(vin, lambda t: 1.0, 7e-3, v0=0.0, ss=4e-3, n=60, **kw)
        r = dict(vin=vin, overshoot_mV=round((avg(VB).max() - 5.25) * 1e3), il_peak=round(IL.max(), 2), v5_final=round(VO[-3000:].mean(), 3))
        res['start'].append(r)
        print('start-up into 1 A', r)
    ext = [(1 + 51 * a / (12 * b)) * v for a in (.99, 1.01) for b in (.99, 1.01) for v in (.985, 1.015)]
    res['setpoint'] = [round(min(ext), 3), round(max(ext), 3)]
    print('buck set point over tolerance: %.3f .. %.3f V' % (min(ext), max(ext)))
    json.dump(res, open(os.path.join(out, 'buck.json'), 'w'), indent=1, default=float)
    np.savez(os.path.join(out, 'buck.npz'), **keep)
