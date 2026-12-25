"""Long beam for the next version: separate locks against one long lock, the flexible end, and the longest beam.
Usage: python fig_two_layer_beam.py <output folder>"""

import sys
import matplotlib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from concurrent.futures import ThreadPoolExecutor
from matplotlib.patches import Polygon, Rectangle
from colours import LAYER as K, tint
from two_layer_beam import CROSS, DESIGNS, GAP, LINE, LOCK, ROOM, T1, T2, W1, W2, longest

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})
PINK, DARK = '#d81b60', '#222'
HEAD = dict(fontsize=12, weight='bold')
fig = plt.figure(figsize=(9, 8.8))
left, right = fig.add_axes([0.01, 0.70, 0.48, 0.25]), fig.add_axes([0.51, 0.70, 0.48, 0.25])
top = fig.add_axes([0.015, 0.385, 0.60, 0.25])
cut = fig.add_axes([0.63, 0.385, 0.365, 0.25])
bars = fig.add_axes([0.335, 0.065, 0.61, 0.255])

# ---------- (a) oblique view of a piece of 62 um, heights x 2 ----------
LONG, V = 62, 2.0


def box(ax, x0, x1, y0, y1, z0, z1, colour, z, alpha=1.0, edge=DARK, lw=0.7, ls='-'):
    p = lambda x, y, h: (x + 0.62 * y, 0.42 * y + V * h)
    for face, shade in (
        ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 0.82),  # top
        ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], 1.0),  # right end
        ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], 1.0),  # front
    ):
        ax.add_patch(
            Polygon(
                [p(*q) for q in face], fc=tint(colour, shade), ec=edge, lw=lw, alpha=alpha, zorder=z, ls=ls
            )
        )


for ax, name, locks in (
    (left, 'First version: separate locks,\n4 × 4 µm, every 50 µm', [(4, 8), (54, 58)]),
    (right, 'Refined version: one long lock,\n3 µm wide', [(0, LONG)]),
):
    half = (LOCK if len(locks) > 1 else LINE) / 2
    box(ax, 0, LONG, -W1 / 2, W1 / 2, 0, T1, K['poly1'], 1)
    h = V * (T1 + GAP + T2)
    for (
        x0,
        x1,
    ) in locks:  # the lock is Poly2 as well; it is drawn dark, so that it can be seen through the film
        box(ax, x0, x1, -half, half, T1, T1 + GAP + T2, K['poly2'], 2)
    box(ax, 0, LONG, -W2 / 2, W2 / 2, T1 + GAP, T1 + GAP + T2, K['poly2'], 3, 0.38)
    ax.set(xlim=(-8, 71), ylim=(-14, 20), aspect='equal')
    ax.axis('off')
    ax.text(31, 14.5, name, ha='center', va='bottom')
line = dict(arrowstyle='-', lw=0.9)
left.annotate('Lock', (56.5, h - 1.2), (67.5, 11.8), ha='center', arrowprops=line, zorder=6)
left.annotate(
    'No lock here: this piece of\nPoly2 can bend alone',
    (31, h - 2.4),
    (31, -9.6),
    ha='center',
    va='center',
    arrowprops=line,
    zorder=6,
)
right.annotate(
    'The lock never stops:\nthe two films work as one I-beam',
    (31, h - 1.6),
    (31, -9.6),
    ha='center',
    va='center',
    arrowprops=line,
    zorder=6,
)
for ax in (left, right):
    ax.text(3.5, -2.55, 'Poly1', color='w', va='center', zorder=7, fontsize=10)
    ax.text(3.5, -2.5 + V * (T1 + GAP) + 1.45, 'Poly2', color='w', va='center', zorder=7, fontsize=10)
fig.text(0.02, 0.972, '(a) Piece of the beam, 62 µm long', **HEAD)
fig.text(0.385, 0.972, 'heights × 2, Poly2 drawn transparent')

# ---------- (b) top view, to scale ----------
L, (wc, lc) = 400, CROSS
r = lambda ax, x, y, w, h, c, z=1, e=DARK, **k: ax.add_patch(
    Rectangle((x, y), w, h, fc=c, ec=e, lw=0.7, zorder=z, **k)
)
r(top, -40, -20, 40, 40, K['poly1'])
r(top, -34, -14, 28, 28, tint(K['nitride'], 0.8), 2, ls='--')
r(top, 0, -W1 / 2, L, W1, K['poly1'], 2, 'none')
top.plot([0, L], [W1 / 2] * 2, color=DARK, lw=0.7, zorder=3), top.plot(
    [0, L], [-W1 / 2] * 2, color=DARK, lw=0.7, zorder=3
)
r(top, 0, -W2 / 2, L - 4, W2, K['poly2'], 4)
r(top, 4, -LINE / 2, L - 12, LINE, 'w', 5, 'none')
r(top, L, -lc / 2, wc, lc, K['poly1'], 2)
for s in (-1, 1):
    y = s * (lc / 2 + 14)
    r(top, L + wc / 2 - 14, y - 14, 28, 28, K['poly1'], 2)
    r(top, L + wc / 2 - 9, y - 9, 18, 18, tint(K['nitride'], 0.8), 3, ls='--')
