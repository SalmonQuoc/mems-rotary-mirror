"""The whole MUMPs process flow drawn on four real parts of the layout: hub, wheel rim, mirror hinge, bond pad.
Step numbers follow Lec 8-1 pp. 2-6 (the lecture prints number 13 twice: 13a and 13b here). Film data: E2 Table 2.1, p. 34.
Writes process_flow_1/2/3.png (every step), process_flow_masks.png (one panel per mask) and process_flow_litho.png (one mask cycle).
Usage: python fig_process_flow.py <layout.gds> <output folder>      (needs gdstk, shapely, matplotlib)"""

import sys
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from shapely.geometry import box, Polygon, LineString
from shapely.ops import unary_union as U
import fig_sections as S
from colours import LAYER, OPEN

OUT = sys.argv[2]
ORDER = ['Si', 'nplus', 'nitride', 'poly0', 'ox1', 'poly1', 'ox2', 'poly2', 'psg', 'resist', 'metal']
S.STY.update(psg=('#8cc152', ''), resist=('#e78ac3', ''), nplus=('#7d838c', ''))
NAME = dict(S.NAME, nplus='Phosphorus-doped surface', psg='PSG hard mask 0.2', resist='Photoresist')


def steps(line):
    """films after every step, in the section along the line: {step number: {film: shape}}"""
    n = line.length
    W = box(0, -3, n, 40)
    m = {k: U([box(a, -5, b, 40) for a, b in S.spans(k, line)]) for k in S.L}
    f = {'Si': box(-20, -3, n + 20, 0)}
    st = {}
    every = box(-30, -5, n + 30, 40)
    solid = lambda: U(list(f.values()))

    def grow(name, t):
        s = solid()
        f[name] = s.buffer(t, 8).intersection(box(-20, -3, n + 20, 40)).difference(s)

    def etch(name, zone):
        f[name] = f[name].difference(zone).buffer(0)

    def snap(k):
        st[k] = {a: b.intersection(W) for a, b in f.items()}

    def strip(name):
        f.pop(name)

    f['nplus'] = box(-20, -0.35, n + 20, 0)
    f['Si'] = box(-20, -3, n + 20, -0.35)
    snap('1')
    grow('nitride', 0.6)
    snap('2')
    grow('poly0', 0.5)
    snap('3')
    etch('poly0', every.difference(m['POLY0']))
    snap('4')
    grow('ox1', 2.0)
    snap('5')
    s = solid()
    etch('ox1', m['DIMPLE'].difference(Polygon(s.exterior).buffer(0).intersection(S.shift(s, -0.75))))
    snap('6')
    etch('ox1', m['ANCHOR1'])
    snap('7')
    grow('poly1', 2.0)
    snap('8')
    grow('psg', 0.2)
    snap('9')
    snap('10')
    etch('psg', every.difference(m['POLY1']))
    snap('11')
    etch('poly1', every.difference(m['POLY1']))
    strip('psg')
    snap('12')
    grow('ox2', 0.75)
    snap('13a')
    etch('ox2', m['VIA'])
    snap('13b')
    etch('ox2', m['ANCHOR2'])
    etch('ox1', m['ANCHOR2'])
    snap('14')
    grow('poly2', 1.5)
    snap('15')
    grow('psg', 0.2)
    snap('16')
    etch('psg', every.difference(m['POLY2']))
    snap('17')
    etch('poly2', every.difference(m['POLY2']))
    etch('poly1', m['VIA'].difference(m['POLY2']))
    strip('psg')
    snap('18')
    s = solid()
    top = s.bounds[3] + 1.0  # lift-off: resist everywhere except where metal is wanted
    f['resist'] = box(-20, 0, n + 20, top).difference(s).difference(m['METAL']).buffer(0)
    s = solid()
    f['metal'] = (
        s.union(S.shift(s, 0.5))
        .intersection(box(-20, -3, n + 20, 40))
        .difference(s)
        .buffer(-0.02)
        .buffer(0.02)
    )  # evaporated from above
    snap('19')
    strip('resist')
    etch('metal', every.difference(m['METAL']))
    snap('20')
    f.pop('ox1')
    f.pop('ox2')
    snap('21')
    return st


