"""How far can the stroke and the temperature of the thermal actuator be trusted?
Compares the beam model with two published measurements, repeats the design with other factors and estimates the arm temperature.
Run: python stroke_calibration.py    (needs numpy).  E numbers: docs/references.md.  SI units inside."""

import math
import numpy as np

E, AL, KP, KV, KN, KO = 150e9, 2.7e-6, 30.0, 0.026, 2.25, 1.4  # E17 Table 1, p. 66
RHO, XI, H, TV, TN = 1.1e-5, 1.3e-3, 2e-6, 2e-6, 0.6e-6  # E17 p. 69; film thicknesses E2 Table 2.8, p. 34
OURS = dict(L=240e-6, Lc=200e-6, wh=2.5e-6, wc=16e-6, g=2e-6)  # E16 Fig. 1, p. 174
E17 = dict(
    L=240e-6, Lc=180e-6, wc=12e-6, g=2.5e-6
)  # actuators of E17 Fig. 8, p. 69; they stand on 1 um more oxide
FIG8 = {
    3: (
        [1.7, 2.2, 2.7, 3.1, 3.5, 3.9, 4.2, 4.5, 4.7, 4.9],
        [1.5, 2.0, 3.5, 4.5, 6.0, 8.0, 9.8, 12.0, 13.5, 15.5],
    ),
    4: ([2.1, 2.8, 3.4, 4.0, 4.5, 4.9], [1.0, 2.0, 3.0, 4.5, 6.0, 7.8]),
}  # hot-arm width [um]: current [mA], deflection [um], read from the printed figure


def temps(
    I, L, Lc, wh, wc, g, tox=0.0, n=400
):  # temperature rise along the folded arm, check C4 of check_numbers.py; 400 points as in matlab/arm_temperature.m (3200 points: stroke +0.6 %)
    s = np.linspace(0, 2 * L + g, n)
    d = s[1]
    w = np.where((s > L) & (s <= L + g + Lc), wc, wh)
    RT = TV / KV + TN / KN + tox / KO
    S = H / w * (2 * TV / H + 1) + 1
    r = RHO / (w * H)
    k = KP * H * (w[:-1] + w[1:]) / 2 / d**2
    A = np.zeros((n, n))
    b = np.zeros(n)
    A[0, 0] = A[-1, -1] = 1
    i = np.arange(1, n - 1)
    A[i, i - 1] = k[:-1]
    A[i, i + 1] = k[1:]
    A[i, i] = -k[:-1] - k[1:] - S[i] * w[i] / RT + I * I * XI * r[i]
    b[i] = -I * I * r[i]
    T = np.linalg.solve(A, b)
    hot, fl = s <= L, s > L + g + Lc
    return dict(
        hot=T[hot].mean(),
        cold=T[~hot & ~fl].mean(),
        flex=T[fl].mean(),
        peak=T.max(),
        V=I * np.sum(r * (1 + XI * T)) * d,
        R0=np.sum(r) * d,
    )


def stroke(t, L, Lc, wh, wc, g, factor=1.0, array=False, lever='centre lines', rigid=1.0, push=False):
    """Tip movement [m] of the frame of beams. array: with the 30 x 2 um link to the moving bar.
    lever 'gap' and rigid = 1e4: the two simplifications of the closed formula in E17 (arms one gap apart, no compression).
    push: also return the force that compresses the hot arm [N]."""
    x1, x2, x3 = (wh / 2, wh + g + wh / 2, wh + g + wc / 2) if lever == 'centre lines' else (0.0, g, g)
    N, EL = [], []

    def node(x, y):
        N.append((x, y))
        return len(N) - 1

    def beam(a, b, w, dT, m):
        p = a
        for j in range(1, m + 1):
            q = b if j == m else node(*(np.add(N[a], np.subtract(N[b], N[a]) * j / m)))
            EL.append((p, q, w, dT * factor))
            p = q

    ha, fa, ht, cc, ce = node(x1, L), node(x2, L), node(x1, 0), node(x3, 0), node(x3, Lc)
    beam(ha, ht, wh, t['hot'], 24)
    beam(ht, cc, max(wc, 16e-6), t['cold'], 2)
    beam(cc, ce, wc, t['cold'], 8)
    fe = ce
    if lever == 'centre lines':
        fe = node(x2, Lc)
        beam(ce, fe, wc, t['flex'], 1)
    beam(fe, fa, wh, t['flex'], 8)
    fixed, out = [3 * k + j for k in (ha, fa) for j in range(3)], cc
    if array:
        a = node(2e-6, -8e-6)
        beam(ht, a, 4e-6, 0, 2)
        out = node(34e-6, -8e-6)
        beam(a, out, 2e-6, 0, 8)
        fixed += [3 * out + 1, 3 * out + 2]
    n = len(N)
    K = np.zeros((3 * n, 3 * n))
    f = np.zeros(3 * n)
    for p, q, w, dT in EL:
        v = np.subtract(N[q], N[p])
        l = np.hypot(*v)
        c, s = v / l
        A, J = w * H, H * w**3 / 12
        k1, k2, k3, k4 = rigid * E * A / l, 12 * E * J / l**3, 6 * E * J / l**2, 4 * E * J / l
        k = np.array(
            [
                [k1, 0, 0, -k1, 0, 0],
                [0, k2, k3, 0, -k2, k3],
                [0, k3, k4, 0, -k3, k4 / 2],
                [-k1, 0, 0, k1, 0, 0],
                [0, -k2, -k3, 0, k2, -k3],
                [0, k3, k4 / 2, 0, -k3, k4],
            ]
        )
        R = np.zeros((6, 6))
        R[:3, :3] = R[3:, 3:] = [[c, s, 0], [-s, c, 0], [0, 0, 1]]
        ix = [3 * p, 3 * p + 1, 3 * p + 2, 3 * q, 3 * q + 1, 3 * q + 2]
        K[np.ix_(ix, ix)] += R.T @ k @ R
        f[ix] += R.T @ (rigid * E * A * AL * dT * np.array([-1, 0, 0, 1, 0, 0]))
    fr = [i for i in range(3 * n) if i not in fixed]
    u = np.zeros(3 * n)
    u[fr] = np.linalg.solve(K[np.ix_(fr, fr)], f[fr])
    if not push:
        return u[3 * out]
    p, q, w, dT = EL[0]
    l = N[p][1] - N[q][1]
    return u[3 * out], E * w * H * (AL * dT - (u[3 * p + 1] - u[3 * q + 1]) / l)


