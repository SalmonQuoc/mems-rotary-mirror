"""Long beams in MUMPs: at which compressive film stress does the released beam bend up (buckle)?

3D solid model made of 20-node bricks. Step 1: the film expands by its free strain and the released
part relaxes. Step 2: the smallest factor on this state at which the part buckles.
Sources: E = 140 GPa, Lec 8-3 p. 7. Poisson's ratio 0.23, E15 Fig. 6. Films and film stress (10 MPa,
at most 20 MPa, compressive): MUMPs handbook Rev. 7.0, Table 2.8. Lengths in um, stress in MPa, force in uN.
Usage: python two_layer_beam.py    (about 10 s)"""

import itertools
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import LinearOperator, eigsh, splu

E, NU = 140e3, 0.23
T1, GAP, T2 = 2.0, 0.75, 1.5  # Poly1, second oxide, Poly2
W1, W2 = (
    20.0,
    12.0,
)  # widths: 4 um of Poly1 around Poly2 (rule O), 4 um of film around each via (rules H and L)
LOCK, LINE = 4.0, 3.0  # separate lock 4 x 4; width of the long lock, which Poly2 fills completely (2 x 1.5)
CROSS = (4.0, 100.0)  # flexible end: width and length of the cross-beam in Poly1
ROOM = 20.0  # highest film stress of the handbook

# ---------- shape functions of the 20-node brick at 27 Gauss points ----------
NODES = np.array([o for o in itertools.product((0, 1, 2), repeat=3) if o.count(1) <= 1])


def slopes(p):
    d = np.zeros((20, 3))
    for a, o in enumerate(NODES - 1):
        f, g = 1 + o * p, np.array(o, float)
        for i in range(3):
            if o[i] == 0:
                f[i], g[i] = 1 - p[i] ** 2, -2 * p[i]
        if o.all():
            s = o @ p - 2
            for i in range(3):
                d[a, i] = o[i] * np.prod(np.delete(f, i)) * (s + f[i]) / 8
        else:
            for i in range(3):
                d[a, i] = g[i] * np.prod(np.delete(f, i)) / 4
    return d


