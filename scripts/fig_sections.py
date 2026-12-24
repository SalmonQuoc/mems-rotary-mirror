"""Three cross-sections through the real layout at six stages of the MUMPs process, and all of them after release.
Films grow by the same thickness on every surface; masks cut straight down. Film data: E2 Table 2.1, p. 34.
Usage: python fig_sections.py <layout.gds> <output folder>      (needs gdstk, shapely, matplotlib)"""

import sys, math
import gdstk
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Patch
from colours import LAYER
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union as U

plt.rcParams.update(
    {'font.family': 'serif', 'font.serif': ['DejaVu Serif'], 'font.size': 11, 'hatch.linewidth': 0.6}
)
top = gdstk.read_gds(sys.argv[1]).top_level()[0]
OUT = sys.argv[2]
L = dict(POLY0=13, ANCHOR1=43, DIMPLE=50, POLY1=45, VIA=47, ANCHOR2=52, POLY2=49, METAL=51, HOLE1=0, HOLE2=1)
G = {k: U([Polygon(p.points).buffer(0) for p in top.get_polygons(layer=v, datatype=0)]) for k, v in L.items()}
G['POLY1'] = G['POLY1'].difference(G['HOLE1'])
G['POLY2'] = G['POLY2'].difference(G['HOLE2'])
STY = {k: (c, '') for k, c in LAYER.items()}
NAME = dict(
    Si='Silicon',
    nitride='Nitride 0.6',
    poly0='Poly0 0.5',
    ox1='First oxide 2.0',
    poly1='Poly1 2.0',
    ox2='Second oxide 0.75',
    poly2='Poly2 1.5',
    metal='Metal 0.5',
)


def spans(layer, line):  # where the line crosses a mask, as distances along the line
    c = G[layer].intersection(line)
    o = []
    for s in (c.geoms if hasattr(c, 'geoms') else [c]):
        if s.length > 0.05:
            a = sorted(line.project(type(line.interpolate(0))(q)) for q in (s.coords[0], s.coords[-1]))
            o.append(a)
    return o


def flow(line):
    """returns the films after each of the six stages, seen in the section along the line"""
    n = line.length
    W = box(0, -3, n, 40)
    m = {k: U([box(a, -5, b, 40) for a, b in spans(k, line)]) for k in L}
    f = {'Si': box(-20, -3, n + 20, 0)}
    solid = f['Si']
    st = []

    def grow(name, t):
        nonlocal solid
        new = solid.buffer(t, 8).intersection(box(-20, -3, n + 20, 40))
        f[name] = new.difference(solid)
        solid = new

    def etch(name, zone):
        nonlocal solid
        f[name] = f[name].difference(zone).buffer(0)
        solid = U(list(f.values()))

    every = box(-30, -5, n + 30, 40)
    snap = lambda: st.append({k: v.intersection(W) for k, v in f.items()})
    grow('nitride', 0.6)
    grow('poly0', 0.5)
    etch('poly0', every.difference(m['POLY0']))
    snap()
    grow('ox1', 2.0)
    surf = solid  # dimple: 0.75 um down from the surface
    etch('ox1', m['DIMPLE'].difference(Polygon(surf.exterior).buffer(0).intersection(shift(surf, -0.75))))
    etch('ox1', m['ANCHOR1'])
    snap()
    grow('poly1', 2.0)
    etch('poly1', every.difference(m['POLY1']))
    snap()
    grow('ox2', 0.75)
    etch('ox2', m['VIA'])
    etch('ox2', m['ANCHOR2'])
    etch('ox1', m['ANCHOR2'])
    snap()
    grow('poly2', 1.5)
    etch('poly2', every.difference(m['POLY2']))
    cut = m['VIA'].difference(m['POLY2'])
    etch('poly1', cut)  # stacked areas: the Poly2 etch goes on through Poly1
    grow('metal', 0.5)
    etch('metal', every.difference(m['METAL']))
    snap()
    f.pop('ox1')
    f.pop('ox2')
    snap()
    return st


def shift(g, dz):
    from shapely.affinity import translate

    return translate(g, 0, dz)


def paint(ax, g, name):
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        if not isinstance(p, Polygon) or p.area < 0.02:
            continue
        v, c = [], []
        for r in [p.exterior] + list(p.interiors):
            q = list(r.coords)
            v += q
            c += [Path.MOVETO] + [Path.LINETO] * (len(q) - 2) + [Path.CLOSEPOLY]
        col, h = STY[name]
        ax.add_patch(PathPatch(Path(v, c), fc=col, ec='black', lw=0.6, hatch=h))


def panel(ax, films, x0, x1, zx, ztop=9):
    for k in STY:
        if k in films:
            paint(ax, films[k], k)
    ax.set_xlim(x0, x1)
    ax.set_ylim(-1.5, ztop)
    ax.set_aspect(zx)
    ax.set_yticks([])
    ax.tick_params(length=3, labelsize=9)
    for s in ('top', 'left', 'right'):
        ax.spines[s].set_visible(False)


