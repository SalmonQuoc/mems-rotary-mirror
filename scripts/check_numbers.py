"""Independent check of the main design numbers. Plain Python, no packages, does not use the other scripts.
Run: python check_numbers.py       Every line: number in the report | value found here | formula.
Labels C1 to C20 only number the checks. SI units inside, printed units in brackets."""

import math, random

um, pi, deg, E0 = 1e-6, math.pi, math.degrees, 8.85e-12
bad = 0


def show(c, name, unit, report, value, rule, tol=0.02):
    global bad
    ok = abs(value - report) <= max(tol * abs(report), 1e-9)
    bad += not ok
    print(
        f'{c:4s} {name:44s} [{unit:7s}] report {report:<9g} here {value:<9.4g} {"ok   " if ok else "CHECK"} {rule}'
    )


N, p, R = 180, 8 * um, 180 * 8 * um / (2 * pi)
show('C1', 'step angle', 'deg', 2, 360 / N, '360/N')
show('C2', 'wheel diameter', 'um', 458, 2 * R / um, 'N*p/pi')
show('C3', 'stroke margin at 8 um pitch', '-', 1.20, 12 / (8 + 2), '12/(p+2)')
show('C3', 'line margin at 8 um pitch', '-', 1.33, (8 / 2) / 3, '(p/2)/3')


# temperature along the folded actuator: k w h T'' - G T + I^2 rho (1 + xi T)/(w h) = 0, solved with the Thomas algorithm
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
    V = sum(I * rho * (1 + xi * T[i]) / (w[i] * h) * d for i in range(n))
    return V, V * I * 1e3, max(T) + 20


for I, V0, P0, T0 in ((3.5e-3, 3.01, 10.5, 335), (3.17e-3, 2.60, 8.3, 262)):
    V, P, T = arm(I)
    s = f'at {I*1e3:.2f} mA'
    show('C4', 'voltage ' + s, 'V', V0, V, 'heat equation')
    show('C4', 'power ' + s, 'mW', P0, P, 'V*I')
    show('C4', 'highest temperature ' + s, 'C', T0, T, 'heat equation')
V, P, T = arm(2.35e-3, 2e-5)
show('C4', 'voltage at 2.35 mA, 2.0e-3 ohm cm', 'V', 3.51, V, 'heat equation')
R0 = (
    1.1e-5 / (2 * um) * (280 / 2.5 + 202 / 16)
)  # cold resistance: 280 um long at 2.5 um width, 202 um at 16 um
f = (3 / 3.5e-3 / 645 - 1) / (arm(3.5e-3)[0] / 3.5e-3 / R0 - 1)
show('C4', 'real / calculated temperature rise', '-', 1.3, f, '(R/645-1) measured / (R/R0-1) model', 0.03)
show(
    'C4',
    'highest temperature from the resistance',
    'C',
    340,
    20 + f * (arm(3.17e-3)[2] - 20),
    '20+factor*rise',
)
show('C5', 'strain scale', '-', 3.63, 16 / 4.41, 'measured 16 / calculated 4.41')
show('C5', 'stroke at 3.17 mA with the factor 2.65', 'um', 7.3, 10 * 2.65 / 3.63, '10*2.65/3.63')
show(
    'C5',
    'load that buckles the hot arm upward',
    'uN',
    171,
    4 * pi**2 * 150e9 * 2.5 * um * (2 * um) ** 3 / 12 / (240 * um) ** 2 / um,
    '4 pi^2 E w h^3/(12 L^2)',
)
show(
    'C5',
    'rim travel per cycle, motor of E16',
    'um',
    19.6,
    pi * 200 / (200 * 60 / 375),
    'pi*200 um/(cycles per turn)',
)
show('C6', 'safety factor', '-', 5, 1560 / 306, 'strength/stress', 0.03)

J = 2 * um * (2.5 * um) ** 3 / 12
E = 140e9
Ft = 12 * E * J * 10 * um / (240 * um) ** 3
Fp = 12 * E * J * 8 * um / (250 * um) ** 3
show('C7', 'force to bend the pusher tether', 'uN', 3.16, Ft / um, '12 E J d/L^3')
show('C7', 'force to bend the drive tether', 'uN', 2.2, Fp / um, '12 E J d/L^3')
show(
    'C7', 'buckling load of the drive tether, sideways', 'uN', 58, pi**2 * E * J / (250 * um) ** 2 / um, 'pi^2 E J/L^2'
)
show(
    'C7',
    'buckling load of the drive tether, up',
    'uN',
    36.8,
    pi**2 * E * 2.5 * um * (2 * um) ** 3 / 12 / (250 * um) ** 2 / um,
    'pi^2 E w h^3/(12 L^2)',
)
m = 2300 * 2 * um * (pi * R**2 + 120 * 220 * um**2)
W = m * 9.81
show('C8', 'weight of wheel and mirror', 'uN', 0.0086, W / um, 'density*volume*g')
net = lambda n, mu: ((n * 1.6 * um - Ft) * (1 - mu * 15 * um / R) - mu * W) / um
show('C8', 'net force, 10 actuators, mu = 2.8', 'uN', 10.5, net(10, 2.8), '(n F1-Ft)(1-mu r/R)-mu W')
show('C8', 'net force, 10 actuators, mu = 4.9', 'uN', 8.7, net(10, 4.9), 'same')
show('C8', 'net force, 10 actuators, mu = 6.1', 'uN', 7.7, net(10, 6.1), 'same')
show('C8', 'net force, 3 actuators, mu = 2.8', 'uN', 1.3, net(3, 2.8), 'same', 0.05)
show('C8', 'friction that locks the hub', '-', 15.3, R / (15 * um), 'R/r')
k = 2 * E * 2 * um * (2 * um) ** 3 / (250 * um) ** 3
show(
    'C9',
    'comb drive force at 10 um, 100 V',
    'uN',
    1.43,
    (0.7 * 104 * E0 * 2 / 3 * 100**2 - k * 10 * um) / um,
    '0.7 n e h/g V^2-k y',
)

