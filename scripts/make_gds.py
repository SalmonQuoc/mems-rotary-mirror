"""MUMPs layout of the stepping rotary mirror, written as GDSII. Lengths in um, 0.25 um grid.
Needs: pip install gdstk shapely numpy; design_numbers.py in the same folder.
Usage: python make_gds.py <output.gds>
Layer numbers: Lec 8-1 p. 6 and MUMPs handbook Rev. 7.0 Table 2.3. Rule letters: handbook Tables 2.4-2.6."""

import sys, math, datetime
import gdstk
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, Point, box
from shapely.ops import unary_union as U
from shapely.affinity import translate, scale
from shapely import set_precision
from design_numbers import (
    R,
    TH,
    R_DIM,
    R_FL,
    R_HOLE,
    R_POST,
    YH,
    CHORD,
    MW,
    MH,
    H_TAB,
    SLOT,
    L,
    LC,
    WH,
    WC,
    GAP,
    L_TD,
    L_TP,
    W_T,
)

LAY = dict(
    POLY0=13, ANCHOR1=43, DIMPLE=50, POLY1=45, VIA=47, ANCHOR2=52, POLY2=49, METAL=51, HOLE1=0, HOLE2=1
)
NOTE = 100  # text labels only, not a mask
GRID, SHIFT, PIT = 0.25, 6.5, 40  # pawl drawn 6.5 um away from full mesh; actuator pitch 40
C = {}  # cell name -> {layer: geometry}


def add(cell, layer, *g):
    C.setdefault(cell, {}).setdefault(layer, []).extend(g)


def ins(g, d):
    return g.buffer(-d, join_style=2)


def sq(x, y, a):
    return box(x - a / 2, y - a / 2, x + a / 2, y + a / 2)


