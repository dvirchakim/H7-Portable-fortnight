"""Voltage drop and heating in the real copper (0.1 mm / 0.25 mm finite-difference mesh of all four layers + vias)."""
import json, os, sys
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla
from PIL import Image, ImageDraw
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'out', 'sim')
B = json.load(open(os.path.join(OUT, 'board.json')))
BW, BH = 68.0, 40.0
TH = [0.035, 0.0152, 0.0152, 0.035]                     # mm: 1 oz outer, 0.5 oz inner (JLC04161H-7628)
ZG = [0.2104, 1.065, 0.2104]                            # dielectric between the layers, mm
RHO = 1.72e-5 * (1 + 0.0039 * 40)                       # ohm mm at 60 C


def raster(nets, d, ss=4):
    nx, ny = int(round(BW / d)), int(round(BH / d))
    out = []
    for li in range(4):
        im = Image.new('L', (nx * ss, ny * ss), 0)
        dr = ImageDraw.Draw(im)
        k = ss / d
        for n in nets:
            for pl in B['polys'].get(n, [[], [], [], []])[li]:
                dr.polygon([(x * k, y * k) for x, y in pl], fill=255)
            for nn, l, x0, y0, x1, y1, w in B['segs']:
                if nn == n and l == li:
                    L = np.hypot(x1 - x0, y1 - y0) or 1e-9
                    ux, uy = -(y1 - y0) / L * w / 2, (x1 - x0) / L * w / 2
                    dr.polygon([((x0 + ux) * k, (y0 + uy) * k), ((x1 + ux) * k, (y1 + uy) * k), ((x1 - ux) * k, (y1 - uy) * k), ((x0 - ux) * k, (y0 - uy) * k)], fill=255)
                    for x, y in ((x0, y0), (x1, y1)):
                        dr.ellipse([(x - w / 2) * k, (y - w / 2) * k, (x + w / 2) * k, (y + w / 2) * k], fill=255)
            for nn, x, y, dr_, w in B['vias']:
                if nn == n:
                    dr.ellipse([(x - w / 2) * k, (y - w / 2) * k, (x + w / 2) * k, (y + w / 2) * k], fill=255)
        a = np.asarray(im, float).reshape(ny, ss, nx, ss).mean((1, 3)) / 255
        out.append(a)
    return np.array(out)


def pad(ref, num, net=None):
    return [p for p in B['pads'] if p[0] == ref and p[1] == num]


