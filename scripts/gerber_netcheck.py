"""Rebuild the board's wiring from the Gerber zip that goes to the factory and compare it with design.py.

  python scripts/gerber_netcheck.py [gerbers.zip]        about 25 s, exit code 0 = clean
  python scripts/gerber_netcheck.py --selftest           plants a short, an open, copper at the edge and a missing mask opening

Run it on every zip before uploading.  KiCad's own check is not enough: KiCad 7.0.2 filled the +5V pour on top of the
GND edge ring on B.Cu, and its DRC never compares pours of different priority, so a dead short between +5V and GND sat
in every Gerber until 2026-12-24 with a clean DRC, ERC and DFM report.

Only the Gerber and drill files are read for copper (own small RS-274X reader, no KiCad code): each copper layer is
drawn at 100 px/mm, copper islands are labelled, layers are joined at the plated holes, then every pad position from
the .kicad_pcb is looked up.  Nets come from design.py, not from the board file.
"""
import os
import re
import sys
import math
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import design as D
import sexp

S, OX, OY = 100.0, 0.5, 0.5                              # pixels per mm, margin around the board in mm
W, H = int((D.BOARD_W + 2 * OX) * S), int((D.BOARD_H + 2 * OY) * S)
CU = ('F_Cu.gtl', 'In1_Cu.g2', 'In2_Cu.g3', 'B_Cu.gbl')
OTHER = ('F_Mask.gts', 'B_Mask.gbs', 'F_Paste.gtp', 'B_Paste.gbp')
MIN_GAP, MIN_RING, MIN_HOLE = 0.10, 0.065, 0.20         # mm; the drawing resolves 0.01 mm
MIN_EDGE = 0.40                                         # JLCPCB's rule for V-cut edges: they add break-off rails to boards under 70 x 70 mm
MIN_DRILL = 0.30                                        # one smaller hole adds JLCPCB's small-via charge ($37 on 5 boards)


def px(x, y):
    return (x + OX) * S, (OY - y) * S                    # Gerber y points up, image y down


# ---------------------------------------------------------------- Gerber and drill reader
def evaluate(expr, args):
    e = re.sub(r'\$(\d+)', lambda m: '(%r)' % (args[int(m[1]) - 1] if int(m[1]) <= len(args) else 0.0), expr)
    return float(eval(re.sub('[xX]', '*', e), {'__builtins__': {}}))