HUB = (S.ray(S.aP, -34, 56), 'hub')
RIM = (S.ray(S.aD, 200, 232), 'wheel rim')
HIN = (LineString([(35, 46), (35, 98)]), 'mirror hinge')
PAD = (LineString([(-656, 45), (-626, 45)]), 'bond pad')
PIECES = [HUB, RIM, HIN, PAD]
TXT = {  # step: title, mask, what it does for our device
    '1': (
        'Dope the wafer surface with phosphorus',
        '',
        'POCl\u2083 furnace; shields the circuit from the substrate',
    ),
    '2': ('Deposit silicon nitride', '', 'LPCVD, low stress; insulates everything from the wafer'),
    '3': ('Deposit Poly0 and anneal', '', 'LPCVD; the conducting ground layer'),
    '4': ('Etch Poly0 by RIE', '1 POLY0', 'leaves the ground plate under the wheel and under the pads'),
    '5': (
        'Deposit the first oxide (PSG)',
        '',
        'LPCVD, then 1050 \u00b0C, 1 h; it becomes the gap under the wheel',
    ),
    '6': (
        'Etch the dimple moulds',
        '2 DIMPLE',
        'only 0.75 \u00b5m deep; Poly1 will fill them and form the feet',
    ),
    '7': ('Etch the Poly1 anchors', '3 ANCHOR1', 'through 2 \u00b5m of oxide, down to Poly0 or nitride'),
    '8': ('Deposit Poly1', '', 'LPCVD, 2.0 \u00b5m, undoped; fills the dimples and anchors'),
    '10': (
        'Steps 9 and 10. Deposit PSG and anneal',
        '',
        '1050 \u00b0C, 1 h: dopes Poly1 from both sides, lowers its stress',
    ),
    '11': ('Etch the PSG hard mask', '4 POLY1', 'the oxide mask lasts longer than resist in the poly etch'),
    '12': (
        'Etch Poly1, remove the hard mask',
        '4 POLY1',
        'wheel, mirror, hinge pin and arms get their shape',
    ),
    '13a': (
        'Deposit the second oxide (PSG)',
        '',
        'LPCVD, then 1050 \u00b0C, 1 h; it becomes the gap above Poly1',
    ),
    '13b': (
        'Etch the openings to Poly1',
        '5 VIA',
        'where Poly2 must be fixed to Poly1: staple feet, teeth, pads',
    ),
    '14': (
        'Etch the openings to Poly0',
        '6 ANCHOR2',
        'through both oxides in one etch: the foot of the hub post',
    ),
    '15': ('Deposit Poly2', '', 'LPCVD, 1.5 \u00b5m; fills all openings'),
    '16': ('Deposit PSG and anneal', '', '1050 \u00b0C, 1 h: dopes Poly2 and lowers its stress'),
    '17': ('Etch the PSG hard mask', '7 POLY2', 'copies the Poly2 pattern into the oxide'),
    '18': (
        'Etch Poly2, remove the hard mask',
        '7 POLY2',
        'hub and staple; at the teeth the etch goes on through Poly1',
    ),
    '19': (
        'Evaporate metal over resist',
        '8 METAL',
        'Cr and Au, 0.5 \u00b5m; the resist covers all but the pads',
    ),
    '20': ('Lift off the metal', '8 METAL', 'the resist dissolves and takes the unwanted metal away'),
    '21': ('Release in concentrated HF', '', 'both oxides dissolve; wheel, mirror and arms are free'),
}
ZX = 3


