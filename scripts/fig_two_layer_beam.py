"""Long beam made of two overlapping films that are joined by locks: side view, top view and buckling limit.
Usage: python fig_two_layer_beam.py <output folder>"""

import sys
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle as Rc
from colours import LAYER as K
import two_layer_beam as beam

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9.5})
PINK = '#d81b60'
fig = plt.figure(figsize=(11, 7.6))
a = fig.add_axes([0.05, 0.655, 0.93, 0.275])
t = fig.add_axes([0.05, 0.395, 0.93, 0.17])
c = fig.add_axes([0.28, 0.075, 0.62, 0.235])


def rect(ax, x, y, w, h, colour, z=1, edge='#222', lw=0.7, **more):
    ax.add_patch(Rc((x, y), w, h, fc=colour, ec=edge, lw=lw, zorder=z, **more))


V = 5  # heights are drawn 5 times larger than lengths
rect(a, -6, -0.6 * V, 212, 0.6 * V, K['nitride'])
rect(a, -6, 2 * V, 212, 2 * V, K['poly1'], 2)
rect(a, -6, 4.75 * V, 212, 1.5 * V, K['poly2'], 2)
LOCKS, FEET = (0, 50, 100, 150, 200), (25, 75, 125, 175)
for x in LOCKS:
    rect(a, x - 2, 3.97 * V, 4, 0.81 * V, K['poly2'], 3, 'none')
    for s in (-2, 2):
        a.plot([x + s] * 2, [4 * V, 4.75 * V], color='#222', lw=0.7, zorder=4)
for x in FEET:
    rect(a, x - 2, 1.25 * V, 4, 0.79 * V, K['poly1'], 3, 'none')
    a.plot([x - 2, x - 2, x + 2, x + 2], [2 * V, 1.25 * V, 1.25 * V, 2 * V], color='#222', lw=0.7, zorder=4)
a.text(62, 5.5 * V, 'Poly2, 1.5 µm', color='w', va='center', zorder=5)
a.text(62, 3 * V, 'Poly1, 2.0 µm', color='w', va='center', zorder=5)
line = dict(arrowstyle='-', lw=0.9)
a.annotate('Gap, 0.75 µm (oxide removed)', (25, 4.37 * V), (25, 7.6 * V), ha='center', arrowprops=line)
a.annotate('Lock: Poly2 goes through the oxide to Poly1', (100, 4.4 * V), (100, 7.6 * V), ha='center', arrowprops=line, zorder=6)
a.annotate('Dimple: a foot. The beam can\ngo down by only 1.25 µm', (175, 1.6 * V), (175, 7.1 * V), ha='center', arrowprops=line, zorder=6)
a.text(100, 0.75 * V, 'Gap to the chip, 2.0 µm', ha='center', va='center')
a.text(-6, -1.4 * V, 'Nitride', va='center')
a.set(xlim=(-6, 206), ylim=(-2 * V, 9 * V))
a.axis('off')
a.set_title('(a) Side view of a part of 200 µm, after the release (heights × 5)', loc='left', fontsize=10.5)

rect(t, -6, -10, 212, 20, K['poly1'])
rect(t, -6, -6, 212, 12, K['poly2'], 2)
for x in LOCKS:
    rect(t, x - 2, -2, 4, 4, 'w', 3)
for x in FEET:
    rect(t, x - 2, -2, 4, 4, 'none', 3, 'w', 1.1, ls='--')
t.set(xlim=(-6, 206), ylim=(-20, 17), aspect='equal')
t.axis('off')
t.set_title('(b) Top view, to scale. White: locks, 4 × 4 µm, every 50 µm. Dashed: dimples below Poly1, 4 × 4 µm', loc='left', fontsize=10.5)
t.text(-6, -15.5, 'Poly1 is 20 µm wide and Poly2 12 µm: the handbook asks for 4 µm of film around each via and dimple, and 4 µm of Poly1 around Poly2.', va='center', fontsize=9)

L = 400
even = lambda k: beam.critical(L, [L * i / k for i in range(1, k)])[0]
rows = [
    ('Poly1 alone', beam.critical(L, [], ((beam.T1, beam.W1),))[0], K['poly1']),
    ('Two films, no lock', even(1), '#a9b4bd'),
    ('Two films, 1 lock in the middle', even(2), '#a9b4bd'),
    ('Two films, 3 locks, every 100 µm', even(4), K['poly2']),
    ('Two films, 7 locks, every 50 µm', even(8), K['poly2']),
]
for i, (name, value, colour) in enumerate(rows):
    c.barh(-i, value, color=colour, height=0.66, zorder=2)
    c.text(value + 0.6, -i, f'{value:.1f} MPa', va='center', bbox=dict(fc='w', ec='none', pad=0.6), zorder=4)
c.set_yticks([-i for i in range(5)], [r[0] for r in rows])
c.set(xlim=(0, 54), ylim=(-4.5, 1.25))
for x, s in ((10, 'typical film: 10 MPa'), (20, 'highest value: 20 MPa')):
    c.axvline(x, color=PINK, ls='--', lw=1.2, zorder=3)
    c.text(x + 0.4, 0.85, s, color=PINK, va='center', fontsize=8.5)
c.set_xlabel('Compressive stress at which the beam buckles [MPa]')
c.spines[['top', 'right']].set_visible(False)
c.set_title('(c) Beam of 400 µm that is fixed at both ends (calculated, E = 140 GPa)', loc='left', fontsize=10.5, x=-0.37)
fig.savefig(sys.argv[1] + '/two_layer_beam.png', dpi=300)
