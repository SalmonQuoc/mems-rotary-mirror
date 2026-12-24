"""Which calculation and simulation feeds which result.
Usage: python fig_method_map.py <output folder>"""

import sys
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from colours import LAYER, tint

plt.rcParams.update({'font.family': 'serif', 'font.serif': ['DejaVu Serif']})
fig = plt.figure(figsize=(9, 5.6))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 90)
ax.set_ylim(0, 56)
ax.axis('off')
C = dict(
    i=tint(LAYER['Si'], 0.5),
    c=tint(LAYER['poly1'], 0.4),
    s=tint(LAYER['poly2'], 0.3),
    m=tint(LAYER['poly0'], 0.45),
    o='white',
)
B = {}


def b(k, x, y, w, h, t, c):
    ax.add_patch(
        FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=.8', fc=C[c], ec='black', lw=0.9)
    )
    ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=9.3, linespacing=1.25)
    B[k] = (x, y, w, h)


def a(p, q, s='h'):
    (x, y, w, h), (u, v, r, t) = B[p], B[q]
    A, Z = {
        'h': ((x + w, y + h / 2), (u, v + t / 2)),
        'd': ((x + w / 2, y), (u + r / 2, v + t)),
        'u': ((x + w / 2, y + h), (u + r / 2, v)),
    }[s]
    ax.annotate('', Z, A, arrowprops=dict(arrowstyle='-|>', lw=1.1, color='black', shrinkA=0, shrinkB=0))


for x, t in ((9.5, 'Inputs'), (35, 'Calculation or simulation'), (77.5, 'Result')):
    ax.text(x, 53.6, t, ha='center', fontsize=11.5, weight='bold')
b('mat', 1, 41, 17, 8, 'Material data,\ncurrent, arm sizes', 'i')
b('heat', 24, 41, 18, 8, 'Heat equation\n(arm temperature)', 'c')
b('fr', 47, 41, 18, 8, 'Beam frame\n(stroke, stress)', 'c')
b('o1', 70, 41, 18, 8, '3.17 mA, 2.60 V\n10 µm, 306 MPa', 'o')
b('meas', 47, 30, 18, 6.5, 'Measured stroke 16 µm\n(factor 3.63)', 'm')
b('fem', 24, 30, 18, 6.5, 'Finite elements\n(independent check)', 's')
b('mo', 70, 30, 18, 6.5, 'Motion simulation\n2° per step, 150 steps/s', 's')
b('dim', 1, 19.5, 17, 6.5, 'Forces, friction,\ntether sizes', 'i')
b('fo', 24, 19.5, 41, 6.5, 'Force balance and time constant', 'c')
b('o2', 70, 19.5, 18, 6.5, '10.5 µN left,\nlimit 181 steps/s', 'o')
b('pl', 1, 10.5, 17, 6.5, 'Film thicknesses,\nplay, levers', 'i')
b('ti', 24, 10.5, 18, 6.5, 'Tilt budget', 'c')
b('mc', 47, 10.5, 18, 6.5, 'Random sampling\n99.8 % below 1°', 's')
b('o3', 70, 10.5, 18, 6.5, '0.63° expected,\n1.44° worst case', 'o')
b('gds', 1, 1.5, 17, 6.5, 'Layout file,\nfilm thicknesses', 'i')
b('fg', 24, 1.5, 41, 6.5, 'Film growth and etching on the layout', 's')
b('o4', 70, 1.5, 18, 6.5, 'Cross-sections,\nhinge clearance', 'o')
for p, q in (
    ('mat', 'heat'),
    ('heat', 'fr'),
    ('fr', 'o1'),
    ('dim', 'fo'),
    ('fo', 'o2'),
    ('pl', 'ti'),
    ('ti', 'mc'),
    ('mc', 'o3'),
    ('gds', 'fg'),
    ('fg', 'o4'),
):
    a(p, q)
a('meas', 'fr', 'u')
a('o1', 'mo', 'd')
ax.annotate(
    '',
    (47, 42.5),
    (42, 34.5),
    arrowprops=dict(arrowstyle='<|-|>', lw=1.1, ls='--', color='black', shrinkA=0, shrinkB=0),
)
for x, c, t in ((3, 'c', 'hand formula or beam model'), (31, 's', 'simulation'), (47, 'm', 'measured')):
    pass
fig.savefig(f'{sys.argv[1]}/method_map.png', dpi=450)
