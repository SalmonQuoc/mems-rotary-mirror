"""Optimised stepping rotary mirror in MUMPs: actuator comparison, tooth-pitch and mirror scans, final numbers.
Run: python design_numbers.py    (needs numpy)
Sources: Lec 8-x, E1..E19 as listed in docs/references.md. Lengths in um unless SI is stated."""

import math
import numpy as np

deg = math.degrees
OX1, OX2, DIM, T1, T2 = 2.0, 0.75, 0.75, 2.0, 1.5  # E2 Table 2.1, p. 34
RHO, E_LEC = 2300, 140e9  # Lec 8-3 p. 7

# ---------- final design values ----------
NT, PITCH, TH = 180, 8.0, 4.0
R = NT * PITCH / (2 * math.pi)
R_DIM, R_FL, R_HOLE, R_POST = R - 14, 48, 15, 12
YH, CHORD = 66, 54  # hinge line, straight edge of the wheel
MW, MH, H_TAB, SLOT, PIN = 120, 220, 200, 2.5, 2.0
B_BASE = 170  # distance between the two pin ends of one brace
L, LC, WH, WC, GAP = 240, 200, 2.5, 16, 2  # thermal actuator, E16 Fig. 1
N_DRIVE, N_PUSH, N_BRAKE = 10, 3, 1  # E16 Fig. 4
STROKE, FREQ, PHASES = 10.0, 150, 6
L_TD, L_TP, W_T = 250, 240, 2.5  # tethers: drive side, pusher side, width


# ---------- thermal actuator: Huang & Lee model (E17), solved by finite differences ----------
def flex(L, Lf, Lc, g, wh, wc, h, E):  # E17 Eq. (22)
    a, c = E * h * wh**3 / 12, E * h * wc**3 / 12
    f11 = (L**3 + Lf**3) / (3 * a) + (3 * L * L * g + L**3 - Lf**3) / (3 * c)
    f12 = -(Lf**2 * g) / (2 * a) - (g * g * L + L * L * g - Lf**2 * g) / (2 * c)
    f13 = -(L * L + Lf**2) / (2 * a) - (L * L + 2 * L * g - Lf**2) / (2 * c)
    f22 = (g**3 + 3 * Lc * g * g) / (3 * c) + Lf * g * g / a
    f23 = (g * g + 2 * g * Lc) / (2 * c) + g * Lf / a
    f33 = (L + Lf) / a + (Lc + g) / c
    return np.array([[f11, f12, f13], [f12, f22, f23], [f13, f23, f33]])


def thermal(
    I, L=L * 1e-6, Lc=LC * 1e-6, wh=WH * 1e-6, wc=WC * 1e-6, g=GAP * 1e-6, h=2e-6, rho0=1.1e-5, xi=1.3e-3
):
    E, al, kp, kv, kn, tv, tn, Ts = (
        150e9,
        2.7e-6,
        30.0,
        0.026,
        2.25,
        2e-6,
        0.6e-6,
        20.0,
    )  # E17 Table 1, p. 66; rho0 and xi: E17 p. 69
    Lf, n = L - Lc, 600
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
    V = float(np.sum(I / (w * h) * rho0 * (1 + xi * T)) * d)
    hot, fl = s <= L, s > L + g + Lc
    cold = ~hot & ~fl
    X = np.linalg.solve(
        flex(L, Lf, Lc, g, wh, wc, h, E),
        [0, al * (L * T[hot].mean() - Lc * T[cold].mean() - Lf * T[fl].mean()), 0],
    )
    return dict(
        V=V,
        P=V * I,
        T=float(T.max()) + Ts,
        d=float(L**2 / (6 * E * h * wh**3 / 12) * (X[0] * L - 3 * X[2])) * 1e6,
    )


def current_for(defl, **k):
    lo, hi = 1e-4, 4.5e-3 if k.get('rho0', 0) < 1.5e-5 else 3.3e-3
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if thermal(m, **k)['d'] < defl else (lo, m)
    return m


def tau(w, h=2e-6, tv=2e-6):  # heat capacity / conduction through the 2 um air gap
    S = h / w * (2 * tv / h + 1) + 1
    return RHO * 714 * h * (tv / 0.026 + 0.6e-6 / 2.25) / S  # 714 J/kg K: Lec 9-1 p. 3


