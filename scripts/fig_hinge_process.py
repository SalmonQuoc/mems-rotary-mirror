"""How the staple hinge is made: plan view and three cuts after each process step, computed from the layout.
Films come from steps() in fig_process_flow.py, so they agree with the process-flow figures.
Writes hinge_steps_1/2/3.png, hinge_raised.png, hinge_pin_turn.png, hinge_endcap.png, section_map.png.
Usage: python fig_hinge_process.py <layout.gds> <output folder>      (needs gdstk, shapely, matplotlib)"""

import sys, math
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Patch, Circle
from shapely.geometry import box, LineString, Polygon, Point
from shapely.affinity import translate, rotate
from shapely.ops import unary_union as U
import fig_sections as S
from fig_process_flow import steps, ORDER, NAME
from colours import LAYER, OPEN, tint

OUT = sys.argv[2]
G = S.G
DPI = 450
CX, YP = 35, 66  # hinge centre and pin axis in the layout
X0, X1, YA, YB = CX - 22, CX + 22, 47, 101
CUT = {
    'B': LineString([(CX, YA), (CX, YB)]),
    'D': LineString([(X0, YP), (X1, YP)]),
    'E': LineString([(X0, YP + 9.5), (X1, YP + 9.5)]),
}
SUB = {'B': "B-B', across the pin", 'D': "D-D', along the pin", 'E': "E-E', through the foot in the window"}
RUN = {k: steps(l) for k, l in CUT.items()}
W = box(X0, YA, X1, YB)
DROP = 1.25  # after release the wheel sinks onto its feet: 2.0 - 0.75


def area(ax, g, **k):
    for p in getattr(g, 'geoms', [g]):
        if not isinstance(p, Polygon) or p.area < 0.02:
            continue
        v, c = [], []
        for r in [p.exterior] + list(p.interiors):
            q = list(r.coords)
            v += q
            c += [Path.MOVETO] + [Path.LINETO] * (len(q) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(v, c), **k))


P1, P2, VIA = (G[k].intersection(W) for k in ('POLY1', 'POLY2', 'VIA'))
MIR = U(
    [p for p in getattr(P1, 'geoms', [P1]) if p.intersects(box(X0, YP - 0.5, X0 + 2, YP + 0.5))]
)  # part of the mirror plate in this window


def top(ax, step):
    fill = lambda g, k, **q: area(ax, g, fc=LAYER[k], ec='black', lw=0.7, **q)
    ghost = lambda g: area(ax, g, fc='none', ec='black', lw=0.7, ls=(0, (3, 2)))
    {
        '5': lambda: fill(W, 'ox1'),
        '8': lambda: fill(W, 'poly1'),
        '12': lambda: (fill(W, 'ox1'), fill(P1, 'poly1')),
        '13a': lambda: (fill(W, 'ox2'), ghost(P1)),
        '13b': lambda: (fill(W, 'ox2'), ghost(P1), fill(VIA, 'poly1')),
        '15': lambda: (fill(W, 'poly2'), area(ax, P1, fc='none', ec='white', lw=0.7, ls=(0, (3, 2)))),
        '18': lambda: (fill(W, 'ox2'), ghost(P1), fill(P2, 'poly2')),
        '21': lambda: (fill(W, 'poly0'), fill(P1, 'poly1'), fill(P2, 'poly2')),
        '24': lambda: (
            fill(W, 'poly0'),
            fill(P1.difference(MIR), 'poly1'),
            fill(P2, 'poly2'),
            fill(box(X0, YP - 1, X1, YP + 1), 'poly1'),
        ),
    }[step]()
    for n, l in CUT.items():
        (xa, ya), (xb, yb) = l.coords
        col = 'white' if step == '15' else 'black'
        ax.plot([xa, xb], [ya, yb], '-.', color=col, lw=0.9)
        ax.annotate(
            n,
            (xa, ya),
            (0, -3) if n == 'B' else (-3, 0),
            textcoords='offset points',
            ha='center' if n == 'B' else 'right',
            va='top' if n == 'B' else 'center',
            fontsize=9,
            annotation_clip=False,
        )
        ax.annotate(
            n + "'",
            (xb, yb),
            (0, 3) if n == 'B' else (3, 0),
            textcoords='offset points',
            ha='center' if n == 'B' else 'left',
            va='bottom' if n == 'B' else 'center',
            fontsize=9,
            annotation_clip=False,
        )
    ax.set_xlim(X0, X1)
    ax.set_ylim(YA, YB)
    ax.set_aspect(1)
    ax.set_xticks([])
    ax.set_yticks([])