top.annotate(
    '',
    (L + 34, 0),
    (L + 7, 0),
    arrowprops=dict(arrowstyle='<->', color=PINK, lw=1.4, mutation_scale=7, shrinkA=0, shrinkB=0),
    zorder=6,
)
top.text(L + 38, 0, 'The end moves\nby 0.06 µm', color=PINK, va='center', fontsize=10)
top.text(-40, -26, 'Fixed end', va='top')
top.annotate(
    f'Thin cross-beam in Poly1,\n{wc:.0f} × {lc:.0f} µm: the flexible end',
    (L, 40),
    (L - 24, 62),
    ha='right',
    va='center',
    arrowprops=line,
)
top.annotate('One long lock (white)', (100, 0.5), (100, 28), ha='center', arrowprops=line, zorder=8)
top.annotate(
    'Anchor',
    (L - 7, -lc / 2 - 14),
    (L - 58, -lc / 2 - 14),
    ha='center',
    va='center',
    arrowprops=line,
    zorder=8,
)
top.plot([200, 200], [-22, 22], color=PINK, lw=1.2, ls='-.', zorder=8)
top.text(200, -34, 'A–A′', color=PINK, ha='center', va='center')
top.plot([90, 190], [-62, -62], color=DARK, lw=2)
top.text(140, -74, '100 µm', ha='center', va='center')
top.set(xlim=(-42, 556), ylim=(-84, 84), aspect='equal')
top.axis('off')

# ---------- (c) cross-section, to scale ----------
z1, z2 = 2.0, 2.0 + T1 + GAP
r(cut, -14, -0.6, 28, 0.6, K['nitride'])
r(cut, -W1 / 2, z1, W1, T1, K['poly1'], 2)
x = np.linspace(
    W2 / 2, -W2 / 2, 241
)  # the film grows 1.5 um on every surface, so a groove stays above the lock
groove = np.maximum(T2, GAP + np.sqrt(T2**2 - np.clip(LINE / 2 - abs(x), 0, None) ** 2))
low = [
    (-W2 / 2, z2),
    (-LINE / 2, z2),
    (-LINE / 2, z1 + T1),
    (LINE / 2, z1 + T1),
    (LINE / 2, z2),
    (W2 / 2, z2),
]
cut.add_patch(Polygon([*low, *zip(x, z1 + T1 + groove)], fc=K['poly2'], ec=DARK, lw=0.7, zorder=2))
cut.text(-9.2, z1 + T1 / 2, 'Poly1', color='w', va='center', zorder=5)
cut.text(-5.7, z2 + T2 / 2, 'Poly2', color='w', va='center', zorder=5)
size = dict(arrowstyle='<->', lw=0.9, shrinkA=0, shrinkB=0, mutation_scale=8)
for x0, x1, y, s in (
    (-W2 / 2, W2 / 2, z2 + T2 + 1.0, f'{W2:.0f} µm'),
    (-W1 / 2, W1 / 2, 1.0, f'{W1:.0f} µm'),
):
    cut.annotate('', (x0, y), (x1, y), arrowprops=size)
    cut.text(x1 + 0.5, y, s, va='center', fontsize=10)
for y0, y1, s in ((z1, z1 + T1, '2.0'), (z1 + T1, z2, '0.75'), (z2, z2 + T2, '1.5')):
    cut.plot([11.0, 12.2], [y0] * 2, color=DARK, lw=0.6), cut.plot([11.0, 12.2], [y1] * 2, color=DARK, lw=0.6)
    cut.text(14.7 if s == '0.75' else 12.6, (y0 + y1) / 2, s, va='center', fontsize=9.5)
cut.annotate(
    f'Lock, {LINE:.0f} µm wide:\nPoly2 fills it completely',
    (0, z1 + T1 + 0.4),
    (0, 11.0),
    ha='center',
    va='center',
    arrowprops=line,
    zorder=6,
)
cut.text(-14, -1.6, 'Nitride', va='center', fontsize=10)
cut.set(xlim=(-14.2, 17.4), ylim=(-3.0, 12.6), aspect='equal')
cut.axis('off')

for x, s in ((0.02, '(b) Refined beam from above, 400 µm long'), (0.635, '(c) Section A–A′, sizes in µm')):
    fig.text(x, 0.655, s, **HEAD)

# ---------- (d) longest beam ----------
with ThreadPoolExecutor() as pool:
    values = dict(zip(DESIGNS, pool.map(longest, DESIGNS)))
colour = [K['poly1'], '#a9b4bd', tint(K['poly2'], 0.55), tint(K['poly2'], 0.55), K['poly2'], K['poly1'], PINK]
for i, (name, value) in enumerate(values.items()):
    bars.barh(-i, value, color=colour[i], height=0.68)
    bars.text(value + 15, -i, f'{round(value, -1):.0f} µm', va='center')
bars.set_yticks([-i for i in range(len(values))], list(values))
bars.set(xlim=(0, 2100), ylim=(-6.6, 0.6))
bars.set_xticks(range(0, 2001, 500))
bars.set_xlabel('Longest beam that stays straight [µm]')
bars.spines[['top', 'right']].set_visible(False)
fig.text(
    0.02, 0.338, f'(d) How long can the beam be when the film stress is {ROOM:.0f} MPa? (3D model)', **HEAD
)
fig.savefig(sys.argv[1] + '/two_layer_beam.png', dpi=300)
print('; '.join(f'{n}: {v:.0f} um' for n, v in values.items()))
