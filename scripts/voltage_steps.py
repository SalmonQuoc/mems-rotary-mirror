"""Voltage of one actuator: resistance and temperature of its three parts, and voltage and temperature against stroke.
Plain Python, no packages. Usage: python voltage_steps.py"""

um = 1e-6


def arm(I, rho=1.1e-5, n=4001):
    L, Lc, g, wh, wc, h = 240 * um, 200 * um, 2 * um, 2.5 * um, 16 * um, 2 * um
    kp, xi, RT = 30.0, 1.3e-3, 2 * um / 0.026 + 0.6 * um / 2.25
    d = (2 * L + g) / (n - 1)
    w = [wc if L < i * d <= L + g + Lc else wh for i in range(n)]
    lo, di, up, rh = [0] * n, [1.0] * n, [0] * n, [0.0] * n
    for i in range(1, n - 1):
        a, b = kp * h * (w[i] + w[i - 1]) / 2 / d**2, kp * h * (w[i] + w[i + 1]) / 2 / d**2
        G = ((h / w[i]) * (2 * 2 * um / h + 1) + 1) * w[i] / RT
        q = I * I * rho / (w[i] * h)
        lo[i], up[i], di[i], rh[i] = a, b, -(a + b + G) + q * xi, -q
    for i in range(1, n):
        m = lo[i] / di[i - 1]
        di[i] -= m * up[i - 1]
        rh[i] -= m * rh[i - 1]
    T = [0.0] * n
    for i in range(n - 2, 0, -1):
        T[i] = (rh[i] - up[i] * T[i + 1]) / di[i]
    seg = [[], [], []]
    for i in range(n):
        s = i * d
        seg[0 if s <= L else 1 if s <= L + g + Lc else 2].append(T[i])
    m = [sum(x) / len(x) for x in seg]
    ln = [240, 202, 40]
    W = [2.5, 16, 2.5]
    R0 = [rho / (2 * um) * a / b for a, b in zip(ln, W)]
    R = [r * (1 + xi * t) for r, t in zip(R0, m)]
    e = 240 * m[0] - 200 * m[1] - 40 * m[2]
    return m, R0, R, [I * r for r in R], max(T) + 20, e


r = arm(3.17e-3)
print('one actuator at 3.17 mA; parts: hot arm, cold arm with tip, flexure')
for name, unit, x in (
    ('mean temperature rise', 'K', r[0]),
    ('resistance at 20 C', 'ohm', r[1]),
    ('resistance when hot', 'ohm', r[2]),
    ('voltage', 'V', r[3]),
):
    print(
        f'  {name} [{unit}]:', ', '.join(f'{v:.3g}' for v in x), '' if unit == 'K' else f'| sum {sum(x):.4g}'
    )
print(f'  power {sum(r[3])*3.17:.2f} mW, hottest point {r[4]:.0f} C')
e0 = r[5]


def at(I):
    r = arm(I, n=1001)
    return r[5] / e0 * 10, sum(r[3]), r[4]


print('current [mA] | stroke [um] | voltage [V] | hottest point [C]')
for I in (2.2, 2.4, 2.5, 2.6, 2.7, 2.8, 3.0, 3.17, 3.2, 3.25, 3.3, 3.5):
    print(f'  {I:.2f} | ' + ' | '.join(f'{x:.2f}' for x in at(I * 1e-3)))
print('current, voltage and temperature for a given stroke')
for S in (6.5, 8, 10, 10.5):
    a, b = 2e-3, 4e-3
    for _ in range(40):
        c = (a + b) / 2
        if at(c)[0] < S:
            a = c
        else:
            b = c
    print(f'  {S} um: {a*1e3:.2f} mA, {at(a)[1]:.2f} V, {at(a)[2]:.0f} C')