def drop(net, src, sinks, d=0.1):
    """src: pad (ref, num) list held at 0 V; sinks: [(ref, num, amps)].  Returns drop per sink, peak density, loss."""
    F = raster([net], d)
    nz, ny, nx = F.shape
    on = F > 0.35
    idx = -np.ones(F.shape, int)
    idx[on] = np.arange(on.sum())
    N = on.sum()
    I, J, G = [], [], []
    for l in range(4):
        s = TH[l] / RHO
        for ax in (0, 1):
            a = idx[l][:, :-1] if ax else idx[l][:-1]
            b = idx[l][:, 1:] if ax else idx[l][1:]
            fa = F[l][:, :-1] if ax else F[l][:-1]
            fb = F[l][:, 1:] if ax else F[l][1:]
            m = (a >= 0) & (b >= 0)
            I.append(a[m]); J.append(b[m]); G.append(s * 2 * fa[m] * fb[m] / (fa[m] + fb[m]))
    for nn, x, y, dr, w in B['vias']:
        if nn == net:
            j, i = min(int(y / d), ny - 1), min(int(x / d), nx - 1)
            for l, h in enumerate(ZG):
                a, b = idx[l, j, i], idx[l + 1, j, i]
                ls = [k for k in range(4) if idx[k, j, i] >= 0]
            for a_, b_ in zip(ls, ls[1:]):
                I.append([idx[a_, j, i]]); J.append([idx[b_, j, i]])
                G.append([np.pi * dr * 0.018 / RHO / sum(ZG[a_:b_])])
    I, J, G = (np.concatenate([np.atleast_1d(np.asarray(v)) for v in V]) for V in (I, J, G))
    A = sp.coo_matrix((np.r_[G, G, -G, -G], (np.r_[I, J, I, J], np.r_[I, J, J, I])), shape=(N, N)).tolil()

    def nodes(ref, num):
        r = []
        for p in pad(ref, num):
            x, y, w, h = p[4:8]
            sub = idx[p[3], int((y - h / 2) / d):int(np.ceil((y + h / 2) / d)), int((x - w / 2) / d):int(np.ceil((x + w / 2) / d))]
            r += list(sub[sub >= 0].ravel())
        return np.unique(r)
    rhs = np.zeros(N)
    A = A.tocsr()
    big = sp.lil_matrix((N, N))
    diag = np.zeros(N)
    for s in src:
        diag[nodes(*s)] = 1e5
    for r, n, a in sinks:
        k = nodes(r, n)
        rhs[k] -= a / len(k)
    ncomp, lab = sp.csgraph.connected_components(A, directed=False)
    dead = ~np.isin(lab, np.unique(lab[diag > 0]))
    diag[dead] = 1.0
    v = sla.spsolve((A + sp.diags(diag)).tocsc(), rhs)
    dv = v[I] - v[J]
    P = float((G * dv ** 2).sum())
    res = {'%s-%s' % (r, n): float(-v[nodes(r, n)].mean()) for r, n, a in sinks}
    V = np.full(F.shape, np.nan)
    V[on] = v
    heat = np.zeros(N)
    pw = G * dv ** 2 / 2
    np.add.at(heat, I, pw); np.add.at(heat, J, pw)
    HM = np.zeros(F.shape)
    HM[on] = heat
    drop.heat = HM
    jm = 0
    for l in range(4):                                  # A/mm of width, turned into IPC-style temperature rise elsewhere
        gx = np.abs(np.diff(V[l], axis=1)) / d * TH[l] / RHO
        gy = np.abs(np.diff(V[l], axis=0)) / d * TH[l] / RHO
        g = np.hypot(np.nan_to_num(gx[:-1]), np.nan_to_num(gy[:, :-1]))
        jm = max(jm, float(np.percentile(g[g > 0], 99.5) / TH[l]) if (g > 0).any() else 0)
    return res, P, jm, V


def report(title, net, src, sinks, limit_mv, d=0.1):
    r, P, jm, V = drop(net, src, sinks, d)
    w = max(r, key=r.get)
    ok = r[w] * 1e3 < limit_mv
    print('%-50s worst %-6s %6.1f mV (limit %d)  loss %5.0f mW  peak %4.0f A/mm2  %s' % (title, w, r[w] * 1e3, limit_mv, P * 1e3, jm, 'pass' if ok else 'FAIL'))
    return dict(test=title, worst=w, drop_mV=round(r[w] * 1e3, 1), limit_mV=limit_mv, loss_mW=round(P * 1e3), peak_A_mm2=round(jm), all={k: round(v * 1e3, 1) for k, v in r.items()}, ok=bool(ok))


def battery(title, start, amps, rds, limit_mv):
    """battery input -> F1 (15 mohm) -> Q2 || Q3 (rds ohm each) -> buck: three nets in series"""
    both = [(q, n) for q in ('Q2', 'Q3') for n in '123']
    a = max(drop('VBAT_IN', [(start, '1')], [('F1', '1', amps)])[0].values())
    b = max(drop('VBAT_FUSED', [('F1', '2')], [('Q2', '5', amps / 2), ('Q3', '5', amps / 2)])[0].values())
    c = max(drop('VBAT', both, [('U1', '2', amps)])[0].values())
    parts = dict(copper=(a + b + c) * 1e3, fuse=15 * amps, transistors=rds / 2 * amps * 1e3)
    mv = sum(parts.values())
    print('%-50s %6.1f mV (limit %d): copper %.0f, fuse %.0f, transistors %.0f  %s' % ((title, mv, limit_mv) + tuple(parts.values()) + ('pass' if mv < limit_mv else 'FAIL',)))
    return dict(test=title, worst='U1-2', drop_mV=round(mv, 1), limit_mV=limit_mv, loss_mW=round(mv * amps), all={k: round(v, 1) for k, v in parts.items()}, ok=bool(mv < limit_mv))


_lu = {}


