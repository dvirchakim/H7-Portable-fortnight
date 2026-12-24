"""Figures for docs/simulation from the saved results in out/sim."""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
S, D = os.path.join(ROOT, 'out', 'sim'), os.path.join(ROOT, 'docs', 'simulation')
os.makedirs(D, exist_ok=True)
plt.rcParams.update({'font.family': 'Segoe UI', 'font.size': 10, 'text.color': '#191919', 'axes.edgecolor': '#c2c2c2', 'xtick.color': '#666666', 'ytick.color': '#666666',
                     'axes.labelcolor': '#666666', 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#e7e7e7', 'grid.linewidth': .7, 'axes.axisbelow': True})
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 3.9), constrained_layout=True)
h = np.load(os.path.join(S, 'hotplug.npz'))
for k, c, nm in (('bare', '#257de0', 'Rev 0.4, unprotected'), ('now', '#f47230', 'Rev 0.7'), ('rev', '#00b894', 'Rev 0.7, pack reversed')):
    t, v = h[k]
    a.plot(t * 1e6 - 1, v, color=c, lw=2, label=nm)
a.axhline(38, color='#191919', lw=1, ls=(0, (4, 3)))
a.text(24.8, 38.7, 'Regulator limit 38 V', ha='right', fontsize=9)
a.set(xlim=(-1, 25), ylim=(-4, 56), xlabel='Time after contact (µs)', ylabel='Voltage at U1 (V)')
a.set_title('Plugging a 6S pack straight into the pads', loc='left', fontsize=11, fontweight='semibold')
a.legend(frameon=False, loc='lower right', bbox_to_anchor=(1, .1))
T, VB, VO, IL = np.load(os.path.join(S, 'buck.npz'))['step']
m = (T > .3e-3) & (T < .7e-3)
b.plot(T[m] * 1e6 - 400, VO[m], color='#257de0', lw=1.4)
b.axhline(4.1, color='#191919', lw=1, ls=(0, (4, 3)))
b.text(295, 4.12, 'H7 minimum 4.1 V', ha='right', va='bottom', fontsize=9)
b.set(xlim=(-100, 300), ylim=(4.0, 5.2), xlabel='Time after the load step (µs)', ylabel='+5V rail (V)')
b.set_title('Load jumps from 0.5 to 2 A (6S)', loc='left', fontsize=11, fontweight='semibold')
fig.savefig(os.path.join(D, 'power.png'), dpi=140)
fig, a = plt.subplots(figsize=(8.6, 4.9), constrained_layout=True)
Tm = np.load(os.path.join(S, 'thermal.npz'))['T'][3]
cm = LinearSegmentedColormap.from_list('b', ['#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'])
im = a.imshow(Tm, extent=(0, 68, 40, 0), cmap=cm)
a.grid(False)
for n, x, y in (('U1 regulator', 8.6, 15.2), ('D2 diode', 9.4, 29.6), ('U3 IMU (top side)', 34, 20)):
    v = Tm[int(y / .25), int(x / .25)]
    a.plot(x, y, 'o', ms=5, color='white', mec='#191919')
    a.text(x + 1.2, y, '%s  %.0f °C' % (n, v), va='center', fontsize=9, color='#191919', bbox=dict(boxstyle='round,pad=.25', fc='white', ec='none', alpha=.9))
a.set(xlabel='mm from the USB edge', ylabel='mm')
a.set_title('Bottom-side temperature: 2 A, still air, 25 °C room', loc='left', fontsize=11, fontweight='semibold')
fig.colorbar(im, ax=a, shrink=.8).set_label('°C')
fig.savefig(os.path.join(D, 'thermal.png'), dpi=140)