def films(cut, step):
    f = dict(RUN[cut][step])
    if step == '21':
        f = {k: translate(g, 0, -DROP) if k in ('poly1', 'poly2') else g for k, g in f.items()}
    return f


def sec(ax, f, n, zt=8.2, x0=0):
    for k in ORDER:
        if k in f:
            S.paint(ax, f[k], k)
    ax.set_xlim(x0, n)
    ax.set_ylim(-1.5, zt)
    ax.set_aspect(1)
    ax.axis('off')


def lab(ax, t, xy, xt):
    ax.annotate(
        t,
        xy,
        xt,
        fontsize=8.8,
        ha='center',
        va='center',
        arrowprops=dict(arrowstyle='-', lw=0.7, shrinkB=0),
        bbox=dict(fc='white', ec='none', pad=0.6),
        annotation_clip=False,
    )


def legend(fig, ks, y):
    fig.legend(
        handles=[
            Patch(
                fc=S.STY[k][0],
                ec='black',
                lw=0.6,
                label=NAME[k] + ('' if k in ('Si', 'nplus') else ' \u00b5m'),
            )
            for k in ks
        ],
        loc='lower center',
        ncol=4,
        fontsize=9,
        frameon=False,
        bbox_to_anchor=(0.5, y),
        columnspacing=1.2,
        handlelength=1.5,
    )