def turned(pts, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def macro(body, args):
    out = []
    for prim in body:
        if prim.startswith('0'):                         # comment
            continue
        v = [evaluate(q, args) for q in prim.split(',')]
        if v[0] == 1:
            out.append(('c', turned([(v[3], v[4])], v[5] if len(v) > 5 else 0)[0], v[2] / 2))
        elif v[0] == 4:
            n = int(v[2])
            out.append(('p', turned([(v[3 + 2 * i], v[4 + 2 * i]) for i in range(n + 1)], v[5 + 2 * n])))
        elif v[0] == 20:
            w, x1, y1, x2, y2, r = v[2:8]
            L = math.hypot(x2 - x1, y2 - y1)
            if L > 1e-9:
                nx, ny = -(y2 - y1) / L * w / 2, (x2 - x1) / L * w / 2
                out.append(('p', turned([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], r)))
        else:
            raise SystemExit('Gerber macro primitive %d is not supported' % v[0])
    return out


def fill(arr, contour):
    """exact even-odd fill (Pillow's polygon fill is unreliable on pours with linked holes)"""
    q = np.array([px(*c) for c in contour])
    if np.hypot(*(q[0] - q[-1])) > 1e-9:
        q = np.vstack([q, q[:1]])
    a, b = q[:-1], q[1:]
    keep = a[:, 1] != b[:, 1]
    a, b = a[keep], b[keep]
    off = 0.500317                                       # sample line inside a pixel row, never on a vertex
    r0 = np.ceil(np.minimum(a[:, 1], b[:, 1]) - off).astype(int)
    n = np.maximum(np.ceil(np.maximum(a[:, 1], b[:, 1]) - off).astype(int) - r0, 0)
    e = np.repeat(np.arange(len(n)), n)
    row = r0[e] + np.arange(len(e)) - np.repeat(np.cumsum(n) - n, n)
    x = a[e, 0] + (row + off - a[e, 1]) * (b[e, 0] - a[e, 0]) / (b[e, 1] - a[e, 1])
    o = np.lexsort((x, row))
    row, x = row[o], np.ceil(x[o] - .5).astype(int)
    for r, i, j in zip(row[::2], x[::2], x[1::2]):
        arr[r, i:j] = 255


def render(name, txt):
    img = Image.new('L', (W, H), 0)
    dr = ImageDraw.Draw(img)
    macros = {m[1]: [q.strip().replace('\n', '') for q in m[2].split('*') if q.strip()]
              for m in re.finditer(r'%AM([^*]+)\*(.*?)%', txt, re.S)}
    ap = {}
    for m in re.finditer(r'%ADD(\d+)([A-Za-z_]\w*)(?:,([^*]*))?\*%', txt):
        a = [float(q) for q in m[3].split('X')] if m[3] else []
        if m[2] == 'C':
            ap[m[1]] = [('c', (0, 0), a[0] / 2)]
        elif m[2] == 'R':
            w, h = a[0] / 2, a[1] / 2
            ap[m[1]] = [('p', [(-w, -h), (w, -h), (w, h), (-w, h)])]
        else:
            ap[m[1]] = macro(macros[m[2]], a)            # a missing macro or another standard shape stops here
    body = re.sub(r'%(AM|ADD).*?%', '', txt, flags=re.S)
    x = y = 0.0
    cur, col, region, contour, regions, mode = None, 255, False, [], [], 1

    def stamp(shapes, ox, oy):
        for s in shapes:
            if s[0] == 'c':
                (a, b), r = px(ox + s[1][0], oy + s[1][1]), s[2] * S
                dr.ellipse([a - r, b - r, a + r, b + r], fill=col)
            else:
                dr.polygon([px(ox + p, oy + q) for p, q in s[1]], fill=col)

    def close():
        if len(contour) > 2:
            if col != 255 or name in CU and '%LPC' in txt:
                raise SystemExit('clear polarity on a copper layer or region is not supported')
            regions.append(contour)

    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith('G04'):
            continue
        if line.startswith('%'):
            if line.startswith('%LP'):
                col = 255 if line[3] == 'D' else 0
            elif line not in ('%FSLAX46Y46*%', '%MOMM*%'):
                raise SystemExit('unknown Gerber command ' + line)
            continue
        for cmd in filter(None, line.split('*')):
            if cmd in ('G36', 'G37'):
                close() if cmd == 'G37' else None
                region, contour = cmd == 'G36', []
                continue
            g = re.match(r'G0([123])', cmd)
            if g:
                mode, cmd = int(g[1]), cmd[3:]
            if cmd in ('', 'G75', 'M02'):
                continue
            m = re.fullmatch(r'D(\d\d+)', cmd)
            if m and int(m[1]) >= 10:
                cur = ap[m[1]]
                continue
            m = re.fullmatch(r'(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])', cmd)
            if not m:
                raise SystemExit('unknown Gerber word %r in %s' % (cmd, name))
            nx, ny = int(m[1]) / 1e6 if m[1] else x, int(m[2]) / 1e6 if m[2] else y
            if m[5] == '3':
                stamp(cur, nx, ny)
            elif m[5] == '2':
                if region:
                    close()
                contour = [(nx, ny)]
            else:
                pts = [(x, y), (nx, ny)]
                if mode != 1:                            # arc
                    cx, cy = x + int(m[3] or 0) / 1e6, y + int(m[4] or 0) / 1e6
                    r, a0, a1 = math.hypot(x - cx, y - cy), math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                    a1 += 2 * math.pi * ((mode == 3 and a1 <= a0) - (mode == 2 and a1 >= a0))
                    pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / 48), cy + r * math.sin(a0 + (a1 - a0) * k / 48)) for k in range(49)]
                if region:
                    contour += pts[1:]
                else:
                    if len(cur) != 1 or cur[0][0] != 'c':
                        raise SystemExit('stroke with a non-round aperture')
                    r = cur[0][2]
                    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                        stamp(cur, ax, ay)
                        stamp(cur, bx, by)
                        L = math.hypot(bx - ax, by - ay)
                        if L > 0:
                            ux, uy = -(by - ay) / L * r, (bx - ax) / L * r
                            stamp([('p', [(ax + ux, ay + uy), (bx + ux, by + uy), (bx - ux, by - uy), (ax - ux, ay - uy)])], 0, 0)
            x, y = nx, ny
    arr = np.array(img)
    for c in regions:
        fill(arr, c)
    return arr > 0


def holes_in(txt):
    tools, cur, out = {}, None, []
    for line in txt.splitlines():
        m = re.fullmatch(r'T(\d+)C([\d.]+)', line)
        if m:
            tools[m[1]] = float(m[2])
        elif re.fullmatch(r'T\d+', line):
            cur = tools.get(line[1:])
        else:
            m = re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)', line)
            if m:
                out.append((float(m[1]), float(m[2]), cur))
    return out


