"""3D view of the stepping mirror, built from the layout file. Needs: gdstk, shapely.
Usage: python make_3d.py <layout.gds> <template.html> <three.min.js> <output.html>"""

import sys, json
import numpy as np
from scipy.linalg import solve_banded
import gdstk
from shapely.geometry import Polygon, box
from shapely.ops import unary_union as U

top = gdstk.read_gds(sys.argv[1]).top_level()[0]


def cell(names, layer):
    ps = [
        p
        for r in top.references
        if not names or r.cell.name in names
        for p in r.get_polygons(layer=layer, datatype=0)
    ]
    return U([Polygon(p.points).buffer(0) for p in ps]) if ps else Polygon()


P0, A1, DI, P1, VIA, A2, P2, ME, H1, H2 = 13, 43, 50, 45, 47, 52, 49, 51, 0, 1
allv, allp2 = cell((), VIA), cell((), P2)
cut = lambda g: g.difference(allv.difference(allp2))  # stacked areas are cut with the Poly2 mask
W, ROW = ('WHEEL',), ('DRIVE_ROW', 'PUSHER_ROW', 'BRAKE_ROW')
out = []


def geoms(g):
    return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if isinstance(p, Polygon) and p.area > 0.3]


def add(body, colour, z0, z1, g, grid=0, arm=0):
    if grid:  # small cells so that long beams can bend
        x0, y0, x1, y1 = [int(v // grid) for v in g.bounds]
        g = [
            q
            for i in range(x0, x1 + 1)
            for j in range(y0, y1 + 1)
            for q in geoms(g.intersection(box(i * grid, j * grid, (i + 1) * grid, (j + 1) * grid)))
        ]
    else:
        g = geoms(g)
    ring = lambda r: [round(v * 4) for c in list(r.coords)[:-1] for v in c]
    out.append(
        dict(
            b=body,
            c=colour,
            z=[z0, z1],
            h=arm,
            p=[[ring(p.exterior)] + [ring(i) for i in p.interiors] for p in g],
        )
    )


add('fixed', 'poly0', 0, 0.5, cell((), P0))
wh = cut(cell(W, P1)).difference(U([cell(W, H1), cell(('PAWLS',), P2)]))
rim = cell(W, P2)
caps = U([p for p in geoms(rim) if p.area < 2000])
teeth = rim.difference(caps)
add('wheel', 'poly1', 1.25, 3.25, wh)
add('wheel', 'poly2', 3.25, 4.75, teeth)
add('wheel', 'poly2', 4.0, 5.5, caps)
add('wheel', 'poly2', 3.25, 4.0, cell(W, VIA).intersection(caps))
add('fixed', 'poly2', 0.5, 5.25, cell(('HUB',), A2))
add('fixed', 'poly2', 5.25, 6.75, cell(('HUB',), P2).difference(cell(('HUB',), H2)))
add('mirror', 'mirror', -1, 1, cell(('MIRROR',), P1).difference(cell(('MIRROR',), H1)))
br = cell(('BRACE',), P1).difference(cell(('BRACE',), H1))
add('braceR', 'poly1', -1, 1, br.intersection(box(0, -500, 500, 500)))
add('braceL', 'poly1', -1, 1, br.intersection(box(-500, -500, 0, 500)))
# electrical parts: everything that sits on pads or supply bars is fixed, the rest bends
rows = U([cell(ROW, P1), cell(('PAWLS',), P1)])
rows = cut(rows).difference(cell(W, P2).buffer(0.5))
metal_zone = cell(ROW + ('GROUND',), P2).buffer(4.1, join_style=2)
# the 14 arm pairs are separate bodies, so that the page can colour them by temperature. Local axes: v across the arms, u from the tip (0) to the anchors (240)
ACT = (
    [['D', -520 + 40 * i, -239, 0] for i in range(5)]
    + [['D', -520 + 40 * i, -273, 1] for i in range(5)]
    + [['P', -6, -510 - 40 * i, 2] for i in range(3)]
    + [['B', 32, -264, 2]]
)


def place(a, v, u):
    return [(a[1] + v, a[2] + u), (a[1] + v, a[2] - u), (a[1] + u, a[2] - v)][
        a[3]
    ]  # the three orientations used in make_gds.py


ends = U(
    [box(*[f(place(a, -14, 240)[k], place(a, 24, 242)[k]) for f in (min, max) for k in (0, 1)]) for a in ACT]
)
fix = U(
    [p for p in geoms(rows.intersection(U([metal_zone, cell(ROW, A1).buffer(4.6, join_style=2)])))]
    + [cell(('GROUND',), P1), rows.intersection(ends)]
)
add('fixed', 'poly1', 2, 4, fix)
add('fixed', 'poly1', 0, 2, cell((), A1))
add('fixed', 'poly2', 4, 5.5, cell(ROW + ('GROUND',), P2))
add('fixed', 'metal', 5.5, 6, cell((), ME))
mov = rows.difference(fix).difference(box(-42.5, -242.2, 42.5, -200).difference(cell(('PAWLS',), P2)))
br_zone = box(5, -300, 400, -200)
arms = U(
    [box(*[f(place(a, 0, 0)[k], place(a, 20.5, 240)[k]) for f in (min, max) for k in (0, 1)]) for a in ACT]
)
heat = mov.intersection(arms)
rest = mov.difference(arms)
assert (
    abs(heat.area - 14 * (240 * 2.5 + 200 * 16 + 40 * 2.5 + 4 * 2)) < 14 * 12
), 'the arm pairs were not found at the expected places'
for g, k, n in ((heat, 1, 10), (rest, 0, 20)):
    add('brake', 'poly1', 2, 4, g.intersection(br_zone), n, k)
    add('drive', 'poly1', 2, 4, g.difference(br_zone), n, k)
# dimples: feet of Poly1, 0.75 um below the film. Each foot belongs to the part that it is moulded into, so it moves with that part.
foot = {
    'wheel': (cell(W, DI), 0.5, 1.25),
    'braceR': (cell(('BRACE',), DI).intersection(box(0, -500, 500, 500)), -1.75, -1),
    'braceL': (cell(('BRACE',), DI).intersection(box(-500, -500, 0, 500)), -1.75, -1),
    'brake': (cell(ROW, DI).intersection(br_zone), 1.25, 2),
    'drive': (cell(ROW, DI).difference(br_zone), 1.25, 2),
}
film = dict(wheel=wh, braceR=br, braceL=br, brake=mov.intersection(br_zone), drive=mov.difference(br_zone))
for b, (g, z0, z1) in foot.items():
    assert g.difference(film[b].buffer(0.01)).area < 0.1, f'a dimple of {b} has no Poly1 above it'
    add(b, 'poly1', z0, z1, g)
assert (
    abs(sum(g.area for g, _, _ in foot.values()) - cell((), DI).area) < 1
), 'a dimple of the layout is missing in the model'
pw = cell(('PAWLS',), P2)
add('brake', 'poly2', 4, 5.5, pw.intersection(br_zone))
add('drive', 'poly2', 4, 5.5, pw.difference(br_zone))


def floating():  # every piece must touch another piece of its own body, above, below or beside it
    P = [
        (
            o['b'],
            o['z'],
            Polygon(
                [(x / 4, y / 4) for x, y in zip(r[0][::2], r[0][1::2])],
                [[(x / 4, y / 4) for x, y in zip(h[::2], h[1::2])] for h in r[1:]],
            ).buffer(0.13),
        )
        for o in out
        for r in o['p']
    ]
    from shapely.strtree import STRtree

    T = STRtree([p[2] for p in P])
    bad = []
    for i, (b, z, g) in enumerate(P):
        base = z[0] == 0 or b == 'fixed' and z[0] <= 0.5
        if not base and not any(
            j != i and P[j][0] == b and P[j][1][0] <= z[1] + 0.01 and P[j][1][1] >= z[0] - 0.01
            for j in T.query(g, 'intersects')
        ):
            bad.append((b, z, [round(v) for v in g.bounds]))
    return bad


print('pieces that touch nothing in their own body:', floating())


# temperature along the folded arm during one step: the heat equation of matlab/arm_temperature.m at 3.17 mA, solved until every step is the same
def heating(phases, I=3.17e-3, f=150, n=400, dt=5e-6, rows=120, cols=49):
    L, Lc, g, wh, wc, h, rho, xi, kp = 240e-6, 200e-6, 2e-6, 2.5e-6, 16e-6, 2e-6, 1.1e-5, 1.3e-3, 30
    s = np.linspace(0, 2 * L + g, n)
    d = s[1] - s[0]
    w = np.where((s > L) & (s <= L + g + Lc), wc, wh)
    RT = 2e-6 / 0.026 + 0.6e-6 / 2.25
    G = (h / w * (2 * 2e-6 / h + 1) + 1) * w / RT
    k = kp * h * (w[:-1] + w[1:]) / 2 / d**2
    q = rho / (w * h)
    C = 2300 * 714 * w * h
    m = n - 2
    N = round(1 / f / dt)
    T = np.zeros(m)
    i = slice(1, -1)

    def band(on):
        b = np.zeros((3, m))
        r = dt / C[i]
        b[1] = 1 + r * (k[:-1] + k[1:] + G[i] - on * I * I * xi * q[i])
        b[0, 1:] = -(r * k[1:])[:-1]
        b[2, :-1] = -(r * k[:-1])[1:]
        return b

    B = [band(0), band(1)]
    keep = {round(j * N / rows): j for j in range(rows + 1)}
    for cycle in range(4):
        TT, V, TM = np.zeros((rows + 1, cols)), np.zeros(rows + 1), np.zeros(rows + 1)
        for j in range(N + 1):
            on = j * 6 < phases * N
            if j in keep:
                full = np.r_[0, T, 0]
                r = keep[j]
                TT[r] = np.interp(np.linspace(0, 2 * L + g, cols), s, full) + 20
                TM[r] = full.max() + 20
                V[r] = on * I * np.sum(q * (1 + xi * full)) * d
            if j < N:
                T = solve_banded((1, 1), B[on], T + on * dt * I * I * q[i] / C[i])
    lost = np.sum(G[i] * full_on(B, I, dt, q, C, i)) * d
    total = I * I * np.sum(q[i] * (1 + xi * full_on(B, I, dt, q, C, i))) * d
    return (
        dict(T=TT.round().astype(int).tolist(), V=V.round(3).tolist(), M=TM.round(1).tolist()),
        lost / total,
        V.max(),
        TM.max(),
    )


def full_on(B, I, dt, q, C, i):
    T = np.zeros(len(q) - 2)
    for _ in range(1500):
        T = solve_banded((1, 1), B[1], T + dt * I * I * q[i] / C[i])
    return T


sim = {}
for ph in (2, 3):
    sim[ph], share, vm, tm = heating(ph)
    print(
        f'{ph} phases on: V {sim[ph]["V"][0]:.2f} to {vm:.2f} V, highest temperature {tm:.0f} C, {share*100:.0f} % of the heat goes through the gap when steady, left at the next start {sim[ph]["M"][-1]-20:.1f} K'
    )
assert abs(vm - 2.60) < 0.02 and abs(tm - 262) < 2, 'does not agree with matlab/results/log_sim3_motion.txt'
t = open(sys.argv[2], encoding='utf8').read()
t = t.replace(
    '/*SIM*/null', json.dumps(dict(act=ACT, tab=sim, gap=round(share * 100)), separators=(',', ':'))
)
lib = (
    open(sys.argv[3], encoding='utf8').read()
    if sys.argv[3].endswith('.js') and not sys.argv[3].startswith('http')
    else None
)
t = t.replace('/*DATA*/null', json.dumps(out, separators=(',', ':')))
t = t.replace('<!--THREE-->', f'<script>{lib}</script>' if lib else f'<script src="{sys.argv[3]}"></script>')
open(sys.argv[4], 'w', encoding='utf8').write(t)
print(len(t) // 1024, 'KB', [(o['b'], o['c'], len(o['p'])) for o in out])