def thermal(P, h, amb, d=0.25, module=True, tracks=None):
    """P: [(ref, watts)] on the component's pads/body; h W/m2K each side.  Returns temperature maps."""
    nets = [n for n in B['polys']]
    F = raster(sorted(set(nets) | set(s[0] for s in B['segs'])), d, ss=3)
    nz, ny, nx = F.shape
    kcu, kfr, kz = 0.390, 0.0008, 0.0003                  # W/mm K
    idx = np.arange(nz * ny * nx).reshape(F.shape)
    sh = [0.105, 0.64, 0.64, 0.105]                        # FR4 thickness lumped to each layer
    I, J, G = [], [], []
    for l in range(4):
        s = kcu * TH[l] * F[l] + kfr * sh[l]
        for ax in (0, 1):
            a = (idx[l][:, :-1], idx[l][:, 1:], s[:, :-1], s[:, 1:]) if ax else (idx[l][:-1], idx[l][1:], s[:-1], s[1:])
            I.append(a[0].ravel()); J.append(a[1].ravel()); G.append((2 * a[2] * a[3] / (a[2] + a[3])).ravel())
    for l, z in enumerate(ZG):
        g = np.full((ny, nx), kz * d * d / z)
        for nn, x, y, dr, w in B['vias']:
            g[min(int(y / d), ny - 1), min(int(x / d), nx - 1)] += kcu * np.pi * dr * 0.018 / z
        I.append(idx[l].ravel()); J.append(idx[l + 1].ravel()); G.append(g.ravel())
    I, J, G = map(np.concatenate, (I, J, G))
    N = idx.size
    A = sp.coo_matrix((np.r_[G, G, -G, -G], (np.r_[I, J, I, J], np.r_[I, J, J, I])), shape=(N, N)).tocsc()
    diag = np.zeros(F.shape)
    ht = np.full((ny, nx), h)
    if module:                                              # under the H7: 3.5 mm gap, little air movement
        ht[int(7.3 / d):int(32.7 / d), int(0.98 / d):int(67.02 / d)] = h * 0.45
    diag[0] = ht * 1e-6 * d * d
    diag[3] = h * 1e-6 * d * d
    q = np.zeros(F.shape)
    spots = {}
    for ref, w in P:
        ps = [p for p in B['pads'] if p[0] == ref]
        if ref == 'U1':
            ps = [p for p in ps if p[1] == '9'] * 3 + [p for p in ps if p[1] != '9'][:0]
        l = ps[0][3]
        m = np.zeros((ny, nx))
        for p in ps:
            x, y, ww, hh = p[4:8]
            m[int((y - hh / 2) / d):int(np.ceil((y + hh / 2) / d)), int((x - ww / 2) / d):int(np.ceil((x + ww / 2) / d))] = 1
        q[l] += w * m / m.sum()
        spots[ref] = (l, m > 0)
    if tracks is not None:                                  # track loss map from drop(), 0.1 mm mesh -> this mesh
        for l, j, i in np.argwhere(tracks > 0):
            q[l, min(int((j + .5) * .1 / d), ny - 1), min(int((i + .5) * .1 / d), nx - 1)] += tracks[l, j, i]
    if (h, module) not in _lu:                              # one factorisation per cooling case
        _lu[h, module] = sla.splu(A + sp.diags(diag.ravel()).tocsc())
    T = amb + _lu[h, module].solve(q.ravel()).reshape(F.shape)
    bal = float((diag * (T - amb)).sum() / max(q.sum(), 1e-9))
    return T, {r: float(T[l][m].mean()) for r, (l, m) in spots.items()}, bal


