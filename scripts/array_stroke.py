"""Stroke and force of one thermal actuator inside the array: 2D beam model of the actuator joined to the moving bar by a 30 x 2 um flexure.
Calibrated to E16 p. 174 (16 um free stroke at 3.5 mA). Lengths in um in the geometry. Run: python array_stroke.py    (needs numpy)
"""

import numpy as np

E, al, h = 150e9, 2.7e-6, 2e-6  # E17 Table 1; Poly1 thickness


def temps(I, rho0=1.1e-5):
    L, Lc, wh, wc, g = 240e-6, 200e-6, 2.5e-6, 16e-6, 2e-6
    kp, kv, kn, tv, tn, xi = 30.0, 0.026, 2.25, 2e-6, 0.6e-6, 1.3e-3
    n = 600
    s = np.linspace(0, 2 * L + g, n)
    d = s[1] - s[0]
    w = np.where((s > L) & (s <= L + g + Lc), wc, wh)
    RT, S, J = tv / kv + tn / kn, h / w * (2 * tv / h + 1) + 1, I / (w * h)
    A = np.zeros((n, n))
    b = np.zeros(n)
    A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        ap, am = kp * (w[i] + w[i + 1]) / 2 / d**2, kp * (w[i] + w[i - 1]) / 2 / d**2
        A[i, i - 1], A[i, i + 1] = am, ap
        A[i, i] = -(ap + am) - S[i] * w[i] / h / RT + J[i] ** 2 * rho0 * xi * w[i]
        b[i] = -J[i] ** 2 * rho0 * w[i]
    T = np.linalg.solve(A, b)
    hot, fl = s <= L, s > L + g + Lc
    return T[hot].mean(), T[~hot & ~fl].mean(), T[fl].mean(), T.max() + 20


CAL = [1.0]  # thermal expansion scaled to the measured free stroke


def solve(I, a, wf, mode='yoke', F=0.0):
    th, tc, tf, Tm = [x * CAL[0] for x in temps(I)]
    N, EL = [], []

    def node(x, y):
        N.append((x * 1e-6, y * 1e-6))
        return len(N) - 1

    def beam(p, q, w, dT, n=8):
        x0, y0 = N[p]
        x1, y1 = N[q]
        prev = p
        for i in range(1, n + 1):
            nd = q if i == n else node((x0 + (x1 - x0) * i / n) * 1e6, (y0 + (y1 - y0) * i / n) * 1e6)
            EL.append((prev, nd, w * 1e-6, dT))
            prev = nd

    # u = y axis (tip at y=0, anchors at y=240); v = x axis
    ha, fa = node(1.25, 240), node(5.75, 240)
    ht, cc = node(1.25, 0), node(12.5, 0)
    ce = node(12.5, 200)
    fe = node(5.75, 200)
    beam(ha, ht, 2.5, th, 16)
    beam(ht, cc, 4, tc, 2)
    beam(cc, ce, 16, tc, 8)
    beam(ce, fe, 16, tf, 1)
    beam(fe, fa, 2.5, tf, 8)
    if mode != 'free':
        s1 = node(2, -8)
        beam(ht, s1, 4, 0, 2)
        e = node(4 + a, -8)
        beam(s1, e, wf, 0, 8)
    n = len(N)
    K = np.zeros((3 * n, 3 * n))
    f = np.zeros(3 * n)
    for p, q, w, dT in EL:
        x0, y0 = N[p]
        x1, y1 = N[q]
        l = np.hypot(x1 - x0, y1 - y0)
        c, s = (x1 - x0) / l, (y1 - y0) / l
        A = w * h
        I_ = h * w**3 / 12
        k1, k2, k3, k4, k5 = E * A / l, 12 * E * I_ / l**3, 6 * E * I_ / l**2, 4 * E * I_ / l, 2 * E * I_ / l
        k = np.array(
            [
                [k1, 0, 0, -k1, 0, 0],
                [0, k2, k3, 0, -k2, k3],
                [0, k3, k4, 0, -k3, k5],
                [-k1, 0, 0, k1, 0, 0],
                [0, -k2, -k3, 0, k2, -k3],
                [0, k3, k5, 0, -k3, k4],
            ]
        )
        R = np.array(
            [
                [c, s, 0, 0, 0, 0],
                [-s, c, 0, 0, 0, 0],
                [0, 0, 1, 0, 0, 0],
                [0, 0, 0, c, s, 0],
                [0, 0, 0, -s, c, 0],
                [0, 0, 0, 0, 0, 1],
            ]
        )
        ix = [3 * p, 3 * p + 1, 3 * p + 2, 3 * q, 3 * q + 1, 3 * q + 2]
        K[np.ix_(ix, ix)] += R.T @ k @ R
        ft = E * A * al * dT
        f[ix] += R.T @ np.array([-ft, 0, 0, ft, 0, 0])
    fix = [3 * ha, 3 * ha + 1, 3 * ha + 2, 3 * fa, 3 * fa + 1, 3 * fa + 2]
    out = cc
    if mode != 'free':
        fix += [3 * e + 1, 3 * e + 2]
        out = e
    f[3 * out] -= F
    fr = [i for i in range(3 * n) if i not in fix]
    u = np.zeros(3 * n)
    u[fr] = np.linalg.solve(K[np.ix_(fr, fr)], f[fr])
    return u[3 * out] * 1e6, Tm


if __name__ == '__main__':
    d, _ = solve(3.5e-3, 0, 0, 'free')
    d1, _ = solve(3.5e-3, 0, 0, 'free', F=1e-6)
    CAL[0] = 16 / d
    print(f'uncalibrated free stroke {d:.1f} um; expansion scaled by {CAL[0]:.1f} to give the measured 16 um')
    print(f'free tip stiffness {1/(d-d1):.2f} uN/um; measured about 4.4 uN/(16-8) um = 0.55 (E16 p. 174)')
    for I in (3.07e-3, 3.5e-3):
        d0, _ = solve(I, 30, 2)
        d1, _ = solve(I, 30, 2, F=1e-6)
        k = 1 / (d0 - d1)
        print(
            f'{I*1e3:.2f} mA in the array: unloaded stroke {d0:.1f} um; force per actuator {k*(d0-8):.1f} uN at 8 um, {k*(d0-10):.1f} uN at 10 um'
        )