STAGE = [
    '1. POLY0',
    '2. First oxide, DIMPLE, ANCHOR1',
    '3. POLY1',
    '4. Second oxide, VIA, ANCHOR2',
    '5. POLY2, then METAL',
    '6. HF release',
]


def ray(a, r0, r1):
    return LineString([(r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a))])


aD, aP = math.atan2(-203.5, -70), math.atan2(-240, -18)
SEC = {  # each section: title, pieces (line, caption, labels after release)
    'A': (
        "Section A-A': hub, wheel rim with dimple, teeth and drive pawl",
        [
            (ray(aP, -56, 56), 'hub', [('hub (Poly2)', 56, 6.9), ('wheel', 86, 2.9)]),
            (ray(aD, 196, 232), 'wheel rim', [('dimple', 19, -0.95), ('tooth', 29, 6.7)]),
            (ray(aP, 222, 258), 'pawl', [('drive pawl', 22, 7.0)]),
        ],
    ),
    'B': (
        "Section B-B': staple hinge of the mirror, mirror still flat",
        [
            (
                LineString([(35, 44), (35, 100)]),
                '',
                [
                    ('wheel', 8, 3.0),
                    ('staple (Poly2)', 22, 7.1),
                    ('hinge pin', 22, -0.95),
                    ('island', 31.5, 3.0),
                    ('mirror', 49, 3.0),
                ],
            )
        ],
    ),
    'C': (
        "Section C-C': bond pad, anchor of the hot arm, hot and cold arm",
        [
            (LineString([(-656, 45), (-616, 45)]), 'bond pad', []),
            (
                LineString([(-525.25, 28), (-525.25, 8), (-518.75, 3), (-518.75, -14)]),
                'end of the hot arm',
                [('anchor', 13, 5.0), ('hot arm', 37, 5.3)],
            ),
            (
                LineString([(-532, -49), (-494, -49)]),
                'across the arms',
                [('hot', 10, 5.4), ('cold arm', 23, 5.4), ('dimple', 23.5, -0.95)],
            ),
        ],
    ),
}
if __name__ == '__main__':
    for key, (title, pieces) in SEC.items():
        runs = [flow(l) for l, _, _ in pieces]
        gap = 7
        tot = sum(l.length for l, _, _ in pieces) + gap * (len(pieces) - 1)
        zx = dict(A=3, B=1, C=2.5)[key]
        H = 10 * zx / tot
        fig = plt.figure(figsize=(13.33, 7.5))
        cw = 0.455
        ch = cw * 13.33 * H / 7.5
        for i, st in enumerate(STAGE):
            X, Y = 0.03 + (i % 2) * 0.495, 0.70 - (i // 2) * 0.265
            x = X
            fig.text(X, Y + ch + 0.012, st, fontsize=13, weight='bold')
            for (l, cap, lab), r in zip(pieces, runs):
                w = cw * l.length / tot
                ax = fig.add_axes([x, Y, w, ch])
                panel(ax, r[i], 0, l.length, zx, 8.5)
                ax.set_xticks([])
                if i == 5:
                    for t, u, z in lab:
                        ax.text(
                            u,
                            z,
                            t,
                            ha='center',
                            va='bottom' if z > 0 else 'center',
                            fontsize=9.5,
                            color='black',
                        )
                if cap and i > 3:
                    ax.set_xlabel(cap, fontsize=10, labelpad=2)
                x += cw * (l.length + gap) / tot
                if i == 0 and l is pieces[0][0]:
                    s0 = cw / tot
        fig.text(0.03, 0.955, title, fontsize=16, weight='bold')
        fig.legend(
            handles=[
                Patch(
                    fc=STY[k][0],
                    hatch=STY[k][1],
                    ec='black',
                    lw=0.6,
                    label=NAME[k] + (' \u00b5m' if k != 'Si' else ''),
                )
                for k in STY
            ],
            loc='lower center',
            ncol=8,
            fontsize=9.5,
            frameon=False,
            bbox_to_anchor=(0.5, 0.045),
            columnspacing=1.1,
            handlelength=1.8,
        )
        fig.add_artist(plt.Line2D([0.03, 0.03 + 10 * s0], [0.035, 0.035], color='black', lw=2))
        fig.text(
            0.03 + 10 * s0 + 0.008,
            0.027,
            '10 \u00b5m, ' + ('same scale in height' if zx == 1 else 'height drawn \u00d7%g' % zx),
            fontsize=10,
        )
        if len(pieces) > 1:
            fig.text(0.97, 0.027, 'the lengths between the parts are left out', ha='right', fontsize=10)
        fig.savefig(f'{OUT}/section_{key}.png', dpi=450)
        plt.close(fig)