def around(x, y, r):
    """image window around a point and each pixel's distance from it, in mm"""
    cx, cy = px(x, y)
    x0, x1, y0, y1 = max(int(cx - r * S) - 1, 0), int(cx + r * S) + 2, max(int(cy - r * S) - 1, 0), int(cy + r * S) + 2
    yy, xx = np.mgrid[y0:min(y1, H), x0:min(x1, W)]
    return (slice(y0, y1), slice(x0, x1)), np.hypot(xx + .5 - cx, yy + .5 - cy) / S


def board_pads():
    """(ref, pad, x, y, side, half extent) of every surface pad, read straight from the .kicad_pcb text"""
    out = []
    root = sexp.parse(open(os.path.join(ROOT, 'portenta_drone_fc.kicad_pcb'), encoding='utf8').read())
    for fp in sexp.find(root, 'footprint'):
        ref = next(t[2] for t in sexp.find(fp, 'fp_text') if t[1] == 'reference')
        at = [float(v) for v in sexp.find(fp, 'at')[0][1:]] + [0.0]
        c, s = math.cos(math.radians(at[2])), math.sin(math.radians(at[2]))
        for p in sexp.find(fp, 'pad'):
            layers = sexp.find(p, 'layers')[0][1:]
            side = 'F' if 'F.Cu' in layers else 'B' if 'B.Cu' in layers else ''
            if p[1] and side:
                x, y = (float(v) for v in sexp.find(p, 'at')[0][1:3])
                w, h = (float(v) for v in sexp.find(p, 'size')[0][1:3])
                out.append((ref, p[1], at[0] + x * c + y * s, at[1] - x * s + y * c, side, min(w, h) / 2))
    return out


