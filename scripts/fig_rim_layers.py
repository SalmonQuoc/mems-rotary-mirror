"""Contact height of pawl and wheel with one or two polysilicon films, drawn to scale.
Usage: python fig_rim_layers.py <output folder>"""

import sys
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle as Rc
from colours import LAYER as K

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10})
OK, BAD = '#1b8a3a', '#d7301f'
fig, ax = plt.subplots(2, 2, figsize=(12, 9.2))
for j, (t, nm) in enumerate(
    [
        (2.0, 'WITHOUT the second layer\nPoly1 only, 2.0 µm'),
        (3.5, 'WITH the second layer (our design)\nPoly1 + Poly2, 3.5 µm'),
    ]
):
    for i, (u, ti) in enumerate(
        [
            (1.25, 'Normal: the wheel rests on its dimples'),
            (4.5, 'Worst case: the wheel lifts 0.75 µm and the rim curls up 1.25 µm'),
        ]
    ):
        a = ax[i, j]
        a.set_aspect('equal')
        a.set_xlim(-8.2, 8.2)
        a.set_ylim(-1.0, 9.7)
        a.axis('off')
        a.add_patch(Rc((-7, -0.6), 14, 0.6, fc=K['nitride'], ec='k', lw=0.7))
        a.text(0, -0.33, 'nitride (0.6 µm)', ha='center', va='center', fontsize=8)
        a.add_patch(Rc((-7, 0), 14, 0.5, fc=K['poly0'], ec='k', lw=0.7))
        a.text(0, 0.23, 'Poly0 ground plate (0.5 µm)', ha='center', va='center', fontsize=8)
        for x, z in ((-4, 2.0), (0, u)):
            a.add_patch(Rc((x, z), 4, 2, fc=K['poly1'], ec='k', lw=1))
            a.text(x + 2, z + 1, 'Poly1', ha='center', va='center', color='w', weight='bold')
            if t > 2:
                a.add_patch(Rc((x, z + 2), 4, 1.5, fc=K['poly2'], ec='k', lw=1))
                a.text(x + 2, z + 2.75, 'Poly2', ha='center', va='center', color='w', weight='bold')
        c0 = min(2 + t, u + t) - max(2, u)
        a.text(-4.2, 2 + t / 2, 'pawl\ntooth', ha='right', va='center', weight='bold')
        a.text(
            4.2, u + t / 2 + (0.25 if c0 <= 0 else 0), 'wheel\ntooth', ha='left', va='center', weight='bold'
        )
        lo, hi = max(2, u), min(2 + t, u + t)
        c = hi - lo
        col = OK if c > 0 else BAD
        if c > 0:
            a.plot([0, 0], [lo, hi], color='#ffd400', lw=7, solid_capstyle='butt', zorder=5)
            msg = f'contact height {c:.2f} µm'
            a.annotate('', (1.1 if i == 0 else -0.0, 0), (0, 0), alpha=0)
        else:
            a.plot([-4.0, 4.0], [hi, hi], color=BAD, lw=1, ls='--')
            a.plot([-4.0, 4.0], [lo, lo], color=BAD, lw=1, ls='--')
            msg = f'no contact: gap {-c:.2f} µm, the pawl slides under'
        y = 2 + t + 0.75 if i == 0 else 2 + t + 0.75
        if i == 0:
            a.annotate(
                'push',
                (-1.0, y - 0.25),
                (-3.6, y - 0.25),
                arrowprops=dict(arrowstyle='-|>', lw=2, color='k'),
                va='center',
            )
        else:
            yy = y - 0.25 + (0.65 if c <= 0 else 0)
            a.annotate(
                'push',
                (-1.0, yy),
                (-3.6, yy),
                arrowprops=dict(arrowstyle='-|>', lw=2, color='k'),
                va='center',
            )
            if c <= 0:
                a.annotate(
                    '',
                    (-0.3, lo),
                    (-0.3, hi),
                    arrowprops=dict(
                        arrowstyle='<->', lw=1.2, color=BAD, shrinkA=0, shrinkB=0, mutation_scale=7
                    ),
                )
                a.text(
                    4.2,
                    (lo + hi) / 2 - 0.05,
                    'gap 0.50 µm',
                    color=BAD,
                    va='center',
                    weight='bold',
                    fontsize=9,
                )
        a.set_title(ti, fontsize=10.5, pad=2)
        a.text(
            0,
            8.95,
            msg,
            ha='center',
            va='center',
            color='w',
            weight='bold',
            fontsize=11,
            bbox=dict(boxstyle='round,pad=.4', fc=col, ec='none'),
        )
        a.plot([-7, -5], [1.05, 1.05], color='k', lw=2)
        a.text(-6, 1.2, '2 µm', ha='center', va='bottom', fontsize=8)
    fig.text(0.27 + 0.48 * j, 0.965, nm, ha='center', va='center', fontsize=14, weight='bold')
fig.text(
    0.5,
    0.018,
    'Section along the rim, through one pawl tooth and one wheel tooth. Heights and widths have the same scale. Yellow: the contact.\nFilm thicknesses: MUMPs. The 1.25 µm curl is our estimate, and the hub cap allows a lift of 0.75 µm. The pawl is assumed to stay at its drawn height.',
    ha='center',
    va='bottom',
    fontsize=9.5,
)
fig.subplots_adjust(left=0.02, right=0.98, top=0.905, bottom=0.08, hspace=0.1, wspace=0.03)
fig.savefig(sys.argv[1] + '/rim_one_or_two_layers.png', dpi=300)
