"""Drive tether of the mirror: at which force does it bend up when the drive pushes, and when it pulls?

3D solid model of the ten drive actuators, the bar, the tether, the pawl and the pusher group, with the sizes of
make_gds.py. The actuators push or pull with equal forces at their tips, and one tooth of the wheel holds the pawl.
Two limits: the pawl can move up and down freely, or the teeth hold it at its height (friction, E14).
Usage: python drive_tether_3d.py    (about 10 s)"""

from concurrent.futures import ThreadPoolExecutor
import numpy as np
from design_numbers import GAP, L, L_TD, L_TP, LC, N_DRIVE, W_T, WC, WH
from two_layer_beam import buckling

YA, X_BAR, X_PAWL, X_PUSH, TOOTH = -256.0, -32.0 - L_TD, -36.0, -23.0, -226.0  # make_gds.py
YP, PITCH, STACK, PUSH = YA - 5 - L_TP, 40.0, 3.5, 1.6 * N_DRIVE  # 1.6 uN per actuator, E16 p. 176
X_BRIDGE = (
    -250.0
)  # Poly2 bridge over the tether, next to the bar: there the tether moves sideways by less than 0.75 um

V2, TIP = WH + GAP, WH + GAP + WC
ACTUATOR = [
    (0, 0, WH, L),
    (0, 0, TIP, 4),
    (V2, 0, TIP, LC),
    (V2, LC, V2 + WH, L),
    (0, -9, 4, 0),
    (4, -9, 33, -7),
    (33, -13, 36.5, -7),
]


def place(r, x, y, turn):
    """turn: 1 = arms point up, -1 = arms point down, 0 = arms point to the right (pusher)"""
    v0, u0, v1, u1 = r
    if turn:
        return x + v0, *sorted((y + turn * u0, y + turn * u1)), x + v1
    return x + u0, y - v1, y - v0, x + u1


def parts():
    """Rectangles (x0, y0, y1, x1): Poly1, anchored ends, tips of the drive actuators; the pawl is 3.5 um thick."""
    spots = [(-520 + PITCH * i, YA + 17 * s, s) for s in (1, -1) for i in range(5)]
    spots += [(-6, YP - 9 - PITCH * i, 0) for i in range(3)]
    poly1 = [place(r, *p) for p in spots for r in ACTUATOR]
    anchors = [place((0, L, V2 + WH, L), *p) for p in spots]
    tips = [place((V2, 0, TIP, 4), *p) for p in spots[:10]]
    poly1 += [
        (-494, YA - 4, YA + 4, X_BAR),
        (X_BAR, YA - W_T / 2, YA + W_T / 2, X_PAWL),
        (X_PAWL, YA - 5, TOOTH, -10),
    ]
    poly1 += [(X_PUSH - W_T / 2, YP, YA - 5, X_PUSH + W_T / 2), (-27, YP - 129, YP, -19)]
    return poly1, anchors, tips


def lines(v, step=16.0):
    v = np.unique(np.round(v, 3))
    return np.unique(
        np.concatenate(
            [np.linspace(a, b, int(np.ceil((b - a) / step)) + 1) for a, b in zip(v[:-1], v[1:])]
        ).round(6)
    )


def tether(sign=1, held=False, bridge=None):
    """sign: 1 = push, -1 = pull. Returns the force in the tether [uN] at which something buckles first, and the shape."""
    poly1, anchors, tips = parts()
    r = np.array(poly1)
    xs, ys, zs = (
        lines(np.r_[r[:, 0], r[:, 3], X_PUSH, bridge or X_PUSH]),
        lines(np.r_[r[:, 1], r[:, 2]]),
        np.array([0, 2, STACK]),
    )
    x, y = (xs[1:] + xs[:-1]) / 2, (ys[1:] + ys[:-1]) / 2
    solid = np.zeros((len(x), len(y), 2), bool)
    inside = lambda q, a, b: np.outer((a > q[0]) & (a < q[3]), (b > q[1]) & (b < q[2]))
    for q in poly1:
        solid[:, :, 0] |= inside(q, x, y)
    solid[:, :, 1] = inside((X_PAWL, YA - 5, TOOTH, -10), x, y)
    near = (
        lambda X, q: (X[:, 0] > q[0] - 0.01)
        & (X[:, 0] < q[3] + 0.01)
        & (X[:, 1] > q[1] - 0.01)
        & (X[:, 1] < q[2] + 0.01)
    )

    def fixed(X):
        hold = np.zeros((len(X), 3), bool)
        for q in anchors:
            hold[near(X, q)] = True
        tooth = (
            (abs(X[:, 1] - TOOTH) < 1e-6)
            & (abs(X[:, 0] - X_PUSH) < W_T / 2 + 1e-6)
            & (abs(X[:, 2] - 1) < 1e-6)
        )
        hold[tooth, :2] = True  # the teeth stop the pawl in the plane of the chip
        hold[tooth & (X[:, 0] < X_PUSH), 2] = held
        if bridge:
            hold[
                (abs(X[:, 0] - bridge) < 1e-6) & (abs(X[:, 1] - YA) < W_T) & (abs(X[:, 2] - 2) < 1e-6), 2
            ] = True
        return hold

    def force(X):
        f = np.zeros((len(X), 3))
        for q in tips:
            f[near(X, q), 0] += sign / N_DRIVE / near(X, q).sum()
        return f

    factor, X, shape, _, stress, cell = buckling(xs, ys, zs, solid, fixed, force=force, modes=4)
    cut = (
        (cell[:, 0] == np.flatnonzero((x > -200) & (x < -150))[0])
        & (abs(y[cell[:, 1]] - YA) < W_T / 2)
        & (cell[:, 2] == 0)
    )
    share = abs(stress[cut][..., 0].mean()) * W_T * 2.0  # part of the drive force that reaches the tether
    return share * factor[factor > 0][0], X, shape


CASES = {
    'push': (1, None),
    'push, bridge at the bar': (1, X_BRIDGE),
    'pull': (-1, None),
}


def table():
    jobs = [(s, held, b) for s, b in CASES.values() for held in (False, True)]
    with ThreadPoolExecutor() as pool:
        f = [float(r[0]) for r in pool.map(lambda j: tether(*j), jobs)]
    return {name: (f[2 * i], f[2 * i + 1]) for i, name in enumerate(CASES)}


if __name__ == '__main__':
    print(f'load: the drive gives at most {PUSH:.0f} uN')
    for name, (low, high) in table().items():
        print(
            f'{name:24s} pawl free to move up: {low:5.0f} uN (margin {low / PUSH:.1f}); pawl held by the teeth: {high:5.0f} uN (margin {high / PUSH:.1f})'
        )
