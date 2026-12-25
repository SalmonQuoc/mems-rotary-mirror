"""Drive tether: pushed or pulled? Top view, shape when it bends up, force limits, and why a bridge would block it.
Usage: python fig_tether_push_pull.py <layout.gds> <output folder>      (needs gdstk, shapely, matplotlib, scipy)
"""

import sys
from concurrent.futures import ThreadPoolExecutor
import fig_sections as F
from fig_sections import G, LAYER as K, LineString, U, box, plt
from colours import tint
from drive_tether_3d import CASES, PUSH, W_T, YA, tether

plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['DejaVu Sans'], 'font.size': 11})
PINK, DARK, GREY = '#d81b60', '#222', '#8a939b'
STEP, MOVE = 3.2, 8  # force of a normal step [uN]; the pawl moves this far towards the wheel [um]
fig = plt.figure(figsize=(9, 8.3))
top = fig.add_axes([0.02, 0.705, 0.96, 0.25])
side = fig.add_axes([0.02, 0.375, 0.45, 0.24])
bars = fig.add_axes([0.69, 0.40, 0.295, 0.17])
cut = fig.add_axes([0.02, 0.012, 0.96, 0.25])
line = dict(arrowstyle='-', lw=0.9)

# ---------- (a) top view of the layout ----------
x0, x1, y0, y1 = -322, 30, -293, -211


def draw(ax, g, colour, z):
    for p in getattr(g, 'geoms', [g]):
        if p.area > 0.05:
            path = F.Path.make_compound_path(
                *[F.Path(list(r.coords), closed=True) for r in [p.exterior, *p.interiors]]
            )
            ax.add_patch(F.PathPatch(path, fc=colour, ec=DARK, lw=0.6, zorder=z))


for z, layer in enumerate(('POLY1', 'POLY2'), 1):
    draw(top, G[layer].intersection(box(x0, y0, x1, y1)), K[layer.lower()], z)
top.set(xlim=(x0, x1), ylim=(y0, y1), aspect='equal')
top.axis('off')
for a, b, y, text, c in (
    (-262, -222, -233, 'Push (way forward): the tether is pressed', GREY),
    (-222, -262, -276, 'Pull (way back): the tether is stretched', PINK),
):
    top.annotate('', (b, y), (a, y), arrowprops=dict(arrowstyle='-|>', color=c, lw=2.2, mutation_scale=16))
    top.text(-215, y, text, color=DARK if c == GREY else c, va='center')
for text, xy, xt in (
    ('Drive bar', (-300, YA), (-302, -242)),
    ('Drive tether, 250 × 2.5 µm', (-150, YA), (-150, -245.5)),
    ('Drive pawl', (-30, -246), (-64, -243)),
    ('Teeth of the wheel', (-52, -221), (-134, -217)),
    ('Pusher tether', (-23, -282), (-56, -287)),
    ('Brake pawl', (18, -262), (18, -289)),
):
    top.annotate(text, xy, xt, ha='center', va='center', arrowprops=line, zorder=9)

# ---------- (b) shape at the buckling force, (c) force limits: 3D model ----------
jobs = [(s, held, b) for s, b in CASES.values() for held in (False, True)]
with ThreadPoolExecutor() as pool:
    result = list(pool.map(lambda j: tether(*j), jobs))
for (force, X, shape), c, text, xy in (
    (result[0], PINK, 'The pawl can move up', (0, 1.08)),
    (result[1], K['poly2'], 'The teeth hold the pawl', (-240, 1.08)),
):
    on = (abs(X[:, 1] - YA) < 0.01) & (abs(X[:, 2] - 2) < 0.01) & (X[:, 0] > -330) & (X[:, 0] < -12)
    order = X[on][:, 0].argsort()
    x, z = X[on][order][:, 0], shape[on][order][:, 2]
    side.plot(x, z / z[abs(z).argmax()], color=c, lw=2.2)
    side.text(
        *xy,
        f'{text}:\n{force:.0f} µN',
        color=c,
        ha='right' if c == PINK else 'center',
        va='bottom',
        fontsize=10,
    )
side.plot([-330, -12], [0, 0], color=GREY, lw=1.2, ls='--')
side.set(xlim=(-332, 0), ylim=(-0.45, 1.6))
side.axis('off')
for a, b, text in ((-330, -282, 'Bar'), (-282, -36, 'Tether'), (-36, -10, 'Pawl')):
    side.annotate(
        '',
        (a, -0.14),
        (b, -0.14),
        arrowprops=dict(arrowstyle='<->', lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=7),
    )
    side.text((a + b) / 2, -0.32, text, ha='center', va='center', fontsize=10)