# ---------------------------------------------------------------- the check
def check(files, pads, say=print, gaps=True):
    bad = []
    names = {k: next(n for n in files if n.endswith(k)) for k in CU + OTHER}
    with ThreadPoolExecutor(4) as ex:
        R = dict(zip(names, ex.map(lambda k: render(k, files[names[k]]), names)))
        LAB = list(ex.map(lambda k: nd.label(R[k])[0], CU))
    pth = holes_in(files[next(n for n in files if n.endswith('-PTH.drl') and 'NPTH' not in n)])
    npth = holes_in(files[next(n for n in files if n.endswith('NPTH.drl'))])

    # islands joined by plated holes
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = a = parent[parent[a]]
        return a
    hole_root = []
    for hx, hy, d in pth:
        sl, r = around(hx, hy, d / 2)
        hit = [(li, int(v)) for li, L in enumerate(LAB) for v in np.unique(L[sl][r <= d / 2]) if v]
        for h in hit[1:]:
            parent[find(h)] = find(hit[0])
        hole_root.append(hit[0] if hit else None)

    # every pad against design.py
    want = {(p['ref'], n): p['nets'].get(n, '') for p in D.PARTS for n, _ in p['pins']}
    of_net, of_root, free, seen = defaultdict(set), defaultdict(set), defaultdict(list), set()
    for ref, num, x, y, side, _ in pads:
        if (ref, num) not in want:
            continue
        cx, cy = px(x, -y)
        li = 0 if side == 'F' else 3
        v = int(LAB[li][int(cy), int(cx)])
        if not v:
            bad.append('no copper at pad %s-%s' % (ref, num))
            continue
        seen.add((ref, num))
        root, net = find((li, v)), want[ref, num]
        if net:
            of_net[net].add(root)
            of_root[root].add(net)
        else:
            free[root].append('%s-%s' % (ref, num))
    joined = [set(p['nets'].values()) for p in D.PARTS if p['sym'] == 'JP' and 'Bridged' in p['fp']]     # on purpose
    bad += ['pad %s-%s is missing from the Gerbers' % k for k in sorted(set(want) - seen)]
    bad += ['OPEN: %s is in %d pieces' % (n, len(r)) for n, r in sorted(of_net.items()) if len(r) > 1]
    bad += ['SHORT: ' + ' + '.join(sorted(s)) for s in of_root.values() if len(s) > 1 and s not in joined]
    bad += ['no-connect pads joined to something: %s %s' % (v, sorted(of_root.get(r, ()))) for r, v in free.items()
            if len(v) > 1 or r in of_root]
    say('pads found %d of %d, nets %d, plated holes %d, unplated %d' % (len(seen), len(want), len(of_net), len(pth), len(npth)))
    name = {r: '/'.join(sorted(s)) for r, s in of_root.items()}

    # smallest gap between two nets on each layer: neighbouring pixels whose nearest copper belongs to different nets
    def gap(li):
        ids = {}
        lut = np.array([0] + [ids.setdefault(find((li, v)), len(ids) + 1) for v in range(1, int(LAB[li].max()) + 1)], np.int32)
        N = lut[LAB[li]]
        iy, ix = nd.distance_transform_edt(N == 0, return_distances=False, return_indices=True)
        near = N[iy, ix]
        best = (9.0, 0, 0)
        for a, b in (((slice(None), slice(None, -1)), (slice(None), slice(1, None))), ((slice(None, -1), slice(None)), (slice(1, None), slice(None)))):
            q = np.nonzero(near[a] != near[b])
            pa, pb = (iy[a][q], ix[a][q]), (iy[b][q], ix[b][q])
            g = (np.hypot(pa[0] - pb[0], pa[1] - pb[1]) - 1) / S
            k = int(np.argmin(g))
            best = min(best, (round(float(g[k]), 3), (int(pa[0][k]), int(pa[1][k])), (int(pb[0][k]), int(pb[1][k]))))
        back = {i: r for r, i in ids.items()}
        (y, x), n = best[1], [name.get(back[int(N[p])], 'no-connect') for p in best[1:]]
        return best[0], '%s: %.2f mm between %s and %s at (%.2f, %.2f)' % (CU[li].split('.')[0], best[0], n[0], n[1], x / S - OX, y / S - OY)
    with ThreadPoolExecutor(2) as ex:
        for g, text in ex.map(gap, range(4) if gaps else ()):
            say('smallest gap  ' + text)
            if g < MIN_GAP:
                bad.append('gap ' + text)

    small = [q for q in pth if q[2] < MIN_DRILL - 0.001]
    say('smallest plated hole: %.2f mm' % min(q[2] for q in pth))
    if small:
        bad.append('%d plated holes under %.2f mm, e.g. %.2f mm at (%.2f, %.2f)' % (len(small), MIN_DRILL, small[0][2], small[0][0], -small[0][1]))

    # copper ring round each plated hole, and hole walls to other nets
    ring, wall = [], []
    for (hx, hy, d), first in zip(pth, hole_root):
        if first is None:
            bad.append('plated hole without copper at (%.2f, %.2f)' % (hx, -hy))
            continue
        sl, r = around(hx, hy, d / 2 + 0.6)
        for li in range(4):
            L = LAB[li][sl]
            ring.append((round(float(r[L == 0].min() if (L == 0).any() else 9) - d / 2, 3), CU[li].split('.')[0], hx, -hy))
            other = np.isin(L, [int(v) for v in np.unique(L) if v and find((li, int(v))) != find(first)])
            if other.any():
                wall.append((round(float(r[other].min()) - d / 2, 3), CU[li].split('.')[0], hx, -hy))
    for x, y, d in npth:
        sl, r = around(x, y, d / 2 + 0.6)
        wall += [(round(float(r[LAB[li][sl] > 0].min()) - d / 2, 3), CU[li].split('.')[0] + ' (unplated hole)', x, -y)
                 for li in range(4) if (LAB[li][sl] > 0).any()]
    for text, v, low in (('ring round a plated hole', ring, MIN_RING), ('hole wall to other copper', wall, MIN_HOLE - 0.01)):
        say('smallest %s: %.3f mm on %s at (%.2f, %.2f)' % ((text,) + min(v)))
        bad += ['%s only %.3f mm on %s at (%.2f, %.2f)' % ((text,) + q) for q in sorted(v) if q[0] < low]

    # A metal screw joins all copper under its head, nut and spacer once they wear through the solder mask.  Radii:
    # M3 nut corners; M2 round 3 mm spacer on top (README, 'Snap-on interface'), M2 nut corners below.
    for x, y, d in npth:
        nets = set()
        for li, size in ((0, 3.18 if d > 3 else 1.5), (3, 3.18 if d > 3 else 2.31)):
            sl, r = around(x, y, size)
            nets |= {name.get(find((li, int(v))), 'no-connect') for v in np.unique(LAB[li][sl][r <= size]) if v}
        if len(nets) > 1:
            bad.append('the screw at (%.2f, %.2f) sits on copper of %s' % (x, -y, ' + '.join(sorted(nets))))

    # copper to the board edge
    x0, y0, x1, y1 = int(OX * S), int(OY * S), int((D.BOARD_W + OX) * S), int((D.BOARD_H + OY) * S)
    edge = []
    for li in range(4):
        ys, xs = np.nonzero(LAB[li])
        d = np.minimum(np.minimum(xs - x0, x1 - 1 - xs), np.minimum(ys - y0, y1 - 1 - ys)) / S
        k = int(np.argmin(d))
        edge.append((round(float(d[k]), 3), CU[li].split('.')[0], name.get(find((li, int(LAB[li][ys[k], xs[k]]))), 'no-connect'),
                     xs[k] / S - OX, ys[k] / S - OY))
    say('copper nearest to the board edge: %.2f mm on %s (%s) at (%.2f, %.2f)' % min(edge))
    bad += ['copper only %.2f mm from the board edge on %s (%s) at (%.2f, %.2f)' % e for e in edge if e[0] < MIN_EDGE - 0.005]

    # solder mask and paste
    for side, li in (('F', 0), ('B', 3)):
        mask, paste = (R[next(k for k in OTHER if k.startswith(side + '_' + t))] for t in ('Mask', 'Paste'))
        for ref, num, x, y, s, half in pads:
            if s != side or (ref, num) not in want:
                continue
            cx, cy = px(x, -y)
            if not mask[int(cy), int(cx)]:
                bad.append('no solder-mask opening at %s-%s' % (ref, num))
            sl, r = around(x, -y, half)
            if not ref.startswith(('TP', 'JP')) and not paste[sl].any():
                bad.append('no solder paste at %s-%s' % (ref, num))
        ml, _ = nd.label(mask)
        for i, o in enumerate(nd.find_objects(ml), 1):
            nets = {name.get(find((li, int(v))), 'no-connect') for v in np.unique(LAB[li][o][ml[o] == i]) if v}
            if len(nets) > 1:
                bad.append('one %s mask opening shows %s near (%.2f, %.2f)' % (side, sorted(nets), o[1].start / S - OX, o[0].start / S - OY))
    return bad


