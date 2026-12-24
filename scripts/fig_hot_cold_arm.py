"""Hot/cold-arm thermal actuator, drawn from the layout dimensions [um]. Deflection 16 um: Comtois & Bright 1996, p. 174."""

import numpy as np, matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from colours import HOT, COLD, LAYER

plt.rcParams.update({'font.family': 'serif', 'font.size': 11})
L, wh, wc, g, Lf, wf, D = 240, 2.5, 16, 2, 40, 2.5, 16


def bend(x, y, k):
    # flexure bends, the wide cold arm stays straight; both arms are drawn with the same tip deflection
    s = D / (L - Lf / 2)
    xx = np.clip(x, 0, None)
    flex = np.where(xx < Lf, s * xx**2 / (2 * Lf), s * (xx - Lf / 2))
    return y - k * flex


def strip(ax, x0, x1, y0, y1, k, **kw):
    x = np.linspace(x0, x1, 120)
    ax.fill(np.r_[x, x[::-1]], np.r_[bend(x, 0 * x + y1, k), bend(x[::-1], 0 * x + y0, k)], **kw)


fig, axs = plt.subplots(2, 1, figsize=(9.2, 6.2))
for ax, k in zip(axs, (0, 1)):
    yh = 0
    ycT = -g
    ycB = -g - wc
    if k:
        for a in ((0, L, yh, yh + wh), (Lf, L, ycB, ycT), (L - 4, L, ycT, yh)):
            strip(ax, *a, 0, fc='none', ec='0.65', lw=0.7, ls='--')
    strip(ax, 0, L, yh, yh + wh, k, fc=HOT if k else LAYER['poly1'], ec='k', lw=0.8)
    strip(ax, Lf, L, ycB, ycT, k, fc=COLD if k else LAYER['poly1'], ec='k', lw=0.8)
    strip(ax, 0, Lf, ycT - wf, ycT, k, fc=COLD if k else LAYER['poly1'], ec='k', lw=0.8)
    strip(ax, L - 4, L, ycT - 0.3, yh + 0.3, k, fc=COLD if k else LAYER['poly1'], ec='none', lw=0.2)
    ax.add_patch(plt.Rectangle((-22, -0.2), 22, 14, fc=LAYER['Si'], ec='k'))
    ax.add_patch(plt.Rectangle((-22, -16.5), 22, 14.6, fc=LAYER['Si'], ec='k'))
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_xlim(-62, 290)
    ax.set_ylim(-46, 30)
a = axs[0]
a.set_title('(a) No current (dimensions in µm)', loc='left')
a.annotate('Hot arm, 240 × 2.5', (120, 2.5), (120, 18), ha='center', arrowprops=dict(arrowstyle='-'))
a.text(140, -10, 'Cold arm, 200 × 16', ha='center', va='center')
a.annotate('Flexure, 40 × 2.5', (20, -4.5), (28, -34), ha='center', arrowprops=dict(arrowstyle='-'))
a.annotate('Gap 2', (200, -1), (215, 18), ha='center', arrowprops=dict(arrowstyle='-'))
a.text(-26, -2, 'Two fixed\nanchors', ha='right', va='center')
b = axs[1]
b.set_title('(b) Current on: the hot arm grows more and the tip moves toward the cold-arm side', loc='left')
b.annotate('', (-22, 7), (-50, 7), arrowprops=dict(arrowstyle='->'))
b.annotate('', (-50, -10), (-22, -10), arrowprops=dict(arrowstyle='->'))
b.text(-53, -1.5, 'I', ha='right', va='center', style='italic')
b.annotate(
    'Hot arm: narrow, more resistance per length, hotter',
    (110, bend(np.array([110.0]), np.array([2.5]), 1)[0]),
    (140, 19),
    ha='center',
    arrowprops=dict(arrowstyle='-'),
)
b.annotate('', (252, -16), (252, 0), arrowprops=dict(arrowstyle='->', lw=1.5))
b.text(256, -8, '16 µm', va='center')
b.annotate('Flexure bends', (20, -5), (28, -36), ha='center', arrowprops=dict(arrowstyle='-'))
for ax in axs:
    ax.plot([190, 240], [-42, -42], 'k', lw=2)
    ax.text(215, -40.5, '50 µm', ha='center', va='bottom', fontsize=9)
fig.tight_layout()
import sys

fig.savefig(sys.argv[1] + '/hot_cold_arm.png', dpi=450)