names = ['Push', 'Push, with a bridge\nnext to the bar', 'Pull']
for i, (name, c) in enumerate(zip(names, (GREY, GREY, PINK))):
    low, high = result[2 * i][0], result[2 * i + 1][0]
    bars.barh(-i, high - low, left=low, color=c, height=0.55)
    bars.text(high * 1.12, -i, f'{low:.0f} to' + ('\n' if c == PINK else ' ') + f'{high:.0f} µN', va='center')
bars.axvline(PUSH, color=DARK, lw=1.2, ls='--')
bars.axvline(STEP, color=DARK, lw=1.2, ls=':')
bars.set_xscale('log')
bars.set_yticks([0, -1, -2], names)
bars.set(xlim=(2, 1500), ylim=(-2.5, 0.5))
bars.set_xticks([3, 10, 30, 100, 300], ['3', '10', '30', '100', '300'])
bars.minorticks_off()
for x, text, ha in (
    (STEP * 1.35, f'Normal step:\n{STEP} µN', 'right'),
    (PUSH * 0.85, f'Highest push:\n{PUSH:.0f} µN', 'left'),
):
    bars.text(x, 0.58, text, ha=ha, va='bottom', fontsize=9.5)
bars.set_xlabel('Buckling force [µN]')
bars.spines[['top', 'right']].set_visible(False)

# ---------- (d) section through a bridge near the pawl, films grown on the layout ----------
XB, lower, upper = -58, YA - W_T / 2 - 3, YA + W_T / 2 + 12  # inner edges of the two feet
G['POLY2'] = U([G['POLY2'], box(XB - 7, lower - 9, XB + 7, upper + 9)])
G['ANCHOR2'] = U([G['ANCHOR2'], box(XB - 2, lower - 4, XB + 2, lower), box(XB - 2, upper, XB + 2, upper + 4)])
films = F.flow(LineString([(XB, -280), (XB, -224)]))[5]
F.panel(cut, films, 0, 56, 1, 11.5)
cut.set_ylim(-1.6, 10.2)
cut.axis('off')
wall = 25.25 + 0.75  # inside of the bridge; the tether ends at 25.25 on this line
cut.annotate(
    '',
    (25.25 + MOVE, 2.1),
    (25.25, 2.1),
    arrowprops=dict(arrowstyle='-|>', color=PINK, lw=2, shrinkA=0, shrinkB=0, mutation_scale=13),
)
cut.text(26.4, 1.32, f'Needed: {MOVE} µm', color=PINK, va='center', fontsize=10.5)
for a, b in ((23.6, 25.25), (wall + 1.65, wall)):
    cut.annotate(
        '',
        (b, 4.05),
        (a, 4.05),
        arrowprops=dict(arrowstyle='-|>', color='w', lw=1.2, shrinkA=0, shrinkB=0, mutation_scale=8),
        zorder=9,
    )
cut.annotate(
    'Only 0.75 µm free', (25.62, 4.05), (33.5, 8.8), ha='left', va='center', arrowprops=line, zorder=9
)
cut.annotate('Tether (Poly1)', (24, 3.0), (11.0, 8.8), ha='center', va='center', arrowprops=line, zorder=9)
cut.annotate('Bridge (Poly2)', (43.5, 4.2), (49.0, 7.6), ha='center', va='center', arrowprops=line, zorder=9)
cut.annotate('Foot on the chip', (39.2, 1.2), (47.5, 1.9), ha='left', va='center', arrowprops=line, zorder=9)
for y, text in ((1.0, 'Nitride'), (-0.85, 'Silicon')):
    cut.text(0.6, y, text, va='center', fontsize=10)
for x, y, text in (
    (0.02, 0.970, '(a) Drive tether from above'),
    (0.02, 0.645, '(b) Side view when it bends up'),
    (0.51, 0.645, '(c) Force at which a part buckles'),
    (0.02, 0.290, '(d) Section through a bridge near the pawl: it would block the tether'),
):
    fig.text(x, y, text, fontsize=12, weight='bold')
fig.savefig(sys.argv[2] + '/tether_push_pull.png', dpi=300)
print('; '.join(f'{n}: {result[2 * i][0]:.0f} to {result[2 * i + 1][0]:.0f} uN' for i, n in enumerate(CASES)))
