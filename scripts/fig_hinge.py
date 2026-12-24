"""Staple hinge of the mirror: top view, section flat, section with the mirror raised. All to scale from the layout.
Usage: python fig_hinge.py <layout.gds> <output folder>"""

import sys, math
import matplotlib.pyplot as plt
from shapely.geometry import LineString, box, Polygon
from shapely.affinity import rotate, translate
from fig_sections import G, flow, paint
from colours import LAYER, OPEN, tint
import fig_masks as fm

OUT = sys.argv[2]
X, Y0, Y1 = 35, 48, 100
w = box(X - 22, Y0, X + 22, Y1)
fig = plt.figure(figsize=(13.33, 7.0))
a = fig.add_axes([0.03, 0.1, 0.27, 0.78])
fm.paint(a, box(X - 22, Y0, X + 22, Y1), fc=tint(LAYER['poly0'], 0.45), ec='none')
fm.paint(a, G['POLY1'].intersection(w), fc=tint(LAYER['poly1'], 0.75), ec='black', lw=0.8)
fm.paint(a, G['POLY2'].intersection(w), fc=LAYER['poly2'], ec='black', lw=0.8, alpha=0.6)
fm.paint(a, G['VIA'].intersection(w), fc=tint(OPEN, 0.8), ec='black', lw=0.8)
a.set_xlim(X - 22, X + 22)
a.set_ylim(Y0, Y1)
a.set_aspect(1)
a.set_xticks([])
a.set_yticks([])
for t, xy, xt in (
    ('hinge pin, 2 \u00b5m wide', (X - 7.5, 66), (X - 21, 62)),
    ('window 18 \u00d7 18 \u00b5m', (X + 7.5, 83), (X + 3, 92)),
    ('island', (X - 3, 71.5), (X - 20.5, 87)),
    ('staple (Poly2)\n12 \u00d7 30 \u00b5m', (X + 4, 57), (X + 8.5, 50)),
    ('via 4 \u00d7 3 \u00b5m', (X, 75.5), (X - 20.5, 94)),
):
    a.annotate(
        t,
        xy,
        xt,
        fontsize=10,
        arrowprops=dict(arrowstyle='-', lw=0.8),
        bbox=dict(fc='white', ec='none', pad=1),
    )
a.plot([X, X], [Y0, Y1], 'k-.', lw=0.8)
a.text(X + 0.7, Y1 - 2.2, "B'", fontsize=11)
a.text(X + 0.7, Y0 + 0.8, 'B', fontsize=11)
a.set_title('(a) Top view, mirror flat', fontsize=12, loc='left')
st = flow(LineString([(X, 44), (X, 100)]))[5]
pin, plate = 22, 2.1  # pin centre along the section; film heights from the flow
z1 = st['poly1'].bounds[1]
zc = z1 + 1


def base(ax, up):
    for k in ('Si', 'nitride', 'poly0'):
        paint(ax, st[k], k)
    pieces = list(st['poly1'].geoms)
    pieces.sort(key=lambda g: g.bounds[0])
    for g in pieces:
        g = translate(g, 0, -1.25)
        (paint(ax, g, 'poly1') if g.bounds[2] < 21 or g.bounds[0] > 25 and g.bounds[2] < 40 else None)
    paint(ax, translate(st['poly2'], 0, -1.25), 'poly2')
    for g in (box(21, zc - 1, 23, zc + 1), box(41, zc - 1, 90, zc + 1)):
        g = translate(rotate(g, 90 if up else 0, origin=(22, zc)), 0, -1.25)
        paint(ax, g, 'poly1')


b = fig.add_axes([0.34, 0.1, 0.30, 0.36])
base(b, 0)
b.set_xlim(2, 54)
b.set_ylim(-2, 12)
b.set_aspect(1)
b.axis('off')
b.set_title("(b) Section B-B', mirror flat", fontsize=12, loc='left')
for t, x, z in (('wheel', 8, 1.9), ('mirror', 48, 1.9)):
    b.text(x, z, t, ha='center', fontsize=10)
b.annotate('pin', (22, 2.6), (22, 9.5), ha='center', fontsize=10, arrowprops=dict(arrowstyle='-', lw=0.8))
b.annotate('staple', (33, 5.6), (36, 9.5), fontsize=10, arrowprops=dict(arrowstyle='-', lw=0.8))
b.annotate(
    'island, moves with the wheel',
    (31, 2.4),
    (36, -4.2),
    ha='center',
    fontsize=10,
    arrowprops=dict(arrowstyle='-', lw=0.8),
    annotation_clip=False,
)
c = fig.add_axes([0.67, 0.1, 0.32, 0.78])
base(c, 1)
c.set_xlim(2, 48)
c.set_ylim(-2, 36)
c.set_aspect(1)
c.axis('off')
c.set_title('(c) Same section, mirror raised to 90\u00b0', fontsize=12, loc='left')
c.annotate('mirror plate', (21.5, 30), (27, 31), fontsize=10, arrowprops=dict(arrowstyle='-', lw=0.8))
c.annotate(
    'window in the plate;\nthe staple passes through it',
    (22, 13),
    (26, 14),
    fontsize=10,
    arrowprops=dict(arrowstyle='-', lw=0.8),
)
c.annotate('pin', (22, 2.6), (13, 10), fontsize=10, arrowprops=dict(arrowstyle='-', lw=0.8))
for ax, x, y in ((a, X - 21, Y0 + 1.5), (b, 3, -3.6), (c, 3, -3.6)):
    ax.plot([x, x + 10], [y, y], 'k', lw=2.5, clip_on=False)
    ax.text(x + (11 if ax is not a else 0), y - (0.5 if ax is not a else -1), '10 \u00b5m', fontsize=9.5)
fig.text(
    0.335,
    0.56,
    'How it works\n1. The pin is the lower edge of the mirror plate (Poly1).\n2. The staple (Poly2) goes over the pin. Both feet stand on\n    parts of the wheel, so mirror and hinge turn with it.\n3. The second oxide, 0.75 \u00b5m, sets the gap. Half the pin\n    diagonal is 1.41 \u00b5m; the staple is 1.75 \u00b5m from the pin\n    axis. The pin can therefore turn from 0\u00b0 to 90\u00b0.',
    fontsize=9.8,
    va='bottom',
    linespacing=1.45,
)
fig.text(
    0.03,
    0.93,
    'Staple hinge, redesigned after Pister et al. (1992), Fig. 2, and Hsu et al. (1999)',
    fontsize=15,
    weight='bold',
)
fig.savefig(f'{OUT}/hinge_staple.png', dpi=450)
