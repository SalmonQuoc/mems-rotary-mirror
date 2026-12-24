"""Wheel angle against time for four steps forward and four steps back, from the MATLAB motion simulation.
Usage: python fig_motion_explained.py <motion_wheel_angle.csv> <output folder>"""

import csv, sys, matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

r = [tuple(map(float, x)) for x in csv.reader(open(sys.argv[1]))]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})
f, a = plt.subplots(figsize=(10, 3.7))
T = 1000 / 150
for x0, x1, c, t in (
    (0, 4 * T, '#dff1ee', '4 steps forward'),
    (4 * T, 5 * T, '#fbe9d5', 'pause'),
    (5 * T, 9 * T, '#e3e9f5', '4 steps back'),
):
    a.axvspan(x0, x1, color=c, lw=0)
    a.text((x0 + x1) / 2, 9.6, t, ha='center', va='center', weight='bold')
a.plot([x for x, _ in r], [y for _, y in r], color='#d81b60', lw=2)
a.annotate('', (22.3, 7.2), (37.8, 7.2), arrowprops=dict(arrowstyle='<->', shrinkA=0, shrinkB=0))
a.text(30, 6.5, 'wheel stands still, 15.5 ms', ha='center', va='center')
a.annotate('one step: 2°', (8.9, 3), (13.5, 1), arrowprops=dict(arrowstyle='-|>'), va='center')
a.set(xlim=(0, 60), ylim=(-0.4, 10.4), yticks=range(0, 9, 2), xlabel='Time [ms]', ylabel='Wheel angle [°]')
[a.spines[s].set_visible(False) for s in ('top', 'right')]
f.tight_layout()
f.savefig(sys.argv[2] + '/motion_explained.png', dpi=300)