def read(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n).decode().replace('\r\n', '\n') for n in z.namelist()}


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    path = args[0] if args else os.path.join(ROOT, 'fab', 'portenta_drone_fc_gerbers.zip')
    files, pads = read(path), board_pads()
    problems = check(files, pads)
    print('\n'.join(['FAIL: ' + os.path.basename(path)] + ['  ' + b for b in problems]) if problems else
          'PASS: the wiring in %s is exactly the design: no opens, no shorts' % os.path.basename(path))
    if '--selftest' in sys.argv:
        at = {(r, n): (x, y) for r, n, x, y, _, _ in pads}
        f, m = (next(n for n in files if n.endswith(k)) for k in ('F_Cu.gtl', 'F_Mask.gts'))
        thin = re.search(r'%ADD(\d+)C,0\.1\d*\*%', files[f])[1]
        a, b = at['U3', '1'], at['U3', '2']                                # IMU data line to its neighbour
        short = 'D%s*\nX%dY%dD02*\nX%dY%dD01*\nM02*' % (thin, a[0] * 1e6, -a[1] * 1e6, b[0] * 1e6, -b[1] * 1e6)
        brim = 'D%s*\nX10000000Y-200000D02*\nX12000000Y-200000D01*\nM02*' % thin          # 0.2 mm from the edge
        cut = lambda t: re.sub(r'TO\.N,UART1_RX\*\n(?:(?!G04).*\n)+', lambda q: re.sub(r'.*D01\*\n', '', q[0]), t)   # tracks only
        spot = 'X%dY%dD03*' % (round(at['U3', '8'][0] * 1e6), round(-at['U3', '8'][1] * 1e6))
        for what, key, edit, expect in (
                ('a short on F.Cu', f, lambda t: t.replace('M02*', short), 'no-connect pads joined'),
                ('UART1_RX tracks removed', None, cut, 'OPEN: UART1_RX'),
                ('a track along the edge', f, lambda t: t.replace('M02*', brim), 'copper only 0.1'),
                ('one mask opening removed', m, lambda t: t.replace(spot, ''), 'no solder-mask opening at U3-8')):
            broken = {n: edit(t) if key in (None, n) else t for n, t in files.items()}
            got = check(broken, pads, say=lambda *_: None, gaps=False)
            hit = broken != files and any(g.startswith(expect) for g in got)
            print('self-test, %s: %s' % (what, 'caught (%s)' % got[0] if hit else 'NOT CAUGHT %s' % got))
            problems += [] if hit else ['self-test']
    sys.exit(1 if problems else 0)
