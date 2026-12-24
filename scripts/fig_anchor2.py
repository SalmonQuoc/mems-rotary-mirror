"""Cross-section of the hub: the ANCHOR2 step, computed from the layout with the same model as fig_sections.py.
Usage: python fig_anchor2.py <layout.gds> <output folder>"""

import sys
import fig_sections as F
from fig_sections import plt, LAYER, Polygon
from matplotlib.patches import Patch

plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['DejaVu Sans'], 'font.size': 11})
PINK = '#d81b60'
line = F.ray(F.aP, -56, 56)
a0, a1 = F.spans('ANCHOR2', line)[0]
after = F.flow(line)
keep = F.G['ANCHOR2']
F.G['ANCHOR2'] = Polygon()
before = F.flow(line)[3]
F.G['ANCHOR2'] = keep
hole = F.spans('POLY1', line)
h0, h1 = hole[0][1], hole[1][0]
flange = F.spans('POLY2', line)[0]
print(
    'opening %.2f um, hole in the wheel %.2f um, flange %.2f um' % (a1 - a0, h1 - h0, flange[1] - flange[0])
)
fig, ax = plt.subplots(2, 2, figsize=(14, 8.2))
T = [
    '1. Before ANCHOR2: two oxides fill the hole of the wheel',
    '2. ANCHOR2 etch: one opening through both oxides',
    '3. Poly2 covers the opening and forms the hub',
    '4. After the HF release: the hub is fixed, the wheel is free',
]
for a, st, t in zip(ax.flat, (before, after[3], after[4], after[5]), T):
    F.panel(a, st, 0, line.length, 3.2, 10.8)
    a.set_xticks([])
    a.spines['bottom'].set_visible(False)
    a.set_title(t, loc='left', fontsize=13, weight='bold')


def arrow(a, text, xy, xt, c='black', ha='center'):
    a.annotate(
        text,
        xy,
        xt,
        ha=ha,
        va='center',
        color=c,
        weight='bold',
        arrowprops=dict(arrowstyle='-|>', color=c, lw=1.4),
    )


def width(a, x0, x1, y, text, c):
    a.annotate('', (x0, y), (x1, y), arrowprops=dict(arrowstyle='<->', color=c, lw=1.4, shrinkA=0, shrinkB=0))
    a.text((x0 + x1) / 2, y + 0.3, text, ha='center', va='bottom', color=c, weight='bold')


mid = line.length / 2
for a in ax.flat:
    for x in (20, 92):
        a.text(x, 4.1, 'wheel (Poly1)', ha='center', va='center', color='white', weight='bold')
arrow(ax[0, 0], 'second oxide, 0.75 µm', (mid, 3.6), (mid, 8.6))
ax[0, 0].text(mid, 2.1, 'first oxide, 2.0 µm', ha='center', va='center', weight='bold')
width(ax[0, 1], a0, a1, 7.6, f'ANCHOR2, {a1-a0:.0f} µm', PINK)
for x in (a0, a1):
    ax[0, 1].plot([x, x], [1.1, 8.1], color=PINK, lw=1.3, ls='--')
arrow(ax[0, 1], 'Poly0\nis open', (mid, 1.15), (mid, 4.9))
arrow(ax[1, 0], 'Poly2 stands directly on Poly0', (mid, 1.6), (mid, 9.9))
arrow(ax[1, 1], 'hub post, fixed to Poly0', (mid, 1.9), (mid, 9.9))
arrow(ax[1, 1], 'gap 0.75 µm', (105.5, 5.5), (105.5, 9.9))
arrow(ax[1, 1], 'hub cap keeps\nthe wheel down', (20, 7.2), (12, 9.9))
fig.legend(
    handles=[
        Patch(fc=LAYER[k], ec='black', lw=0.6, label=n)
        for k, n in (
            ('Si', 'Silicon'),
            ('nitride', 'Nitride 0.6 µm'),
            ('poly0', 'Poly0 0.5 µm'),
            ('ox1', 'First oxide 2.0 µm'),
            ('poly1', 'Poly1 2.0 µm'),
            ('ox2', 'Second oxide 0.75 µm'),
            ('poly2', 'Poly2 1.5 µm'),
        )
    ],
    loc='lower center',
    ncol=7,
    frameon=False,
    fontsize=11,
    bbox_to_anchor=(0.5, 0.045),
)
fig.text(
    0.5,
    0.025,
    f'Cut through the centre of the hub, {line.length:.0f} µm wide, computed from the layout. Heights are drawn 3.2 times larger than widths.',
    ha='center',
    fontsize=10.5,
)
fig.subplots_adjust(left=0.02, right=0.98, top=0.95, bottom=0.11, hspace=0.12, wspace=0.05)
fig.savefig(sys.argv[2] + '/anchor2_hub.png', dpi=300)