def draw(fig, X, Y, cw, run, step, names=True, zx=ZX, pieces=PIECES, ztop=11.8, gap=5):
    """one row of parts; returns the drawn height"""
    tot = sum(l.length for l, _ in pieces) + gap * (len(pieces) - 1)
    FW, FH = fig.get_size_inches()
    ch = cw * FW * (ztop + 1.5) * zx / tot / FH
    x = X
    for (l, cap), r in zip(pieces, run):
        w = cw * l.length / tot
        ax = fig.add_axes([x, Y, w, ch])
        for k in ORDER:
            if k in r[step]:
                S.paint(ax, r[step][k], k)
                if k == 'psg':
                    for p in ax.patches[-9:]:
                        (
                            p.set_linewidth(0.25)
                            if p.get_facecolor() == matplotlib.colors.to_rgba(S.STY['psg'][0])
                            else None
                        )
        ax.set_xlim(0, l.length)
        ax.set_ylim(-1.5, ztop)
        ax.set_aspect(zx)
        ax.axis('off')
        if names:
            fig.text(x + w / 2, Y - 0.004, cap, ha='center', va='top', fontsize=9.5, color='#444444')
        x += cw * (l.length + gap) / tot
    return ch, cw / tot


def head(fig, X, Y, step, size=12.5, sub=True):
    t, mask, why = TXT[step]
    lab = t if t.startswith('Steps') else f'{step}. {t}'
    a = fig.text(X, Y + 0.022, lab, fontsize=size, weight='bold')
    if mask:
        fig.canvas.draw()
        bb = a.get_window_extent().transformed(fig.transFigure.inverted())
        fig.text(bb.x1 + 0.008, Y + 0.022, 'mask ' + mask, fontsize=size - 1.5, weight='bold', color=OPEN)
    if sub:
        fig.text(X, Y, why, fontsize=10.5)


def legend(fig, keys, y=0.012, ncol=None):
    fs = 9.5 if len(keys) < 9 else 8.3
    fig.legend(
        handles=[
            Patch(
                fc=S.STY[k][0],
                ec='black',
                lw=0.6,
                label=NAME[k] + ('' if k in ('Si', 'nplus', 'resist') else ' \u00b5m'),
            )
            for k in keys
        ],
        loc='lower center',
        ncol=ncol or len(keys),
        fontsize=fs,
        frameon=False,
        bbox_to_anchor=(0.5, y),
        columnspacing=0.9,
        handlelength=1.5,
    )


