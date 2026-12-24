"""Mask-by-mask top views: whole device, hinge and actuator. Strong colour = this mask, pale colour = what is already on the chip.
Usage: python fig_masks.py <layout.gds> <output folder>      (needs gdstk, shapely, matplotlib)"""

import sys
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch
from shapely.geometry import Polygon, box
from fig_sections import G
from colours import LAYER, OPEN, tint

OUT = sys.argv[2]
p1 = G['POLY1'].union(G['HOLE1'].intersection(G['POLY1'].convex_hull))
p1h = G['POLY1']
cut = p1h.difference(G['VIA'].difference(G['POLY2']))  # Poly1 after the Poly2 etch
STEP = [
    ('1. POLY0', 'POLY0', 'film kept'),
    ('2. DIMPLE', 'DIMPLE', 'oxide etched 0.75 \u00b5m deep'),
    ('3. ANCHOR1', 'ANCHOR1', 'first oxide opened'),
    ('4. POLY1 with HOLE1', 'POLY1', 'film kept'),
    ('5. VIA (POLY1_POLY2_VIA)', 'VIA', 'second oxide opened'),
    ('6. ANCHOR2', 'ANCHOR2', 'both oxides opened'),
    ('7. POLY2 with HOLE2', 'POLY2', 'film kept'),
    ('8. METAL', 'METAL', 'film kept'),
]


def paint(ax, g, **k):
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        if not isinstance(p, Polygon) or p.area < 0.05:
            continue
        v, c = [], []
        for r in [p.exterior] + list(p.interiors):
            q = list(r.coords)
            v += q
            c += [Path.MOVETO] + [Path.LINETO] * (len(q) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(v, c), **k))


VIEW = {
    'whole': ('Top view, mask by mask: whole device', (-660, -770, 494, 450), 200, 300),
    'hinge': (
        'Top view, mask by mask: one mirror hinge (x = 35 \u00b5m) with its brace hinge',
        (14, 8, 130, 130),
        20,
        0,
    ),
    'actuator': ('Top view, mask by mask: bond pad and ends of two actuators', (-655, -70, -440, 100), 50, 0),
}
for name, (title, (x0, y0, x1, y1), bar, _) in VIEW.items():
    w = box(x0, y0, x1, y1)
    fig, axs = plt.subplots(2, 4, figsize=(13.33, 7.5))
    lw = 0.15 if name == 'whole' else 0.5
    fig.subplots_adjust(0.02, 0.06, 0.98, 0.86, 0.06, 0.2)
    done = []
    for ax, (t, k, what) in zip(axs.flat, STEP):
        for d in done:
            if d in ('POLY0', 'POLY1', 'POLY2'):
                paint(
                    ax,
                    (cut if d == 'POLY1' and k == 'METAL' else G[d]).intersection(w),
                    fc=tint(LAYER[d.lower()], 0.38),
                    ec=tint(LAYER[d.lower()], 0.8),
                    lw=lw,
                )
        col = LAYER.get(k.lower(), OPEN)
        paint(
            ax,
            G[k].intersection(w),
            fc=col,
            ec=col,
            lw=0.7 if name == 'whole' and k in ('DIMPLE', 'VIA', 'ANCHOR2', 'ANCHOR1') else 0,
        )
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect(1)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f'{t}\n{what}', fontsize=11)
        done.append(k)
        if not G[k].intersects(w):
            ax.text(
                (x0 + x1) / 2,
                y0 + (y1 - y0) * 0.06,
                'nothing drawn here',
                ha='center',
                fontsize=10,
                style='italic',
                bbox=dict(fc='white', ec='none', pad=1.5),
            )
    a = axs[1, 0]
    a.plot(
        [x0 + (x1 - x0) * 0.04] * 1 + [x0 + (x1 - x0) * 0.04 + bar],
        [y0 + (y1 - y0) * 0.04] * 2,
        color='black',
        lw=3,
    )
    a.text(
        x0 + (x1 - x0) * 0.04,
        y0 + (y1 - y0) * 0.06,
        f'{bar} \u00b5m',
        fontsize=10,
        bbox=dict(fc='white', ec='none', pad=1),
    )
    fig.text(0.02, 0.955, title, fontsize=16, weight='bold')
    fig.text(
        0.02,
        0.02,
        'Strong colour: this mask. Pale: films already on the chip. Orange Poly0, green Poly1, blue Poly2, yellow metal, pink opening in the oxide. The HF release needs no mask.',
        fontsize=9.5,
    )
    fig.savefig(f'{OUT}/masks_{name}.png', dpi=450)
    plt.close(fig)
