"""Checks of the MUMPs layout: design rules, release, anchoring, movement. Needs: pip install klayout numpy.
Usage: python check_layout.py <layout.gds>.  Lengths in um. Rule letters: MUMPs handbook Rev. 7.0, Tables 2.3-2.6.
"""

import sys, math
import klayout.db as kdb
from design_numbers import R

LAY = dict(
    POLY0=13, ANCHOR1=43, DIMPLE=50, POLY1=45, VIA=47, ANCHOR2=52, POLY2=49, METAL=51, HOLE1=0, HOLE2=1
)
ly = kdb.Layout()
ly.read(sys.argv[1])
u = lambda x: int(round(x / ly.dbu))
top = ly.top_cell()
G = {n: kdb.Region(top.begin_shapes_rec(ly.layer(k, 0))).merged() for n, k in LAY.items()}
P1 = (
    G['POLY1'] - (G['VIA'] - G['POLY2']) - G['HOLE1']
).merged()  # what is left after the Poly2 etch in the stacked areas
P2 = (G['POLY2'] - G['HOLE2']).merged()


def where(pairs, n=4):
    s = {(round(p.bbox().center().x * ly.dbu), round(p.bbox().center().y * ly.dbu)) for p in pairs}
    return '' if not s else ' at ' + ', '.join(map(str, sorted(s)[:n])) + (' ...' if len(s) > n else '')


bad = 0


def report(name, items, note=''):
    global bad
    k = items.count() if hasattr(items, 'count') and not isinstance(items, list) else len(items)
    bad += k > 0 and not note
    print(
        f"  {'ok  ' if k == 0 else 'NOTE' if note else 'FAIL'} {name}: {k}{where(items.each() if hasattr(items, 'each') else items)}{'  ['+note+']' if k and note else ''}"
    )


print('1. MANDATORY WIDTH AND SPACE (Table 2.3)')
for n, w, s in (
    ('POLY0', 2, 2),
    ('ANCHOR1', 3, 2),
    ('DIMPLE', 2, 3),
    ('POLY1', 2, 2),
    ('VIA', 2, 2),
    ('ANCHOR2', 3, 2),
    ('POLY2', 2, 2),
    ('METAL', 3, 3),
    ('HOLE1', 3, 3),
    ('HOLE2', 3, 3),
):
    report(f'{n} width >= {w}', G[n].width_check(u(w - 0.01), ignore_angle=75))
    report(f'{n} space >= {s}', G[n].space_check(u(s - 0.01), ignore_angle=75))
for n, r in (('Poly1', P1), ('Poly2', P2)):
    report(f'{n} after etching, width >= 2', r.width_check(u(1.99), ignore_angle=75))
    report(f'{n} after etching, space >= 2', r.space_check(u(1.99), ignore_angle=75))
print('2. ENCLOSURE AND SPACING (Tables 2.4-2.6, advisory)')


def enc(l, outer, inner, d, note=''):
    report(f'{l}: enclosure >= {d}', (inner.sized(u(d - 0.05), 2) - outer).merged(), note)