if __name__ == '__main__':
    run = [steps(l) for l, _ in PIECES]
    ref = [S.flow(l) for l, _ in PIECES]  # the coarse simulation of fig_sections must give the same films
    for i, k in enumerate(['4', '7', '12', '14', '20', '21']):
        for a, b in zip(run, ref):
            for film in b[i]:
                if film == 'Si':
                    continue
                d = a[k][film].symmetric_difference(b[i][film]).area
                assert d < (3 if film == 'metal' else 0.3), (k, film, d)
    print('same films as fig_sections at the six shared stages')
    PAGES = [
        (
            'Process flow 1 of 3: wafer, Poly0 and first oxide',
            ['1', '2', '3', '4', '5', '6', '7', '8'],
            ['Si', 'nplus', 'nitride', 'poly0', 'ox1', 'poly1'],
        ),
        (
            'Process flow 2 of 3: Poly1 and second oxide',
            ['10', '11', '12', '13a', '13b', '14'],
            ['Si', 'nitride', 'poly0', 'ox1', 'poly1', 'psg', 'ox2'],
        ),
        (
            'Process flow 3 of 3: Poly2, metal and release',
            ['15', '16', '17', '18', '19', '20', '21'],
            ['Si', 'nitride', 'poly0', 'ox1', 'poly1', 'ox2', 'poly2', 'psg', 'resist', 'metal'],
        ),
    ]
    for i, (title, ks, leg) in enumerate(PAGES, 1):
        fig = plt.figure(figsize=(13.33, 7.5))
        fig.text(0.03, 0.95, title, fontsize=17, weight='bold')
        nr = (len(ks) + 1) // 2
        Z = (3, 4, 2.2)[i - 1]
        cw = 0.455
        for j, k in enumerate(ks):
            X = 0.03 + (j // nr) * 0.495
            pitch = 0.845 / nr
            Y = 0.925 - (j % nr + 1) * pitch + 0.035
            tall = 6.2 if i == 1 else 7.6 if i == 2 else 11.6
            ch, sc = draw(
                fig, X, Y, cw, run, k, names=(j % nr == nr - 1 or j == len(ks) - 1), ztop=tall, zx=Z
            )
            head(fig, X, Y + ch + (0.0 if i == 3 else 0.006), k)
        if len(ks) % 2:  # free cell: how to read the drawing
            X = 0.03 + 0.495
            Y = 0.925 - nr * pitch + 0.06
            fig.text(X, Y + 0.09, 'After the release (our own steps)', fontsize=12.5, weight='bold')
            fig.text(
                X,
                Y - 0.045,
                '22. Rinse in water, then alcohol, dry at 110 \u00b0C or in supercritical CO\u2082\n23. Bend back the pusher and brake actuators once (7.5 V, 5 s)\n24. Raise the mirror with a probe and fold the two braces against it\n25. Test the tilt, the step angle and the speed',
                fontsize=10.5,
                linespacing=1.6,
            )
        legend(fig, leg, y=0.03)
        fig.add_artist(plt.Line2D([0.03, 0.03 + 10 * sc], [0.022, 0.022], color='black', lw=2))
        fig.text(
            0.03 + 10 * sc + 0.008,
            0.014,
            f'10 \u00b5m, height drawn \u00d7{Z:g}; the lengths between the parts are left out',
            fontsize=9.5,
        )
        fig.savefig(f'{OUT}/process_flow_{i}.png', dpi=450)
        plt.close(fig)

    # overview: the film stack after each mask, and after the release
    KS = [
        ('4', '1 POLY0', 'ground plate'),
        ('6', '2 DIMPLE', 'moulds for the feet'),
        ('7', '3 ANCHOR1', 'Poly1 anchors'),
        ('12', '4 POLY1', 'wheel, mirror, pin, arms'),
        ('13b', '5 VIA', 'openings to Poly1'),
        ('14', '6 ANCHOR2', 'opening for the hub post'),
        ('18', '7 POLY2', 'hub, staples, teeth'),
        ('20', '8 METAL', 'pads and wiring'),
        ('21', 'HF release', 'the parts are free'),
    ]
    fig = plt.figure(figsize=(13.33, 7.5))
    fig.text(0.03, 0.945, 'Fabrication in MUMPs: eight masks and one release', fontsize=17, weight='bold')
    cw = 0.30
    for j, (k, a, b) in enumerate(KS):
        X = 0.03 + (j % 3) * 0.325
        Y = 0.665 - (j // 3) * 0.27
        ch, sc = draw(fig, X, Y, cw, run, k, names=j > 5, zx=5, ztop=9.6)
        t = fig.text(
            X,
            Y + ch + 0.012,
            a if j == 8 else 'Mask ' + a,
            fontsize=13,
            weight='bold',
            color='black' if j == 8 else OPEN,
        )
        fig.canvas.draw()
        bb = t.get_window_extent().transformed(fig.transFigure.inverted())
        fig.text(bb.x1 + 0.008, Y + ch + 0.012, b, fontsize=11)
    legend(fig, ['Si', 'nitride', 'poly0', 'ox1', 'poly1', 'ox2', 'poly2', 'metal'], y=0.03)
    fig.add_artist(plt.Line2D([0.03, 0.03 + 10 * sc], [0.022, 0.022], color='black', lw=2))
    fig.text(
        0.03 + 10 * sc + 0.008,
        0.014,
        '10 \u00b5m, height drawn \u00d75; the lengths between the parts are left out',
        fontsize=9.5,
    )
    fig.savefig(f'{OUT}/process_flow_masks.png', dpi=450)
    plt.close(fig)

    # one mask cycle in detail: Poly1 at the hinge (hard mask) and metal at the pad (lift-off)
    def coat(f, extra):
        s = U(list(f.values()))
        n = s.bounds[2]
        return dict(f, resist=box(0, 0, n, s.bounds[3] + extra).difference(s))

    hin, pad = run[2], run[3]
    lh, lp = HIN[0], (LineString([(-656, 45), (-604, 45)]))
    pad = steps(lp)
    zone = lambda layer, l: U([box(a, -5, b, 60) for a, b in S.spans(layer, l)])
    full = box(-5, -5, 80, 60)
    p1, me = zone('POLY1', lh), zone('METAL', lp)
    a0 = coat(hin['10'], 1.2)
    dev = dict(a0, resist=a0['resist'].intersection(p1))
    h = dict(dev, psg=dev['psg'].intersection(p1))
    e = dict(h, poly1=h['poly1'].intersection(p1))
    b0 = coat(pad['18'], 1.0)
    bd = dict(b0, resist=b0['resist'].difference(me))
    ROWS = [
        (
            'Etching with a hard mask: Poly1 at the hinge pin (steps 11 and 12)',
            lh,
            p1,
            [
                ('Coat with resist', a0),
                ('Expose', a0),
                ('Develop', dev),
                ('RIE of the PSG', h),
                ('RIE of Poly1', e),
                ('Strip resist and PSG', hin['12']),
            ],
        ),
        (
            'Lift-off: metal on a bond pad (steps 19 and 20)',
            lp,
            me,
            [
                ('Coat with resist', b0),
                ('Expose', b0),
                ('Develop', bd),
                ('Evaporate Cr and Au', pad['19']),
                ('Dissolve the resist', pad['20']),
            ],
        ),
    ]
    fig = plt.figure(figsize=(13.33, 7.5))
    fig.text(0.03, 0.945, 'What one mask step contains', fontsize=17, weight='bold')
    zx = 2.6
    for i, (t, l, dark, ps) in enumerate(ROWS):
        fig.text(0.03, 0.855 - i * 0.40, t, fontsize=13, weight='bold')
        for j, (n, f) in enumerate(ps):
            w = 0.148
            H = w * 13.33 * (16.5 + 1.5) * zx / l.length / 7.5
            ax = fig.add_axes([0.03 + j * 0.16, 0.60 - i * 0.40 - 0.02, w, H])
            for k in ORDER:
                if k in f:
                    c0 = len(ax.patches)
                    S.paint(ax, f[k], k)
                    [p.set_linewidth(0.25) for p in ax.patches[c0:] if k == 'psg']
            if j == 1:
                for g in getattr(dark, 'geoms', [dark]):
                    x0, _, x1, _ = g.bounds
                    x0, x1 = max(x0, 0), min(x1, l.length)
                    ax.add_patch(Rectangle((x0, 14.2), x1 - x0, 0.7, fc='black'))
                clear = box(0, 0, l.length, 60).difference(dark)
                for g in getattr(clear, 'geoms', [clear]):
                    x0, _, x1, _ = g.bounds
                    nn = max(1, round((x1 - x0) / 4))
                    for q in range(nn):
                        x = x0 + (q + 0.5) * (x1 - x0) / nn
                        ax.annotate(
                            '', (x, 11.2), (x, 16.4), arrowprops=dict(arrowstyle='-|>', color='#c98a00', lw=1)
                        )
            ax.set_xlim(0, l.length)
            ax.set_ylim(-1.5, 16.5)
            ax.set_aspect(zx)
            ax.axis('off')
            fig.text(0.03 + j * 0.16, 0.60 - i * 0.40 - 0.055, f'{"abcdef"[j]}) {n}', fontsize=10.5)
    fig.text(
        0.03,
        0.068,
        'Black bars: chrome on the mask, over the film to be kept (E2 Table 2.2, p. 12). Row 1: exposed resist is removed.\nRow 2: exposed resist stays. Resist type and thickness are assumed.',
        fontsize=9.5,
    )
    legend(fig, ['Si', 'nitride', 'poly0', 'ox1', 'poly1', 'psg', 'ox2', 'poly2', 'resist', 'metal'], y=0.02)
    fig.savefig(f'{OUT}/process_flow_litho.png', dpi=450)
    plt.close(fig)