# ---------- tilt ----------
def tilt(p=PITCH, H=H_TAB, B=B_BASE):
    r = NT * p / (2 * math.pi)
    rock = deg((OX1 - DIM + OX2) / (r - 14 + R_FL))
    hinge, slot, axial = deg(0.75 / H), deg((SLOT - T1) / 2 / H), deg(0.75 / H)
    lean = deg(1.5 / B)  # brace leaning in its own plane, hinges at opposite limits
    rss = math.sqrt(rock**2 + hinge**2 + slot**2 + axial**2 / 2 + lean**2 / 2)  # two independent braces
    return rock, hinge, slot, axial, lean, rock + hinge + slot + axial + lean, rss


if __name__ == '__main__':
    print('1. MODEL CHECK, thermal actuator')
    a = thermal(3.5e-3)
    print(
        f"  E16 geometry, 3.5 mA: V={a['V']:.2f} (measured 3), d={a['d']:.1f} um (measured 16), P={a['P']*1e3:.1f} mW, T={a['T']:.0f} C"
    )
    a = thermal(4e-3, Lc=180e-6, wh=3e-6, wc=12e-6, g=2.5e-6)
    print(f"  E17 geometry, 4.0 mA: d={a['d']:.1f} um (read from E17 Fig. 8: about 8-9)")
    print('2. ACTUATOR COMPARISON at 10 um stroke')
    n, b, h, l, V, y, y0, g = 104, 2e-6, 2e-6, 250e-6, 100, 10e-6, 20e-6, 3e-6
    In = h * b**3 / 12
    k = 2 * E_LEC * h * b**3 / l**3
    F = 0.7 * n * 8.85e-12 * h / g * V**2
    kx = 1 / (l / (2 * E_LEC * b * h) + 3 * l * y**2 / (200 * E_LEC * In))
    ke = 2 * n * 8.85e-12 * h * (y + y0) / g**3 * V**2
    print(
        f'  comb, 208 gaps, 100 V: free force {1e6*(F-k*y):.2f} uN; side stiffness {kx:.0f} vs electrostatic {ke:.0f} N/m (stable)'
    )
    print(f'  thermal array, {N_DRIVE} actuators x 1.6 uN (E16 p. 176) = {N_DRIVE*1.6:.0f} uN')
    print('3. TOOTH PITCH SCAN (180 teeth): stroke margin = 12/(p+2); line margin = (p/2)/3')
    for p in (6, 7, 8, 9, 10, 12):
        m = 12 / (p + 2), p / 6
        r = NT * p / 2 / math.pi
        print(
            f'  p={p:2d}: wheel dia={2*r:.0f}, stroke margin={m[0]:.2f}, line margin={m[1]:.2f}, smaller={min(m):.2f}, rim curl at 21 mm={r*r/42e3:.2f} um, rss tilt={tilt(p)[-1]:.2f}'
        )
    print('4. MIRROR TAB HEIGHT SCAN: rss / worst')
    for H in (94, 120, 150, 200, 240, 280):
        print(f'  H={H}: {tilt(H=H)[-1]:.2f} / {tilt(H=H)[-2]:.2f}')
    print(
        '   terms at final design: rocking %.2f hinge %.2f slot %.2f axial %.2f lean %.2f | worst %.2f rss %.2f'
        % tilt()
    )
    print('   earlier narrow brace (24 um base): lean = %.1f deg' % deg(1.5 / 24))
    print('5. OPERATING POINT')
    D_FREE = thermal(3.17e-3)['d']  # 3.17 mA moves the unloaded bar 10 um; see matlab/sim3_motion.m
    for r0 in (1.1e-5, 2e-5):
        i = current_for(D_FREE, rho0=r0)
        a = thermal(i, rho0=r0)
        print(
            f"  10 um stroke, resistivity {r0*100:.1e} ohm cm: I={i*1e3:.2f} mA, V={a['V']:.2f}, P={a['P']*1e3:.1f} mW each, {a['P']*1e3*(N_DRIVE+N_PUSH+N_BRAKE):.0f} mW if all on, T={a['T']:.0f} C, array current {i*1e3*N_DRIVE:.0f} mA"
        )
    th, tc = tau(WH * 1e-6), tau(WC * 1e-6)
    print(
        f'  time constants: hot {th*1e3:.2f}, cold {tc*1e3:.2f} ms; phase={1e3/FREQ/PHASES:.2f} ms; limit at 5 tau per phase={1/(PHASES*5*tc):.0f} Hz; 90 steps={90/FREQ:.2f} s'
    )
    mu, r_h = 2.8, R_HOLE
    m = math.pi * (R * 1e-6) ** 2 * T1 * 1e-6 * RHO + MW * MH * 1e-12 * T1 * 1e-6 * RHO
    It = 2e-6 * (W_T * 1e-6) ** 3 / 12
    kt = lambda l: 12 * E_LEC * It / (l * 1e-6) ** 3
    fp, fd = kt(L_TP) * STROKE, kt(L_TD) * 8  # uN, bending each tether sideways
    print(
        f'  tethers: pusher tether costs the drive {fp:.1f} uN of {N_DRIVE*1.6:.0f}; drive tether costs the pusher {fd:.1f} uN of {N_PUSH*1.6:.1f}; drive tether buckles sideways at {math.pi**2*E_LEC*It/(L_TD*1e-6)**2*1e6:.0f} uN'
    )
    free = (N_DRIVE * 1.6 - fp) * (1 - mu * r_h / R) - mu * m * 9.81 * 1e6
    print(
        f'  force after hub friction at mu={mu}: {free:.1f} uN; no friction coating: hub self-locks only above mu={R/r_h:.1f}'
    )
    print(f'  8 um move: {1e6*math.sqrt(2*8e-6*m/(free*1e-6)):.0f} us (whole mass at rim, upper bound)')
    ov = OX1 - DIM
    print(f'  tooth overlap: Poly1 only {2-ov+.5:.2f} um; stacked Poly1+Poly2 {3.5-ov+.5:.2f} um')
    s = deg(math.asin(CHORD / R))
    print(
        f'  straight edge allows {180+2*s:.0f} deg of teeth; 100 teeth = 200 deg drawn; needed 180 + 2 x 9 (outer pawl edge) = 198'
    )
    print('6. FURTHER NUMBERS')
    P1, cnt = thermal(3.17e-3)['P'], (3 * N_DRIVE + 2 * N_PUSH + 2 * N_BRAKE) / 6
    e = P1 * cnt / FREQ
    print(
        f'  mean power {P1*cnt*1e3:.0f} mW, {e*1e3:.2f} mJ per step, {e*90*1e3:.0f} mJ for 180 deg; peak {P1*13*1e3:.0f} mW; before (3.5 mA, drive 4, pusher 3, brake 3 phases) {10.5*(4*10+3*3+3)/6:.0f} mW'
    )
    C = 208 * 8.85e-12 * 2e-6 * 10e-6 / 3e-6
    print(
        f'  comb: C V^2 per stroke {C*1e4*1e9:.2f} nJ; work per energy: comb {1.43e-6*1e-5/(C*1e4):.2f}, thermal {16e-6*8e-6/e:.1e}'
    )
    b = 4.8e-6
    print(
        f'  one tooth, 44 uN at the tip, base {b*1e6:.1f} um, 3.5 um thick: {6*44e-6*4e-6/(3.5e-6*b**2)/1e6:.0f} MPa'
    )
    for n in (2, 3, 5, 7):
        h = (n - 1) / 2 * PITCH
        print(
            f'  pawl with {n} teeth: outer tooth moves {h*math.radians(2):.2f} um up or down during a 2 deg step (tooth height {TH:.0f})'
        )
    print(
        f'  chip warms by about P/(2 k D) = {P1*cnt/(2*148*1e-3):.2f} K at 1 mm source size (k = 148 W/m K, standard constant)'
    )
    print(f'  shock: weight of wheel and mirror {m*9.81*1e6:.4f} uN')
    for N in (3.6e6, 1.6e7):
        print(
            f'  {N:.1e} steps = {N/90:.0f} turns of 180 deg = {N/150/3600:.0f} h without a break = {N/1000/365:.0f} years at 1000 steps a day'
        )
    print('  how sure the stroke and the temperature are: run stroke_calibration.py')