A, V = G['ANCHOR1'], G['VIA']
enc('B  POLY0 around ANCHOR1', G['POLY0'], A & G['POLY0'], 4)
report('A  POLY0 to other ANCHOR1 >= 4', (A - G['POLY0']).sized(u(3.95), 2) & G['POLY0'])
enc('E  POLY0 around ANCHOR2', G['POLY0'], G['ANCHOR2'], 5)
enc('G  POLY1 around ANCHOR1', G['POLY1'], A, 4)
enc('N  POLY1 around DIMPLE', G['POLY1'], G['DIMPLE'], 4)
enc('J  POLY2 around ANCHOR2', G['POLY2'], G['ANCHOR2'], 5)
enc('M  POLY2 around METAL', G['POLY2'], G['METAL'], 3)
report('K  POLY1 to ANCHOR2 >= 3', G['ANCHOR2'].separation_check(G['POLY1'], u(2.995)))
v_rest = V - V.interacting(V & kdb.Region(kdb.DBox(-1, -240, 1, -210).to_itype(ly.dbu)))
enc('H  POLY1 around VIA, outside the stacked teeth', G['POLY1'], v_rest, 4)
enc('L  POLY2 around VIA, outside the stacked teeth', G['POLY2'], v_rest, 4)
enc('T  HOLE2 around HOLE1 at the hub', G['HOLE2'], G['HOLE1'] & G['POLY2'], 2)
report(
    'Stacked areas: VIA beyond POLY1 sheet by 5 (Sec. 2.3.10)',
    (((G['POLY1'] & V) - P1).sized(u(4.7), 2) - V - G['POLY2'] - P1).merged(),
    'end lands, inner edge',
)
print('3. RELEASE')


def far(poly):  # largest distance to an opening, by shrinking
    lo, hi = 0, 40
    while hi - lo > 0.1:
        m = (lo + hi) / 2
        lo, hi = (m, hi) if not poly.sized(-u(m), 4).is_empty() else (lo, m)
    return hi


fixed = (G['ANCHOR1'] + G['ANCHOR2']).merged()
for n, r in (('Poly1', P1), ('Poly2', P2)):
    f = far((r - (G['ANCHOR1'] if n == 'Poly1' else V + G['ANCHOR2'])).merged())
    print(f'  farthest covered point, {n}: {f:.1f} um (square holes 30 um apart give 21.2)')
print('4. PARTS AND ANCHORS')
parts = []  # union-find of Poly1 and Poly2 pieces through VIA
pcs = [(1, p) for p in P1.each()] + [(2, p) for p in P2.each()]
par = list(range(len(pcs)))


def find(i):
    while par[i] != i:
        i = par[i]
    return i


for v in (V & P1 & P2).merged().each():
    t = [
        i
        for i, (k, p) in enumerate(pcs)
        if p.bbox().touches(v.bbox()) and not (kdb.Region(p) & kdb.Region(v)).is_empty()
    ]
    for i in t[1:]:
        par[find(i)] = find(t[0])
grp = {}
for i, (k, p) in enumerate(pcs):
    grp.setdefault(find(i), []).append((k, p))


def name(c):
    r = kdb.Region([p for _, p in c])
    hit = lambda x, y: not (r & kdb.Region(kdb.DBox(x - 1, y - 1, x + 1, y + 1).to_itype(ly.dbu))).is_empty()
    for n, x, y in (
        ('wheel', 0, -215),
        ('hub', 28, 0),
        ('mirror', 0, 65.8),
        ('right brace', 100, 100),
        ('left brace', -100, 100),
        ('drive + pusher + drive pawl', -23, -400),
        ('brake actuator and pawl', 23, -270),
    ):
        if hit(x, y):
            return n, r
    return f'fixed part at ({r.bbox().center().x*ly.dbu:.0f}, {r.bbox().center().y*ly.dbu:.0f})', r


free, P = [], {}
for c in grp.values():
    n, r = name(c)
    r1 = kdb.Region([p for k, p in c if k == 1])
    r2 = kdb.Region([p for k, p in c if k == 2])
    anch = not (r1 & G['ANCHOR1']).is_empty() or not (r2 & G['ANCHOR2']).is_empty()
    P[n] = r.merged()
    free += [] if anch else [n]
    print(f"  {'anchored' if anch else 'FREE    '} {n}")
want = {'wheel', 'mirror', 'right brace', 'left brace'}
bad += set(free) != want
print(f"  {'ok  ' if set(free) == want else 'FAIL'} free parts are exactly wheel, mirror and two braces")
report('Every anchor is covered by polysilicon', (G['ANCHOR1'] - G['POLY1']) + (G['ANCHOR2'] - G['POLY2']))
n_a = G['ANCHOR1'].count()
bad += n_a != 14 * 3 + 9
print(f"  {'ok  ' if n_a == 51 else 'FAIL'} ANCHOR1 openings: {n_a} (14 actuators x 3 + 9 pads = 51)")
print('5. MOVEMENT')