RT = 2 * um / 0.026 + 0.6 * um / 2.25
tau = lambda w: 2300 * 714 * 2 * um * RT / ((2 * um / w) * 3 + 1)
show('C10', 'time constant, cold arm', 'ms', 0.18, tau(16 * um) * 1e3, 'density c h RT/S', 0.03)
show('C10', 'time constant, hot arm', 'ms', 0.07, tau(2.5 * um) * 1e3, 'same', 0.07)
show('C10', 'length of one phase', 'ms', 1.11, 1e3 / 150 / 6, '1/(6 f)')
show('C10', 'highest step rate', '1/s', 181, 1 / (6 * 5 * tau(16 * um)), '1/(6*5 tau)')
show('C10', 'time for 180 deg', 's', 0.60, 90 / 150, '90/f')
P = arm(3.17e-3)[1]
show('C11', 'mean power while stepping', 'mW', 52, P * (3 * 10 + 2 * 3 + 2 * 1) / 6, 'P*(3*10+2*3+2*1)/6')
show('C11', 'highest power', 'mW', 107, 13 * P, '13 P')
show('C11', 'energy per step', 'mJ', 0.35, P * 38 / 6 / 150, 'mean/f')

t = [deg(2.0 / (R / um - 14 + 48)), deg(0.75 / 200), deg(0.25 / 200), deg(0.75 / 200), deg(1.5 / 170)]
for a, b, r in zip(
    ('wheel rocking', 'mirror hinge', 'tab in slot', 'brace sliding', 'brace leaning'),
    t,
    (0.44, 0.21, 0.07, 0.21, 0.51),
):
    show('C12', 'tilt: ' + a, 'deg', r, b, 'play/lever', 0.03)
show('C12', 'tilt: all together', 'deg', 1.44, sum(t), 'sum')
show(
    'C12',
    'tilt: expected',
    'deg',
    0.63,
    math.sqrt(t[0] ** 2 + t[1] ** 2 + t[2] ** 2 + (t[3] ** 2 + t[4] ** 2) / 2),
    'root sum of squares, two braces',
)
random.seed(7)
U = lambda: random.uniform(-1, 1)
n = 200000
s = sum(
    abs(t[0] * U() + t[1] * U() + t[2] * U() + t[3] * (U() + U()) / 2 + t[4] * (U() + U()) / 2) < 1
    for _ in range(n)
)
show('C13', 'mirrors below 1 deg (200 000 random cases)', '%', 99.8, 100 * s / n, 'uniform play', 0.002)
for K, r in ((5e-7, 3.6e6), (1.1e-7, 1.6e7)):
    show(
        'C14',
        f'hub life, wear constant {K:g}',
        'steps',
        r,
        180 * 9 * 1.2e9 * (12.8e-6 / 1.2e9) ** 1.5 / (2 * pi * K * 15 * um * 12.8e-6),
        '9 s Vc/(2 pi K r F)*180',
        0.03,
    )
show('C15', 'rim height from curl, radius 21 mm', 'um', 1.25, R**2 / (2 * 21e-3) / um, 'R^2/(2 rc)')
show('C15', 'overlap of stacked teeth', 'um', 2.75, 3.5 - (2.0 - (0.5 + 0.75)), 't-(2.0-0.5-0.75)')
r = math.hypot(2, 2) / 2
show('C16', 'pin half diagonal', 'um', 1.41, r, 'sqrt(w^2+t^2)/2')
show('C16', 'hinge pin clearance', 'um', 0.34, 1 + 0.75 - r, 't/2+tox2-r')
show('C16', 'the same with 0.5 um second oxide', 'um', 0.09, 1 + 0.5 - r, 't/2+tox2-r', 0.05)
show('C17', 'needed poly to oxide etch ratio', '-', 2.7, 2.0 / 0.75, 't_poly1/t_ox2')
show('C18', 'HF time for 20 um, slow PSG etch', 'min', 2, 20 / 10, 'distance/rate')
show('C19', 'chip area', 'mm2', 1.36, 1.13 * 1.20, 'length*width')
show(
    'C20',
    'laser spot shift for 1 deg at 1 m',
    'mm',
    35,
    1e3 * math.tan(math.radians(2)),
    'tan(2*tilt)*distance',
)
print('\nall numbers agree' if not bad else f'\n{bad} number(s) to look at')