T = {
    '5': (
        'Step 5. First oxide on the Poly0 plate',
        '',
        'No hinge pattern yet. This oxide\nbecomes the 2 \u00b5m space under\nthe pin.',
    ),
    '8': (
        'Step 8. Poly1 covers everything',
        '',
        'Pin, mirror plate, wheel and\nisland are still one flat sheet.',
    ),
    '12': (
        'Step 12. Poly1 is etched: the pin appears',
        'mask 4 POLY1',
        'The window (18 \u00d7 18 \u00b5m) leaves\na strip 2 \u00b5m wide at the edge of\nthe mirror. This strip is the pin.\nThe island in the window is cut\nfree and rests on the oxide.',
    ),
    '13a': (
        'Step 13a. Second oxide covers the pin',
        '',
        'It grows on the top and on both\nside walls of the pin. Its\nthickness, 0.75 \u00b5m, will be the\ngap of the hinge.',
    ),
    '13b': (
        'Step 13b. Two openings for the feet',
        'mask 5 VIA',
        'One opening on the wheel, one\non the island, each 4 \u00d7 3 \u00b5m.\nThe oxide over the pin stays.',
    ),
    '15': (
        'Step 15. Poly2 covers everything',
        '',
        'It fills the openings and joins\nPoly1 there. It also fills the\ngrooves beside the pin. The oxide\nkeeps it away from the pin.',
    ),
    '18': (
        'Step 18. Poly2 is etched: the staple appears',
        'mask 7 POLY2',
        'The staple is 12 \u00d7 30 \u00b5m. It holds\nthe wheel and the island\ntogether and passes over the pin.',
    ),
    '21': (
        'Step 21. HF removes both oxides',
        '',
        'The pin is free inside the staple.\nThe wheel is drawn 1.25 \u00b5m lower,\nstanding on its feet, which are\noutside this view.',
    ),
}
LAB = {
    ('B', '12'): [
        ('wheel', (8, 4.1), (8, 6.8)),
        ('pin', (19, 4.1), (19, 6.8)),
        ('island', (29, 4.1), (29, 6.8)),
        ('mirror', (46, 4.1), (46, 6.8)),
    ],
    ('D', '12'): [('pin, continuous with the mirror plate', (22, 4.1), (22, 6.8))],
    ('E', '12'): [
        ('mirror', (6, 4.1), (6, 6.8)),
        ('island', (22, 4.1), (22, 6.8)),
        ('mirror', (38, 4.1), (38, 6.8)),
    ],
    ('B', '13b'): [
        ('opening', (9.5, 5.1), (9.5, 7.6)),
        ('oxide stays', (19, 5.6), (19, 7.6)),
        ('opening', (28.5, 5.1), (28.5, 7.6)),
    ],
    ('E', '13b'): [('opening', (22, 5.1), (22, 7.6))],
    ('B', '18'): [('Poly2 beside the pin', (16.9, 5.5), (12, 8.6)), ('staple', (24, 6.8), (25, 8.6))],
    ('B', '21'): [
        ('foot', (9.5, 4.2), (6, 7.6)),
        ('staple', (24, 5.4), (25, 7.4)),
        ('pin, free', (19, 2.9), (13, -2.1)),
        ('mirror', (46, 2.9), (46, 6.4)),
    ],
    ('D', '21'): [
        ('staple, held by its two feet\nbefore and behind this cut', (26, 5.3), (36.5, 6.8)),
        ('gap 0.75', (18, 4.22), (9, 6.4)),
    ],
    ('E', '21'): [('foot on the island', (22, 4.2), (34, 6.8))],
}
if __name__ == '__main__':
    # checks: pin width, gap on the pin, no contact between pin and staple, feet joined to Poly1
    r = RUN['B']['21']
    pin = [g for g in r['poly1'].geoms if g.contains(Point(19, r['poly1'].bounds[1] + 1))][0]
    b = pin.bounds
    print('pin', [round(q, 3) for q in b], 'gap to staple', round(pin.distance(r['poly2']), 3))
    assert abs(b[2] - b[0] - 2) < 0.01 and abs(pin.distance(r['poly2']) - 0.75) < 0.02
    assert sum(g.distance(r['poly2']) < 1e-6 for g in r['poly1'].geoms) == 2  # wheel and island only
    s = 0.105
    WF, HF = 9.0, 12.4
    for i, ks in enumerate((('5', '8', '12'), ('13a', '13b', '15'), ('18', '21')), 1):
        HF = 0.55 + 3.9 * len(ks)
        fig = plt.figure(figsize=(WF, HF))
        for j, k in enumerate(ks):
            y = HF - 0.05 - 3.9 * j
            t, mask, why = T[k]
            a = fig.text(0.02, (y - 0.2) / HF, t, fontsize=13, weight='bold')
            if mask:
                fig.canvas.draw()
                bb = a.get_window_extent().transformed(fig.transFigure.inverted())
                fig.text(bb.x1 + 0.015, (y - 0.2) / HF, mask, fontsize=12, weight='bold', color=OPEN)
            ax = fig.add_axes([0.3 / WF, (y - 2.95) / HF, 1.95 / WF, 1.95 * 54 / 44 / HF])
            top(ax, k)
            for q, c in enumerate('BDE'):
                n = CUT[c].length
                yy = y - 1.42 - q * 1.17
                ax = fig.add_axes([3.15 / WF, yy / HF, n * s / WF, 9.7 * s / HF])
                sec(ax, films(c, k), n)
                fig.text(
                    (3.15 + n * s if c == 'B' else 3.15 + 44 * s + 1.0) / WF,
                    (yy + 9.7 * s + 0.02) / HF,
                    SUB[c].split(',')[0],
                    fontsize=10,
                    ha='right',
                    weight='bold',
                )
                for L in LAB.get((c, k), []):
                    lab(ax, *L)
            fig.text(0.2 / WF, (y - 3.1) / HF, why, fontsize=8.8, va='top', linespacing=1.2)
        present = [
            k
            for k in ('Si', 'nplus', 'nitride', 'poly0', 'ox1', 'poly1', 'ox2', 'poly2')
            if any(k in RUN['B'][q] for q in ks)
        ]
        legend(fig, present, 0.0)
        fig.add_artist(plt.Line2D([3.15 / WF, (3.15 + 10 * s) / WF], [0.52 / HF] * 2, color='black', lw=2.2))
        fig.text(
            (3.25 + 10 * s) / WF,
            0.48 / HF,
            '10 \u00b5m in the cuts; height and width have the same scale',
            fontsize=9,
        )
        fig.savefig(f'{OUT}/hinge_steps_{i}.png', dpi=DPI)
        plt.close(fig)

    # raised: the pin has turned by 90 degrees, the plate stands, the staple passes through the window
    HF = 4.05
    fig = plt.figure(figsize=(WF, HF))
    s = 0.1
    f = films('B', '21')
    zc = b[1] + 1 - DROP
    others = U([g for g in f['poly1'].geoms if g.bounds[2] < 17.9 or 20.1 < g.bounds[0] < 25])
    fb = dict(f, poly1=U([others, box(18, zc - 1, 20, zc + 1), box(18, zc + 19, 20, 40)]))
    fig.text(
        0.02,
        1 - 0.25 / HF,
        'Step 24. The mirror is raised: the pin has turned by 90\u00b0',
        fontsize=13,
        weight='bold',
    )
    ax = fig.add_axes([0.25 / WF, 0.7 / HF, 3.7 / WF, 2.85 / HF])
    sec(ax, fb, 38, 27, 1)
    for L in (
        ('mirror plate', (20, 24.5), (28, 25)),
        ('window in the plate', (19, 14), (28.5, 15)),
        ('staple', (25, 5.4), (30, 9)),
        ('pin', (19, 2.9), (19, -2.4)),
        ('wheel', (5, 2.9), (5, -2.4)),
        ('island', (31, 2.9), (31, -2.4)),
    ):
        lab(ax, *L)
    fig.text(0.25 / WF, 0.32 / HF, "B-B', across the pin", fontsize=10, weight='bold')
    d = films('D', '21')
    plate = box(0, zc - 1, 44, 40).difference(box(13, zc + 1, 31, zc + 19))
    fd = dict(d, poly1=plate)
    ax = fig.add_axes([4.25 / WF, 0.7 / HF, 4.4 / WF, 2.85 / HF])
    sec(ax, fd, 44, 27)
    for L in (
        ('mirror plate', (22, 24.5), (22, 24.5)),
        ('window, 18 \u00d7 18 \u00b5m', (22, 14), (22, 14)),
        ('staple in the window', (22, 5), (22, 9)),
        ('pin', (22, 2.9), (22, -2.4)),
    ):
        lab(ax, *L)
    fig.text(4.25 / WF, 0.32 / HF, "D-D', along the pin", fontsize=10, weight='bold')
    fig.text(
        0.02,
        0.08 / HF,
        'Grey silicon with its doped surface, purple nitride, orange Poly0, green Poly1, blue Poly2. Same scale in both directions.',
        fontsize=9,
    )
    fig.savefig(f'{OUT}/hinge_raised.png', dpi=DPI)
    plt.close(fig)

    # does the pin turn?  three cases
    fig, axs = plt.subplots(1, 4, figsize=(WF, 3.1))
    fig.subplots_adjust(0.01, 0.2, 0.99, 0.84, 0.04, 0)
    for ax, (w, tox, ang, t) in zip(
        axs,
        (
            (2, 0.75, 0, '(a) our pin, flat'),
            (2, 0.75, 45, '(b) our pin, turned 45\u00b0'),
            (2, 0.5, 45, '(c) second oxide 0.5 \u00b5m'),
            (3, 0.75, math.degrees(math.atan2(3, 2)), '(d) pin 3 \u00b5m wide'),
        ),
    ):
        r_, s_ = math.hypot(w, 2) / 2, 1 + tox
        p = box(-w / 2, -1, w / 2, 1)
        cav = p.buffer(tox, 32)
        poly2 = (
            U([cav, box(-w / 2 - tox, -1 - tox, w / 2 + tox, 0)])
            .buffer(1.5, 32)
            .intersection(box(-9, -1.0, 9, 9))
            .difference(U([cav, box(-w / 2 - tox, -3, w / 2 + tox, 0)]))
        )
        area(ax, poly2, fc=LAYER['poly2'], ec='black', lw=0.7)
        area(ax, box(-4.3, -1.75 - 0.5, 4.3, -1.75), fc=LAYER['poly0'], ec='black', lw=0.7)
        q = rotate(p, ang, origin=(0, 0))
        area(ax, q, fc=LAYER['poly1'], ec='black', lw=0.7)
        hit = q.intersection(U([poly2, box(-4.3, -2.25, 4.3, -1.75)]))
        area(ax, hit, fc=OPEN, ec=OPEN, lw=1)
        ax.add_patch(Circle((0, 0), r_, fc='none', ec='black', ls='--', lw=0.9))
        ax.plot(0, 0, 'k+', ms=6)
        c = s_ - r_
        print(t, 'r', round(r_, 3), 's', s_, 'clearance', round(c, 3), 'overlap area', round(hit.area, 4))
        assert (hit.area > 1e-6) == (c < 0)
        ax.set_xlim(-4.3, 4.3)
        ax.set_ylim(-2.6, 3.9)
        ax.set_aspect(1)
        ax.axis('off')
        ax.set_title(t, fontsize=10.5)
        ax.text(
            0,
            -3.1,
            f'half diagonal {r_:.2f} \u00b5m\nspace {s_:.2f} \u00b5m\n'
            + (f'clearance {c:.2f} \u00b5m' if c > 0 else f'too large by {-c:.2f} \u00b5m: it jams'),
            ha='center',
            va='top',
            fontsize=9.5,
            color='black' if c > 0 else OPEN,
        )
    fig.savefig(f'{OUT}/hinge_pin_turn.png', dpi=DPI)
    plt.close(fig)

    # end cap of the brace hinge (cut F-F' along the brace pin)
    l = LineString([(100, 13), (100, 53)])
    run = steps(l)
    fig = plt.figure(figsize=(WF, 3.5))
    s = 0.105
    HF = 3.5
    for j, (k, t) in enumerate(
        (
            ('12', 'Step 12. Poly1 etched: pin with a free end'),
            ('13a', 'Step 13a. Second oxide, also on the end face'),
            ('18', 'Step 18. Poly2 etched: staple with end cap'),
            ('21', 'Step 21. Released'),
        )
    ):
        x, y = (0.25, 4.65)[j % 2], (1.95, 0.4)[j // 2]
        f = dict(run[k])
        if k == '21':
            f = {a: translate(g, 0, -DROP) if a in ('poly1', 'poly2') else g for a, g in f.items()}
        ax = fig.add_axes([x / WF, y / HF, 40 * s / WF, 10.4 * s / HF])
        sec(ax, f, 40, 8.9)
        fig.text(x / WF, (y + 10.4 * s + 0.06) / HF, t, fontsize=10.5, weight='bold')
        if k == '21':
            lab(ax, 'end cap', (7.7, 3.2), (3, 6.6))
            lab(ax, 'pin of the brace', (31, 2.6), (31, 7.9))
    q = run['21']
    print(
        'end gap', round(min(g.distance(q['poly2']) for g in getattr(q['poly1'], 'geoms', [q['poly1']])), 3)
    )
    fig.text(
        0.02,
        0.1 / HF,
        "Cut F-F' along the pin of the brace. Colours as above; height and width have the same scale.",
        fontsize=9,
    )
    fig.savefig(f'{OUT}/hinge_endcap.png', dpi=DPI)
    plt.close(fig)

    # map of all cuts
    fig = plt.figure(figsize=(WF, 8.6))
    ax = fig.add_axes([0.01, 0.3, 0.98, 0.69])
    ax.set_position([0.01, 0.33, 0.98, 0.66])

    def plan(ax, x0, y0, x1, y1, lw):
        w = box(x0, y0, x1, y1)
        for k in ('POLY0', 'POLY1', 'POLY2', 'METAL'):
            area(ax, G[k].intersection(w), fc=tint(LAYER[k.lower()], 0.6), ec='#444444', lw=lw)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect(1)
        ax.set_xticks([])
        ax.set_yticks([])

    def cut(ax, l, a, b_, d=4):
        c = list(l.coords)
        ax.plot(*zip(*c), color=OPEN, lw=2.4)
        for (x, y), (u, v), t in ((c[0], c[1], a), (c[-1], c[-2], b_)):
            if t:
                m = math.hypot(x - u, y - v)
                ax.annotate(
                    t,
                    (x, y),
                    ((x - u) / m * 11, (y - v) / m * 11),
                    textcoords='offset points',
                    ha='center',
                    va='center',
                    fontsize=11,
                    weight='bold',
                    color=OPEN,
                    annotation_clip=False,
                    bbox=dict(fc='white', ec='none', pad=0.8, alpha=0.85),
                )

    plan(ax, -660, -770, 494, 450, 0.15)
    ax.axis('off')
    boxes = [('1', (-120, -285, 70, 75)), ('2', (10, 12, 130, 108)), ('3', (-662, -60, -486, 60))]
    for n, (x0, y0, x1, y1) in boxes:
        ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color='black', lw=1.4, clip_on=False)
        ax.text(x0 - 6, y1, n, ha='right', va='top', fontsize=13, weight='bold')
    for t, x, y, ha in (
        ("Area 1: cut A-A'", -180, -330, 'center'),
        ("Area 2: cuts B-B', D-D', E-E', F-F'", 232, 300, 'left'),
        ("Area 3: cut C-C'", -690, 18, 'right'),
    ):
        ax.annotate(
            t,
            {'1': (-120, -285), '2': (130, 108), '3': (-600, -60)}[t[5]],
            (x, y),
            fontsize=10.5,
            weight='bold',
            color=OPEN,
            ha=ha,
            va='top',
            arrowprops=dict(arrowstyle='-', lw=0.8, color=OPEN) if t[5] == '2' else None,
        )
    w3 = [(0.02, 0.19), (0.27, 0.37), (0.68, 0.31)]
    for (n, (x0, y0, x1, y1)), (xf, wf) in zip(boxes, w3):
        h_ = min(0.29, wf * WF * (y1 - y0) / (x1 - x0) / 8.6)
        a = fig.add_axes([xf, 0.03, wf, h_])
        plan(a, x0, y0, x1, y1, 0.4)
        a.set_title(
            'Area ' + n + dict(zip('123', (": A-A'", ": B-B', D-D', E-E', F-F'", ": C-C'")))[n],
            fontsize=11,
            loc='left',
            weight='bold',
            pad=13 if n == '1' else 6,
        )
        if n == '1':
            for i, (l, *_) in enumerate(S.SEC['A'][1]):
                cut(a, l, 'A' if i == 0 else '', "A'" if i == 2 else '')
            [
                a.text(
                    x,
                    y,
                    t,
                    color=OPEN,
                    weight='bold',
                    fontsize=9.5,
                    ha='center',
                    bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85),
                )
                for t, x, y in (('1 hub', -72, 12), ('2 rim', -86, -178), ('3 pawl', 30, -250))
            ]
        if n == '2':
            for k, l in CUT.items():
                cut(a, l, k, k + "'")
            cut(a, LineString([(100, 18), (100, 53)]), 'F', "F'")
        if n == '3':
            for i, (l, *_) in enumerate(S.SEC['C'][1]):
                cut(a, l, 'C' if i == 0 else '', "C'" if i == 2 else '')
            for t, x, y in (
                ('1 pad', -636, 34),
                ('2 end of hot arm', -574, 14),
                ('3 across the arms', -572, -44),
            ):
                a.text(
                    x,
                    y,
                    t,
                    color=OPEN,
                    weight='bold',
                    fontsize=10,
                    bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85),
                    ha='center',
                )
    fig.savefig(f'{OUT}/section_map.png', dpi=DPI)
    plt.close(fig)