def mv(r, dx=0, dy=0, a=0):
    return r.transformed(kdb.DCplxTrans(1, a, False, dx, dy).to_itrans(ly.dbu))


tight = lambda r: (r.sized(-u(0.13), 2))  # 0.13 um allowance for the 0.25 um grid
wheel = P['wheel']
others = (
    sum((r for n, r in P.items() if n.startswith('fixed')), kdb.Region())
    + P['drive + pusher + drive pawl']
    + P['brake actuator and pawl']
)
report(
    'Wheel turns -90 to +90 deg with the pawls retracted as drawn',
    [k for k in range(-90, 91, 2) if not (tight(mv(wheel, a=k)) & others).is_empty()] and others or [],
)
near = kdb.Region(kdb.DBox(-60, -262, 60, -200).to_itype(ly.dbu))
dp = P['drive + pusher + drive pawl'] & near & P2
bp = P['brake actuator and pawl'] & near & P2
teeth = wheel & P2


def ov(a, b):
    return (tight(a) & tight(b)).area() * ly.dbu**2


worst = {}
for k in range(-90, 90, 2):
    w0, w1 = mv(teeth, a=k), mv(teeth, a=k + 2)
    for t, x in (
        ('both pawls meshed before the step', ov(mv(dp, 0, 6.5), w0) + ov(mv(bp, 0, 6.5), w0)),
        ('drive pawl after its 8 um push, 0.7 um lower on the arc', ov(mv(dp, 7.9, 5.8), w1)),
        ('brake pawl meshed after the step', ov(mv(bp, 0, 6.5), w1)),
        ('drive pawl lifted 6.5 um, returning', max(ov(mv(dp, d, 0), w1) for d in (8, 4, 0))),
    ):
        worst[t] = max(worst.get(t, 0), x)
for t, x in worst.items():
    bad += x > 0.5
    print(f"  {'ok  ' if x <= .5 else 'FAIL'} {t}: overlap with the wheel {x:.2f} um2 (largest of 90 steps)")
gap = min(d for d in [x / 4 for x in range(1, 60)] if not (dp.sized(u(d), 2) & teeth).is_empty())
print(f'  gap between drive pawl and wheel as drawn: about {gap:.2f} um')
print('6. HINGES, turning the pin from 0 to 90 deg')


def clear(
    half_w, half_t, gap=0.75, below=1.25
):  # square pin in the Poly2 channel, wheel resting on its dimples
    r = []
    for k in range(91):
        a = math.radians(k)
        w = half_w * math.cos(a) + half_t * math.sin(a)
        t = half_w * math.sin(a) + half_t * math.cos(a)
        r.append((2 * (half_w + gap) - 2 * w, 2 * half_t + gap + below - 2 * t))
    return min(x for x, _ in r), min(y for _, y in r)


cw, ct = clear(1, 1)
bad += min(cw, ct) <= 0
print(
    f"  {'ok  ' if min(cw, ct) > 0 else 'FAIL'} 2 x 2 um pin: smallest free space {cw:.2f} um sideways, {ct:.2f} um in height"
)
pl = kdb.Region(kdb.DBox(-60, 67.5, 60, 290).to_itype(ly.dbu))
br = kdb.Region(kdb.DBox(101.5, 0, 320, 220).to_itype(ly.dbu))
over = (P['wheel'] & P2) & ((P['mirror'] & pl) + (P['right brace'] & br))
bad += not over.is_empty()
print(f"  {'ok  ' if over.is_empty() else 'FAIL'} no Poly2 lies over a plate that has to swing up")
print('RESULT:', 'all checks passed' if not bad else f'{bad} checks failed')