def current_for(goal, factor):
    lo, hi = 2e-3, 4.5e-3
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if stroke(temps(m, **OURS), factor=factor, array=True, **OURS) < goal else (lo, m)
    return m


if __name__ == '__main__':
    um = 1e6
    t = temps(3.5e-3, **OURS)
    d = stroke(t, **OURS)
    print('1. FACTOR BETWEEN MEASURED AND CALCULATED STROKE')
    print(
        f'  E16, p. 174, 3.5 mA: calculated {d*um:.2f} um, measured 16 um, factor {16e-6/d:.2f}; voltage {t["V"]:.2f} V, measured 3 V'
    )
    for w, (I, m) in FIG8.items():
        geo = dict(E17, wh=w * 1e-6)
        c = np.array([stroke(temps(i * 1e-3, tox=1e-6, **geo), **geo) * um for i in I])
        print(
            f'  E17 Fig. 8, hot arm {w} um: factor {c@np.array(m)/(c@c):.2f} (least squares over {len(I)} points)'
        )
    print('  why the closed formula of E17 gives 14 um for the E16 actuator:')
    for lev, rig, txt in (
        ('gap', 1e4, 'arms one gap apart, no compression (as in E17)'),
        ('gap', 1, 'arms one gap apart, real compression'),
        ('centre lines', 1, 'real distance and real compression'),
    ):
        print(f'    {txt:48s} {stroke(t, lever=lev, rigid=rig, **OURS)*um:5.2f} um')
    print('2. THE DESIGN WITH OTHER FACTORS (moving bar of the array)')
    for k in (3.63, 3.0, 2.65):
        a = stroke(temps(3.17e-3, **OURS), factor=k, array=True, **OURS)
        i = current_for(10e-6, k)
        q = temps(i, **OURS)
        lo, hi = [temps(current_for(x, k), **OURS)['V'] for x in (6.5e-6, 10.5e-6)]
        print(
            f'  factor {k:.2f}: {a*um:.1f} um at 3.17 mA; 10 um needs {i*1e3:.2f} mA, {q["V"]:.2f} V, {q["V"]*i*1e3:.1f} mW, peak {q["peak"]+20:.0f} C; correct steps from {lo:.2f} to {hi:.2f} V'
        )
    print('3. HOW HOT IS THE HOT ARM AT 3.17 mA?')
    q = temps(3.17e-3, **OURS)
    print(f'  model: mean {q["hot"]+20:.0f} C, highest {q["peak"]+20:.0f} C')
    print(f'  cold resistance: model {q["R0"]:.0f} ohm, measured 645 ohm (E16 p. 175)')
    r = []
    for V, I in ((3.0, 3.5e-3), (2.7, 3.3e-3)):  # E16 pp. 174-176: single actuator; gripper
        x = temps(I, **OURS)
        a, b = V / I / 645, x['V'] / I / x['R0']
        r.append((a - 1) / (b - 1))
        print(
            f'  hot/cold resistance at {I*1e3:.1f} mA: measured {a:.2f}, model {b:.2f}; the real rise is {r[-1]:.2f} times the calculated rise'
        )
    print(f'  so the hottest point is at most about {20+max(r)*q["peak"]:.0f} C')
    al = (
        lambda T: (3.725 * (1 - math.exp(-5.88e-3 * (T - 124))) + 5.548e-4 * T) * 1e-6
    )  # expansion of silicon, T in K, standard formula, not in the course files

    def need(strain):
        x, T = 0.0, 293.0
        while x < strain:
            x += al(T) * 0.1
            T += 0.1
        return T - 273

    print(
        f'  if heat alone explained the factor 3.63: mean {need(AL*3.63*q["hot"]):.0f} C, highest {need(AL*3.63*q["peak"]):.0f} C. This does not fit the measured voltage.'
    )
    print('4. IS THE FACTOR AN EXPLANATION, AND IS 10 um REALISTIC?')
    load = 4 * math.pi**2 * E * OURS['wh'] * H**3 / 12 / OURS['L'] ** 2
    for k in (1.0, 3.63):
        _, n = stroke(temps(3.17e-3, **OURS), factor=k, array=True, push=True, **OURS)
        print(
            f'  factor {k:.2f}: the hot arm is pushed with {n*um:.0f} uN; a clamped arm buckles upward at {load*um:.0f} uN'
        )
    cyc = 200 * 60 / 375
    print(
        f'  motor of E16, p. 176: 200 cycles/s and 375 rpm mean {cyc:.0f} cycles per turn, so {64/cyc:.0f} of 64 teeth or {math.pi*200/cyc:.1f} um of rim travel per cycle'
    )