ROOT = np.sqrt(0.6)
POINTS = np.array(list(itertools.product((-ROOT, 0, ROOT), repeat=3)))
WEIGHT = np.array([np.prod(w) for w in itertools.product((5 / 9, 8 / 9, 5 / 9), repeat=3)])
SLOPES = np.array([slopes(p) for p in POINTS])
HOOKE = np.diag([E / (1 + NU)] * 3 + [E / 2 / (1 + NU)] * 3)
HOOKE[:3, :3] += E * NU / (1 + NU) / (1 - 2 * NU)
PAIRS = [(0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (0, 2)]


def buckling(xs, ys, zs, solid, fixed, strain=None, force=None, half=False, modes=2):
    """Grid lines, solid[i, j, k] = cell is polysilicon, fixed(X) = node x direction array of held movements.
    strain(z) = free film strain, force(X) = outer forces, half = symmetry plane at y = 0.
    Returns the factors to buckling, the nodes, the first shape, the movement before buckling and the stress.
    """
    xs, ys, zs = (np.asarray(v, float) for v in (xs, ys, zs))
    cell = np.argwhere(solid)
    n, ny, nz = len(cell), 2 * len(ys) - 1, 2 * len(zs) - 1
    at = 2 * cell[:, None] + NODES
    used, nodes = np.unique((at[..., 0] * ny + at[..., 1]) * nz + at[..., 2], return_inverse=True)
    nodes = nodes.reshape(n, 20)
    fine = lambda v: np.sort(np.r_[v, (v[1:] + v[:-1]) / 2])
    X = np.c_[fine(xs)[used // (ny * nz)], fine(ys)[used // nz % ny], fine(zs)[used % nz]]
    size = np.c_[np.diff(xs)[cell[:, 0]], np.diff(ys)[cell[:, 1]], np.diff(zs)[cell[:, 2]]]
    D = SLOPES * (2 / size)[:, None, None]
    w = WEIGHT * size.prod(1)[:, None] / 8
    B = np.zeros((n, 27, 6, 60))
    for c, (i, j) in enumerate(PAIRS):
        B[..., c, j::3] = D[..., i]
        B[..., c, i::3] = D[..., j]
    S = np.einsum('ab,egbc->egac', HOOKE, B)
    dof = (3 * nodes[..., None] + np.arange(3)).reshape(n, 60)
    total = 3 * len(X)

    def assemble(k, d):
        m = d.shape[1]
        return coo_matrix(
            (k.ravel(), (np.repeat(d, m, 1).ravel(), np.tile(d, (1, m)).ravel())), shape=(total,) * 2
        )

    K = assemble(np.einsum('egai,eg,egaj->eij', B, w, S, optimize=True), dof).tocsc()
    free = np.zeros((n, 27, 6))
    if strain:
        free[..., :2] = strain(zs[cell[:, 2], None] + size[:, 2, None] * (1 + POINTS[:, 2]) / 2)[..., None]
    load = np.zeros(total)
    np.add.at(load, dof, np.einsum('egai,eg,ega->ei', S, w, free, optimize=True))
    if force:
        load += force(X).ravel()
    hold = fixed(X)
    if half:
        hold[abs(X[:, 1]) < 1e-9, 1] = True
    go = np.flatnonzero(~hold.ravel())
    solve = splu(K[go][:, go])
    u = np.zeros(total)
    u[go] = solve.solve(load[go])
    stress = np.einsum('ab,egb->ega', HOOKE, np.einsum('egai,ei->ega', B, u[dof], optimize=True) - free)
    T = np.zeros((n, 27, 3, 3))
    for c, (i, j) in enumerate(PAIRS):
        T[..., i, j] = T[..., j, i] = stress[..., c]
    g = np.einsum('egia,egab,egjb,eg->eij', D, T, D, w, optimize=True)
    G = sum(assemble(g, 3 * nodes + i) for i in range(3)).tocsc()[go][:, go]
    back = LinearOperator((len(go),) * 2, matvec=solve.solve, dtype=float)
    value, shape = eigsh(-G, k=modes, M=K[go][:, go], Minv=back, which='LA', tol=1e-6)
    order = np.argsort(-value)
    first = np.zeros(total)
    first[go] = shape[:, order[0]]
    return 1 / value[order], X, first.reshape(-1, 3), u.reshape(-1, 3), stress, cell


# ---------- the beam designs ----------
def beam(length, films=2, locks=(), line=False, flexible=False, cells=60, strain=None):
    """Critical film stress [MPa]. locks = centres of separate locks; line = one lock along the whole beam;
    flexible = the right end stands on the middle of a thin cross-beam, otherwise both ends are fixed."""
    lock = LINE if line else LOCK
    edges = sorted([0, length] + [c + s * LOCK / 2 for c in locks for s in (-1, 1)])
    xs = np.unique(
        np.r_[
            tuple(
                np.linspace(a, b, int(np.ceil((b - a) * cells / length)) + 1)
                for a, b in zip(edges[:-1], edges[1:])
            )
        ]
    )
    ys = [0, lock / 2, (lock + W2) / 4, W2 / 2, W1 / 2]
    if flexible:
        xs = np.r_[xs, length + CROSS[0] / 2, length + CROSS[0]]
        ys = np.r_[ys, np.linspace(W1 / 2, CROSS[1] / 2, 11)[1:]]
    ys, zs = np.array(ys), np.array([0, T1, T1 + GAP, T1 + GAP + T2])
    x, y = (xs[1:] + xs[:-1]) / 2, (ys[1:] + ys[:-1]) / 2
    solid = np.zeros((len(x), len(y), 3), bool)
    main = x < length
    solid[:, :, 0] = np.outer(main, y < W1 / 2) | np.outer(~main, y < CROSS[1] / 2)
    if films == 2:
        joined = main if line else np.any([abs(x - c) < LOCK / 2 for c in locks], axis=0) & main
        solid[:, :, 1] = np.outer(joined, y < lock / 2)
        solid[:, :, 2] = np.outer(main, y < W2 / 2)

    def fixed(X):
        end = X[:, 1] > CROSS[1] / 2 - 1e-6 if flexible else X[:, 0] > length - 1e-6
        return np.repeat(((X[:, 0] < 1e-6) | end)[:, None], 3, 1)

    return buckling(xs, ys, zs, solid, fixed, strain or (lambda z: np.full_like(z, 1 / E)), half=True)


critical = lambda *a, **k: float(beam(*a, **k)[0][0])
euler = (
    lambda length, t: np.pi**2 * E * t * t / (3 * length**2)
)  # both ends fixed, Lec 8-3 Eq. 8-31 with factor 4
even = lambda length, step: [length * i / round(length / step) for i in range(1, round(length / step))]
DESIGNS = {
    'Poly1 alone': lambda L: critical(L, films=1),
    'Two films, 1 lock in the middle': lambda L: critical(L, locks=[L / 2]),
    'Two films, 2 locks at 1/4 and 3/4': lambda L: critical(L, locks=[L / 4, 3 * L / 4]),
    'Two films, a lock every 50 µm': lambda L: critical(L, locks=even(L, 50)),
    'Two films, one long lock': lambda L: critical(L, line=True),
    'Poly1 alone, one flexible end': lambda L: critical(L, films=1, flexible=True),
    'One long lock and one flexible end': lambda L: critical(L, line=True, flexible=True),
}


def longest(design, stress=ROOM):
    """Longest beam that does not buckle at this film stress."""
    f, power = DESIGNS[design], 3 if 'flexible' in design else 2
    a = 1000.0 if power == 3 else 400.0
    fa = np.log(f(a) / stress)
    b = a * np.exp(fa / power)
    while abs(b / a - 1) > 0.004:
        fb = np.log(f(b) / stress)
        a, b, fa = b, b * np.exp(-fb * np.log(b / a) / (fb - fa)), fb
    return float(b)


def section(groove=False):
    """Area and moment of inertia of the beam with the long lock, from the thickness at every position y.
    groove: the film grows 1.5 um on every surface, so the top of Poly2 is lower above the lock."""
    y = np.linspace(-W1 / 2, W1 / 2, 8001)
    dip = GAP + np.sqrt(T2**2 - np.clip(LINE / 2 - abs(y), 0, None) ** 2)
    top = T1 + (np.maximum(T2, dip) if groove else GAP + T2)
    m = [
        np.trapezoid(
            (
                T1**k
                + np.where(abs(y) < LINE / 2, (T1 + GAP) ** k - T1**k, 0)
                + np.where(abs(y) < W2 / 2, top**k - (T1 + GAP) ** k, 0)
            )
            / k,
            y,
        )
        for k in (1, 2, 3)
    ]
    return m[0], m[2] - m[1] ** 2 / m[0]


if __name__ == '__main__':
    print(
        'check, Poly1 alone, 400 um: model',
        round(critical(400, films=1), 2),
        ' formula',
        round(euler(400, T1), 2),
    )
    stack = euler(400, T1 + T2)
    print(
        f'without a lock: {critical(400):.1f} MPa; films directly on each other: {stack:.1f} MPa, {400 * np.sqrt(stack / ROOM):.0f} um'
    )
    (a, i), (b, j) = section(), section(groove=True)
    print(
        f'long lock: {i / (W1 * T1**3 / 12):.1f} times stiffer than Poly1; the groove costs {100 * (1 - j / b / i * a):.0f} % of the stress'
    )
    with ThreadPoolExecutor() as pool:
        limit, length = pool.map(lambda n: DESIGNS[n](400.0), DESIGNS), pool.map(longest, DESIGNS)
        for name, q, l in zip(DESIGNS, limit, length):
            print(f'{name:36s} 400 um buckles at {q:6.1f} MPa; longest beam at {ROOM:.0f} MPa: {l:5.0f} um')
    film = lambda z: np.full_like(z, ROOM / E)
    curl = (
        lambda z: np.where(z > T1 + GAP / 2, z - T1 - GAP - T2 / 2, z - T1 / 2) / 21000
    )  # radius of Poly1 21 mm, E15 p. 3
    diff = lambda z: np.where(z > T1, 10 / E, 0)  # 10 MPa between the films
    for name, k in (('Poly1 alone', dict(films=1)), ('One long lock', dict(line=True))):
        f, X, _, u, s, cell = beam(400, flexible=True, strain=film, **k)
        tip = u[(abs(X[:, 0] - 400) < 1e-6) & (X[:, 1] < W1 / 2), 0].mean()
        print(
            f'{name}, flexible end: {ROOM:.0f} MPa fall to {-s[cell[:, 0] == 30][..., 0].mean():.2f} MPa; the end moves {tip:.3f} um'
        )
        bow = lambda l, e: float(abs(beam(l, flexible=True, strain=e, **k)[3][:, 2]).max())
        print(
            f'   bow of a beam of 400 and 1000 um: stress gradient {bow(400, curl):.2f} and {bow(1000, curl):.2f} um',
            end='',
        )
        print(
            ''
            if 'films' in k
            else f'; 10 MPa between the films {bow(400, diff):.2f} and {bow(1000, diff):.2f} um'
        )
    bend = lambda w, h: 12 * E * h * w**3 / 12 * 10 / 240**3
    print(
        f'bending the pusher tether by 10 um: Poly1 {bend(2.5, T1):.2f} uN, both films stacked {bend(3.5, T1 + T2):.1f} uN'
    )