if __name__ == '__main__':
    R = {'drop': [], 'thermal': []}
    # solver check: a plain strip must give rho*L/(w*t)
    B['segs'].append(['_t', 0, 5, 5, 25, 5, 1.0]); B['pads'] += [['X', '1', '_t', 0, 5, 5, .1, .9], ['X', '2', '_t', 0, 25, 5, .1, .9]]
    r, *_ = drop('_t', [('X', '1')], [('X', '2', 1.0)])
    ex = RHO * 20 / 0.035
    print('solver check: strip %.2f mohm, exact %.2f' % (r['X-2'] * 1e3, ex * 1e3)); R['check'] = [r['X-2'] * 1e3, ex * 1e3]
    B['segs'].pop(); del B['pads'][-2:]
    h7 = [('J1', n) for n in ('21', '32', '41', '48')]
    ld = [('J1', n, .25) for n in ('21', '32', '41', '48')] + [('J4', '1', .15), ('J5', '1', .4), ('J6', '1', .1), ('J7', '1', .1), ('J8', '1', .1), ('J9', '1', .05), ('TP7', '1', .1)]
    R['drop'].append(report('+5V, 2 A shared out over the ports', '+5V', [('D2', '1')], ld, 100))
    R['drop'].append(report('+5V, 1.5 A at the far port (J5)', '+5V', [('D2', '1')], [('J5', '1', 1.5)], 150))
    # transistors: the data sheet's worst case, 52 mohm at -10 V and 72 mohm at -4.5 V, plus 40 % for heat
    R['drop'].append(battery('Battery feed J10 -> buck, 6S 2 A out (0.45 A)', 'J10', .45, .073, 270))
    R['drop'].append(battery('Battery feed J10 -> buck, 3S flat 1.5 A out (0.95 A)', 'J10', .95, .1, 270))
    feed = drop.heat.copy()
    R['drop'].append(battery('Battery feed TP1 pad -> buck, 3S flat 1.5 A out', 'TP1', .95, .1, 270))
    R['drop'].append(report('Buck output to D2, 2 A', '+5V_BUCK', [('L1', '2')], [('D2', '2', 2.0)], 60))
    R['drop'].append(report('GND return, 2 A ports -> battery', 'GND', [('J10', '2')], [(a, '6' if a in ('J4', 'J5') else '4', .3) for a in ('J4', 'J5', 'J6', 'J7', 'J8', 'J9')] + [('J1', n, .05) for n in ('22', '31', '42', '47')], 50))
    R['drop'].append(report('+3V3 from the module to the SD card, 0.2 A', '+3V3', [('J2', n) for n in ('23', '34', '43')], [('J11', '4', .2)], 60))
    R['drop'].append(report('Sensor rail to IMU and barometer, 10 mA', '+3V3_SENS', [('U2', '5')], [('U3', '8', .005), ('U4', '10', .005)], 5))
    # heat: converter loss from TI's efficiency curve (fig. 9-7) minus the inductor
    maps = {}
    for name, eff, io, h, amb in (('2 A, 24 V, still air, 25 C', .925, 2, 10, 25), ('2 A, 24 V, light airflow, 25 C', .925, 2, 25, 25), ('2 A, 24 V, light airflow, 45 C', .925, 2, 25, 45),
                                  ('2 A, 24 V, still air, 45 C', .925, 2, 10, 45), ('1 A, 24 V, still air, 45 C', .92, 1, 10, 45), ('1.5 A, 24 V, still air, 45 C', .925, 1.5, 10, 45), ('3 A, 24 V, light airflow, 25 C', .915, 3, 25, 25)):
        tot = 5.25 * io * (1 / eff - 1)
        pl = .057 * io * io
        pd = (0.32 + .055 * io) * io
        T, s, bal = thermal([('U1', tot - pl), ('L1', pl), ('D2', pd), ('U6', .06), ('U2', .03)], h, amb)
        tj = s['U1'] + (tot - pl) * 4.3
        tjd = s['D2'] + pd * 20
        r = dict(case=name, U1_W=round(tot - pl, 2), D2_W=round(pd, 2), U1_Tj=round(tj), D2_Tj=round(tjd), L1=round(s['L1']), board_max=round(float(T.max())), IMU=round(float(T[0][int(20 / .25), int(34 / .25)]), 1), balance=round(bal, 4), ok=bool(tj < 125 and tjd < 125))
        R['thermal'].append(r)
        maps[name] = T
        print(r)
    T0, s, bal = thermal([('U2', 1e-9)], 10, 0.0, tracks=feed)
    vb = raster(['VBAT'], .25) > .5
    rise = float(T0[vb].max())
    R['track_rise'] = round(rise, 1)
    print('battery track self-heating at the 3S rating (still air): %.1f C' % rise)
    json.dump(R, open(os.path.join(OUT, 'copper.json'), 'w'), indent=1)
    np.savez_compressed(os.path.join(OUT, 'thermal.npz'), T=maps['2 A, 24 V, still air, 25 C'].astype('f4'))