def pol(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def mx(g):
    return scale(g, -1, 1, origin=(0, 0))


def sector(r0, r1, h, n=140):  # ring sector centred on -90 deg, half angle h
    a = np.linspace(-90 - h, -90 + h, n)
    return Polygon([pol(r1, t) for t in a] + [pol(r0, t) for t in a[::-1]])


# ---------------- wheel ----------------
XB, S0 = 100, 187  # brace hinge axis; slot bottom above the hinge axis
Y1, Y2 = 57, 167  # lower and upper edge of the brace plate
disc = Point(0, 0).buffer(R - 12, 60).intersection(box(-300, -300, 300, CHORD))
prong = box(64, 40, 96, 203)


def rnd(r):
    return Point(0, 0).buffer(r, 90)


HX = 35  # mirror staples at x = +-35
HY = (41, 178)  # brace staples: 137 apart
b_pocket = box(XB - 4, HY[0] - 22, XB + 26, CHORD + 3)  # opening in the wheel around the lower brace hinge
tab = [box(c - 10, 30, c + 10, YH - 4) for c in (-HX, HX)]  # wheel tongues that carry the mirror staples
p1 = U([disc, prong, mx(prong)] + tab).difference(
    U([b_pocket, mx(b_pocket), Point(0, 0).buffer(R_HOLE + 0.05, 24)])
)  # +.05: gap to the post >= 3 (rule K) after rounding to the grid
sheet = sector(R - 14, R + 6, 99.9)  # continuous Poly1 under the stacked teeth
add('WHEEL', 'POLY1', p1, sheet)
add('WHEEL', 'VIA', sector(R - 16, R + 12, 101.2))
rim = [pol(R - 20, t) for t in np.linspace(-90 + 102.3, -90 - 102.3, 140)]
rim += [pol(R - TH, -90 - 102.3)]
for k in range(-99, 100, 2):  # tooth centres at odd degrees from -90
    rim += [
        pol(R - TH, -90 + k - 0.7),
        pol(R, -90 + k - 0.3),
        pol(R, -90 + k + 0.3),
        pol(R - TH, -90 + k + 0.7),
    ]
rim += [pol(R - TH, -90 + 102.3)]
add('WHEEL', 'POLY2', Polygon(rim))


# staple hinges (E1 Fig. 2d, E13 Fig. 24): local u along the pin, v from the wheel to the plate, pin at |v| <= 1
def place(g, c, side):  # side 'm': mirror hinge (pin along x); 'b': right brace hinge (pin along y)
    if side == 'm':
        return translate(g, c, YH)
    return translate(Polygon([(v, u) for u, v in g.exterior.coords]), XB, c)


WIN, EAR = box(-9, 1, 9, 19), box(-12, -1, 12, 22)  # window around the island; outer edge of a hinge loop


def staple(c, side, end=0):  # Poly1 island inside the window, Poly2 bridge over the pin, one via at each foot
    f = lambda u0, v0, u1, v1: box(min(u0 * end, u1 * end), v0, max(u0 * end, u1 * end), v1)
    leg = [box(-6, -15, 6, 15)]
    foot = box(-2, -11, 2, -8)
    if end:  # cap over the pin end (u = 18.5): limits sliding along the pin to 0.75 um
        leg += [f(-6, -15, 23.5, -4), f(14.5, -15, 23.5, 3)]
        foot = f(-2, -11, 19.5, -8)
    for ly, gs in (('POLY1', [box(-6, 4, 6, 15)]), ('POLY2', [U(leg)]), ('VIA', [box(-2, 8, 2, 11), foot])):
        for g in gs:
            q = place(g, c, side)
            add('WHEEL', ly, q)
            if side == 'b':
                add('WHEEL', ly, mx(q))


for c in (-HX, HX):
    staple(c, 'm')
staple(HY[0], 'b', -1)
staple(HY[1], 'b', 1)
w_dim = [sq(*pol(R_DIM, a), 4) for a in range(-185, 6, 19)] + [sq(*pol(75, a), 4) for a in (-150, -90, -30)]
w_dim += [sq(s * x, y, 4) for s in (1, -1) for x, y in ((80, 150), (80, 110), (73, 190))]
add('WHEEL', 'DIMPLE', *w_dim)
# ---------------- hub ----------------
add('HUB', 'POLY2', Point(0, 0).buffer(R_FL, 24))
add('HUB', 'ANCHOR2', Point(0, 0).buffer(R_POST - 0.1, 24))
hub_h = [sq(*pol(37, 22.5 + 45 * i), 4) for i in range(8)]
add('WHEEL', 'HOLE1', *hub_h)
add('HUB', 'HOLE2', *[h.buffer(2, join_style=2) for h in hub_h])
add(
    'GROUND',
    'POLY0',
    U([rnd(230.5), box(-313, 50, 313, 172), box(-117, 50, 117, 292), box(-15, 285, 15, 345)])
    .buffer(6, join_style=2)
    .buffer(-6, join_style=2),
)

# ---------------- mirror, drawn flat ----------------
h = MW / 2
m = box(-h, YH - 1, h, YH + MH)
arm = [
    box(h - 1, YH + H_TAB - 4, XB + 8, YH + H_TAB + 4),  # rigid tab, goes into the brace slot
    box(42, YH + S0 + 1, XB + 12, YH + S0 + 3.5),  # spring finger
    box(XB - 7, YH + S0 - 3, XB - 2, YH + S0 + 2),  # inner stop
    Polygon(
        [
            (XB + 2, YH + S0 + 2),
            (XB + 2, YH + S0 - 3),
            (XB + 4, YH + S0 - 3),
            (XB + 8, YH + S0 + 1),
            (XB + 8, YH + S0 + 2),
        ]
    ),
]  # barb
notch = box(42, YH + S0 - 6, h, YH + S0 + 6.5)
m = U(
    [m.difference(U([notch, mx(notch)] + [place(WIN, c, 'm') for c in (-HX, HX)]))]
    + arm
    + [mx(a) for a in arm]
)  # windows leave the 2 um pin at the lower edge
m = m.difference(box(-6, 266, 6, 278))  # opening for the probe tip
add('MIRROR', 'POLY1', m)
# ---------------- right brace, drawn flat ----------------
xe = XB + H_TAB + 8
b = Polygon([(XB - 1, Y1), (xe, Y1), (xe, 90), (XB + 70, Y2), (XB - 1, Y2)])
slot = U(
    [
        box(XB + S0, YH - SLOT / 2, xe, YH + SLOT / 2),
        Polygon(
            [
                (xe - 5, YH - SLOT / 2),
                (xe, YH - SLOT / 2 - 2),
                (xe, YH + SLOT / 2 + 2),
                (xe - 5, YH + SLOT / 2),
            ]
        ),
    ]
)
ears = U(
    [place(EAR, c, 'b') for c in HY]
    + [
        box(XB - 1, HY[0] + 11, XB + 22, Y1 + 1),
        box(XB - 1, HY[0] - 18.5, XB + 1, HY[0]),
        box(XB - 1, HY[1], XB + 1, HY[1] + 18.5),
    ]
)  # loops and pin ends
b = U([b.difference(slot), ears]).difference(U([place(WIN, c, 'b') for c in HY]))
add('BRACE', 'POLY1', b)
add('BRACE', 'DIMPLE', *[sq(x, y, 4) for x, y in ((130, 80), (130, 145), (200, 80), (200, 120), (265, 80))])

# ---------------- one thermal actuator: u = y (tip at 0, anchors at 240), v = x (moves to +x) ----------------
A = 'THERMAL_ACTUATOR'
v2 = WH + GAP
add(
    A,
    'POLY1',
    box(0, 0, WH, L + 1),
    box(0, 0, v2 + WC, 4),
    box(v2, 0, v2 + WC, LC),
    box(v2, LC - 1, v2 + WH, L + 1),
    box(-13, L, WH, L + 31),
    box(v2, L, 22.5, L + 27),
)  # arms, tip bar, hot pad with lead, cold pad
add(A, 'DIMPLE', *[sq(v2 + WC / 2, u, 4) for u in (30, 85, 140, 190)])
add(A, 'ANCHOR1', box(-9, L + 5, -1.5, L + 23), box(8.5, L + 5, 18.5, L + 23), box(8.5, L + 67, 18.5, L + 82))
add(A, 'POLY0', box(3.5, L, 23.5, L + 87))  # underpass from the cold pad to the minus bus


# ---------------- rows of actuators with buses ----------------
def stack(cell, g, anchors=()):  # Poly1 + Poly2 + metal conductor
    g = U(g)
    add(cell, 'POLY1', g)
    add(cell, 'POLY2', ins(g, 4))
    add(cell, 'VIA', ins(g, 8))
    add(cell, 'METAL', ins(g, 7))


def pad(cell, x, y):
    add(cell, 'POLY0', sq(x, y, 100))
    add(cell, 'ANCHOR1', sq(x, y, 80))
    return sq(x, y, 90)


def row(name, n, plus, minus, flex=True):
    ve = PIT * (n - 1) + 26
    if flex:
        for i in range(n):
            add(
                name,
                'POLY1',
                *[
                    translate(g, PIT * i, 0)
                    for g in (box(0, -9, 4, 1), box(3, -9, 34, -7), box(33, -13.5, 36.5, -7))
                ],
            )
    stack(name, [box(-17, L + 30, ve, L + 58)] + plus(name, ve))
    stack(name, [box(-17, L + 62, ve, L + 102)] + minus(name, ve))


row(
    'DRIVE_ROW',
    5,
    lambda c, e: [box(-45, L + 30, 0, L + 58), pad(c, -80, L + 44)],
    lambda c, e: [box(20, L + 100, 60, L + 125), pad(c, 40, L + 162)],
)
row(
    'PUSHER_ROW',
    3,
    lambda c, e: [box(e - 1, L + 30, e + 60, L + 58), pad(c, e + 94, L + 44)],
    lambda c, e: [box(20, L + 100, 60, L + 125), pad(c, 40, L + 162)],
)
row(
    'BRAKE_ROW',
    1,
    lambda c, e: [box(-45, L + 30, 0, L + 58), pad(c, -80, L + 44)],
    lambda c, e: [box(-14, L + 100, 23, L + 125), pad(c, 4.5, L + 162)],
    flex=False,
)
g0 = pad('GROUND', 0, 390)
stack('GROUND', [g0])

# ---------------- pawls, tethers and moving bars ----------------
P = 'PAWLS'
YA = -256  # line of the drive force
for s, name in ((-1, 'drive'), (1, 'brake')):
    top = [pol(R, a) for a in np.linspace(-90 + s * 9.05, -90 + s * 2.5, 8)]
    x0, x1 = sorted((s * 36, s * 10))
    body = Polygon([(s * 36, YA + 5 + SHIFT)] + top + [(s * 10, YA + 5 + SHIFT)])
    teeth = [
        Polygon(
            [
                pol(R + 0.5, -90 + s * k - 0.6),
                pol(R - 3.5, -90 + s * k - 0.25),
                pol(R - 3.5, -90 + s * k + 0.25),
                pol(R + 0.5, -90 + s * k + 0.6),
            ]
        )
        for k in (4, 6, 8)
    ]
    add(P, 'POLY2', translate(U([body] + teeth), 0, -SHIFT))
    add(P, 'POLY1', box(x0 + 4, YA - 5, x1 - 4, YA + 16))
add(P, 'POLY1', box(-42, -242, 42, -212))
add(P, 'VIA', box(-47, -247, 47, -212))  # sheet and via around both pawls
XD = -32 - L_TD
add(
    P, 'POLY1', box(XD - 1, YA - W_T / 2, -31, YA + W_T / 2), box(-494, YA - 4, XD, YA + 4)
)  # drive tether, drive bar
YP = YA - 5 - L_TP
add(
    P, 'POLY1', box(-23 - W_T / 2, YP - 1, -23 + W_T / 2, YA - 4), box(-27, YP - 129, -19, YP)
)  # pusher tether, pusher bar
add(P, 'POLY1', box(14, -284.5, 33, YA - 4))  # brake arm


# ---------------- release holes: added until no hidden point is farther than 18.5 um from an opening ----------------
def holes(cell, area, keep, a=4, target=18.5, start=()):
    from shapely import distance, points, contains_xy

    hs = list(start)
    ok = ins(area.difference(keep.buffer(3)), 4 + a / 2)
    x0, y0, x1, y1 = area.bounds
    X, Y = np.meshgrid(np.arange(x0, x1, 1.0), np.arange(y0, y1, 1.0))
    X, Y = X.ravel(), Y.ravel()
    inn = contains_xy(area, X, Y)
    X, Y = X[inn], Y[inn]
    good = contains_xy(ok, X, Y)
    d = distance(points(X, Y), area.boundary)
    for h_ in hs:
        d = np.minimum(d, distance(points(X, Y), h_))
    new = []
    while True:
        e = np.where(good, d, 0)
        i = int(e.argmax())
        if d.max() <= target or e[i] < 9:
            break
        # among allowed places take the one that helps the worst point most
        w = int(d.argmax())
        c = np.where(good & (np.hypot(X - X[w], Y - Y[w]) < 12), d, 0)
        j = int(c.argmax()) if c.max() > 0 else i
        q = sq(round(X[j] * 2) / 2, round(Y[j] * 2) / 2, a)
        new.append(q)
        d = np.minimum(d, distance(points(X, Y), q))
    print(f'  {cell}: {len(new)} release holes, farthest hidden point {d.max():.1f} um')
    return new


mir = [
    sq(x, y, 4)
    for x in (-45, -15, 15, 45)
    for y in range(80, 286, 27)
    if not (abs(x) == 45 and (243 < y < 264 or y < 95))
]
add('MIRROR', 'HOLE1', *mir)
add('MIRROR', 'HOLE1', *holes('MIRROR', m, Polygon(), start=mir))
add('BRACE', 'HOLE1', *holes('BRACE', b, U(C['BRACE']['DIMPLE'])))
wh = U([p1, sector(R - 14, R, 99.9)])
keep = U(C['WHEEL']['POLY2'] + C['WHEEL']['VIA'] + w_dim + [Point(0, 0).buffer(R_FL)])
ring = [
    sq(*[round(2 * t) / 2 for t in pol(r, a)], 4)
    for r in range(63, 200, 27)
    for a in np.arange(0, 359.9, 360 / round(2 * math.pi * r / 27))
]
ok = ins(wh.difference(keep.buffer(3)), 4)
ring = [q for q in ring if ok.contains(q)]
add('WHEEL', 'HOLE1', *ring, *holes('WHEEL', wh, keep, start=hub_h + ring))

# ---------------- write ----------------
N_MAX = 199  # most corners per polygon: larger ones are flagged by the L-Edit rule check


def simple(g):  # polygons without inner holes, at most N_MAX corners
    g = set_precision(U(g) if isinstance(g, list) else g, GRID)
    out, todo = [], [
        p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if isinstance(p, Polygon) and p.area > 0
    ]
    while todo:
        p = todo.pop()
        if not p.interiors and len(p.exterior.coords) <= N_MAX + 1:
            out.append(p)
            continue
        c = round((Polygon(p.interiors[0]) if p.interiors else box(*p.bounds)).centroid.x / GRID) * GRID
        x0, y0, x1, y1 = p.bounds
        for half in (box(x0 - 1, y0 - 1, c, y1 + 1), box(c, y0 - 1, x1 + 1, y1 + 1)):
            q = set_precision(p.intersection(half), GRID)
            todo += [
                r for r in (q.geoms if hasattr(q, 'geoms') else [q]) if isinstance(r, Polygon) and r.area > 0
            ]
    return out


def build(path):
    lib = gdstk.Library('MIRROR_MUMPS', unit=1e-6, precision=1e-9)
    cells = {n: lib.new_cell(n) for n in C}
    for n, ls in C.items():
        for ly, g in ls.items():
            for p in simple(g):
                cells[n].add(gdstk.Polygon(list(p.exterior.coords)[:-1], layer=LAY[ly]))
    ref = lambda n, o=(0, 0), rot=0, fl=False: gdstk.Reference(
        cells[n], o, rotation=math.radians(rot), x_reflection=fl
    )
    for n, k in (('DRIVE_ROW', 5), ('PUSHER_ROW', 3), ('BRAKE_ROW', 1)):
        for i in range(k):
            cells[n].add(ref(A, (PIT * i, 0)))
    top = lib.new_cell('TOP_ROTARY_MIRROR')
    top.add(
        *[ref(n) for n in ('GROUND', 'WHEEL', 'HUB', 'MIRROR', 'BRACE', 'PAWLS')],
        ref('BRACE', rot=180, fl=True),
    )
    top.add(ref('DRIVE_ROW', (-520, YA + 17)), ref('DRIVE_ROW', (-520, YA - 17), fl=True))
    top.add(ref('PUSHER_ROW', (-6, YP - 9), rot=-90), ref('BRAKE_ROW', (32, -264), rot=-90))
    for t, x, y in (
        ('DRIVE + (1)', -600, YA + 17 + L + 44),
        ('DRIVE - (1)', -480, YA + 17 + L + 162),
        ('DRIVE + (2)', -600, YA - 17 - L - 44),
        ('DRIVE - (2)', -480, YA - 17 - L - 162),
        ('PUSHER +', -6 + L + 44, YP - 9 - 106 - 94),
        ('PUSHER -', -6 + L + 162, YP - 49),
        ('BRAKE +', 32 + L + 44, -184),
        ('BRAKE -', 32 + L + 162, -268.5),
        ('POLY0', 0, 390),
    ):
        top.add(gdstk.Label(t, (x, y), layer=NOTE))
    # a fixed time stamp keeps the file identical from run to run
    lib.write_gds(path, max_points=8000, timestamp=datetime.datetime(2026, 12, 23))


if __name__ == '__main__':
    build(sys.argv[1])
