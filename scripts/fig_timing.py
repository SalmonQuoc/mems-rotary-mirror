"""Drive signals for one step forward and one step back, and the optical switch as an example of use.
Usage: python fig_timing.py <output folder>"""

import sys, math
import numpy as np
import matplotlib.pyplot as plt
from colours import LAYER, HOT, COLD

GROUP = dict(brake=LAYER['nitride'], drive=HOT, pusher=LAYER['poly0'])
WHEEL = LAYER['poly2']
plt.rcParams.update({'font.family': 'serif', 'font.size': 11})
f = 150
ph = 1e3 / f / 6
fig = plt.figure(figsize=(13.33, 7.4))
fig.text(
    0.03, 0.95, 'Working sequence at 150 steps/s and use as an optical switch', fontsize=16, weight='bold'
)
SEQ = {
    '(a) One step forward': (
        dict(brake=[1, 2], drive=[2, 3, 4], pusher=[4, 5]),
        ['pawl in', 'brake out', 'push', 'brake in', 'pawl out', 'return'],
        (2, 1),
    ),
    '(b) One step back': (
        dict(brake=[3, 4], drive=[1, 2, 3], pusher=[0, 1]),
        ['pawl out', 'advance\nempty', 'pawl in', 'brake out', 'pull back', 'brake in'],
        (4, -1),
    ),
}
for i, (t, (s, names, (p, d))) in enumerate(SEQ.items()):
    ax = fig.add_axes([0.135 + i * 0.49, 0.50, 0.355, 0.36])
    ax.set_title(t, loc='left', fontsize=12)
    ax.set_xlim(0, 6 * ph)
    ax.set_ylim(-0.6, 5.9)
    x = np.arange(0, 6 * ph, 0.01)
    for j, k in enumerate(('brake', 'drive', 'pusher')):
        on = np.isin(np.floor(x / ph), s[k])
        ax.plot(x, 3.9 - 1.2 * j + 0.8 * on, color=GROUP[k], lw=1.6)
        ax.fill_between(x, 3.9 - 1.2 * j, 3.9 - 1.2 * j + 0.8 * on, color=GROUP[k], alpha=0.3, lw=0)
    u = np.clip((x - p * ph) / (0.6 * ph), 0, 1)
    u = u * u * (3 - 2 * u)
    ax.plot(x, 0.1 + (u if d > 0 else 1 - u) * 0.9, color=WHEEL, lw=2.4)
    ax.set_yticks(
        [4.3, 3.1, 1.9, 0.1, 1.0],
        ['brake', '10 drive\nactuators', '3 pusher\nactuators', 'wheel  0\u00b0', '2\u00b0'],
    )
    ax.set_xticks([ph * k for k in range(7)], [f'{ph*k:.2f}' for k in range(7)])
    ax.set_xlabel('time [ms]')
    ax.grid(axis='x', ls=':', color='grey')
    for k, n in enumerate(names):
        ax.text((k + 0.5) * ph, 5.35, n, ha='center', va='center', fontsize=9)
a = fig.add_axes([0.03, 0.05, 0.34, 0.36])
a.set_aspect(1)
a.axis('off')
a.set_title('(c) Mirror seen from above: 3 steps turn the beam by 12\u00b0', loc='left', fontsize=12)
a.set_xlim(-2.6, 2.6)
a.set_ylim(-0.9, 2.0)
a.annotate('', (0, 0), (-2.2, 0), arrowprops=dict(arrowstyle='->', lw=2, color=HOT))
a.text(-2.2, 0.1, 'input beam', fontsize=10)
for m, ls, n in ((45, '-', 'output 1'), (39, '--', 'output 2')):
    q = math.radians(m)
    a.plot(
        [-0.55 * math.cos(q), 0.55 * math.cos(q)],
        [-0.55 * math.sin(q), 0.55 * math.sin(q)],
        color=WHEEL if ls == '-' else COLD,
        ls=ls,
        lw=4 if ls == '-' else 2.4,
    )
    b = math.radians(2 * m)
    a.annotate(
        '',
        (1.65 * math.cos(b), 1.65 * math.sin(b)),
        (0, 0),
        arrowprops=dict(arrowstyle='->', lw=1.8, ls=ls, color=HOT),
    )
    a.text(
        1.65 * math.cos(b) + (-0.1 if m == 45 else 0.08),
        1.72 * math.sin(b),
        n,
        ha='right' if m == 45 else 'left',
        fontsize=10,
    )
a.text(0.5, -0.45, 'mirror on the wheel\nturned from 45\u00b0 to 39\u00b0', fontsize=10)
b = fig.add_axes([0.48, 0.10, 0.49, 0.29])
b.set_title('(d) Switching sequence', loc='left', fontsize=12)
T, A = [0, 5], [0, 0]
t = 5
for n, hold in ((3, 25), (-3, 20)):
    for _ in range(abs(n)):
        t += 2 * ph
        T.append(t)
        A.append(A[-1])
        t += 0.6 * ph
        T.append(t)
        A.append(A[-1] + 2 * np.sign(n))
        t += 3.4 * ph
        T.append(t)
        A.append(A[-1])
    t += hold
    T.append(t)
    A.append(A[-1])
b.plot(T, A, color=WHEEL, lw=2.2)
b.set_xlim(0, t)
b.set_ylim(-1, 9.4)
b.set_yticks([0, 2, 4, 6])
b.set_ylabel('wheel turn [\u00b0]')
b.set_xlabel('time [ms]')
b.grid(ls=':', color='grey')
for x, s in (
    (2.5, ''),
    (15, 'command 2:\n3 steps, 20 ms'),
    (37.5, 'output 2 in use,\nno power'),
    (60, 'command 1: 3 steps\nback, 20 ms'),
    (80, 'output 1 in use,\nno power'),
):
    b.text(x, 8.0, s, ha='center', va='center', fontsize=9.5)
fig.savefig(f'{sys.argv[1]}/timing_application.png', dpi=450)
