"""Two overlapping polysilicon beams joined by locks: at which compressive residual stress do they buckle?
Beam fixed at both ends, buckling up or down. Plane frame model; a lock is a rigid link of length A_LOCK.
E: Lec 8-3 p. 7. Films and residual stress: MUMPs handbook Rev. 7.0, Table 2.8."""
import numpy as np
from scipy.sparse import coo_matrix, csc_matrix, identity
from scipy.sparse.linalg import eigsh
E = 140e3                       # MPa = uN/um^2
T1, T2, GAP = 2.0, 1.5, 0.75    # Poly1, Poly2, second oxide [um]
W1, W2 = 20.0, 12.0             # widths: rules H, L and O need 4 um around the via and around Poly2 [um]
A_LOCK = 4.0                    # length of one via [um]

def bar(l, t, w):
    a, i = w*t, w*t**3/12
    k = np.zeros((6, 6)); g = np.zeros((6, 6))
    k[np.ix_([0, 3], [0, 3])] = E*a/l*np.array([[1, -1], [-1, 1]])
    b = [1, 2, 4, 5]
    k[np.ix_(b, b)] = E*i/l**3*np.array([[12, 6*l, -12, 6*l], [6*l, 4*l*l, -6*l, 2*l*l], [-12, -6*l, 12, -6*l], [6*l, 2*l*l, -6*l, 4*l*l]])
    g[np.ix_(b, b)] = a/(30*l)*np.array([[36, 3*l, -36, 3*l], [3*l, 4*l*l, -3*l, -l*l], [-36, -3*l, 36, -3*l], [3*l, -l*l, -3*l, 4*l*l]])
    return k, g                 # g for a stress of 1 MPa

def critical(L, locks, films=((T1, W1), (T2, W2)), n=200):
    """locks: positions of the lock centres; returns critical stress [MPa] and the buckled shape"""
    l = L/n; N = n+1; m = len(films); I, J, VK, VG = [], [], [], []
    for f, (t, wd) in enumerate(films):
        k, g = bar(l, t, wd)
        for e in range(n):
            d = np.arange(6)+3*(f*N+e); I += np.repeat(d, 6).tolist(); J += np.tile(d, 6).tolist(); VK += k.ravel().tolist(); VG += g.ravel().tolist()
    K, G = (coo_matrix((v, (I, J)), shape=(3*N*m,)*2).tocsc() for v in (VK, VG)); T = identity(3*N*m, format='lil'); drop = []
    h = T1/2+GAP+T2/2           # distance between the middle planes
    x = np.linspace(0, L, N)
    for c in locks:
        for j in np.where(abs(x-c) <= A_LOCK/2+1e-9)[0]:
            a, b = 3*j, 3*(N+j)             # Poly2 node follows the Poly1 node as a rigid body
            T[b, :] = 0; T[b, a] = 1; T[b, a+2] = -h
            T[b+1, :] = 0; T[b+1, a+1] = 1
            T[b+2, :] = 0; T[b+2, a+2] = 1
            drop += [b, b+1, b+2]
    for f in range(m): drop += [3*f*N+i for i in range(3)]+[3*(f*N+n)+i for i in range(3)]
    keep = np.setdiff1d(np.arange(3*N*m), drop); T = csc_matrix(T)[:, keep]
    w, v = eigsh((T.T@G@T).tocsc(), k=1, M=(T.T@K@T).tocsc(), which='LA')
    return 1/w[0], (T@v[:, 0]).reshape(m, N, 3)

def euler(L, t): return np.pi**2*E*t*t/(3*L*L)     # fixed-fixed: 4 pi^2 E I/(A L^2)
def full():                     # one solid cross-section made of both films, as if they were locked everywhere
    a1, a2, h = W1*T1, W2*T2, T1/2+GAP+T2/2
    return (W1*T1**3+W2*T2**3)/12+a1*a2/(a1+a2)*h*h, a1+a2
if __name__ == '__main__':
    L = 400; I, A = full()
    print('check, single films: model', [round(float(critical(L, [], ((t, 1),))[0]), 2) for t in (T1, T2)], 'formula', [round(euler(L, t), 2) for t in (T1, T2)])
    print('stiffness against bending up, locked / Poly1 alone:', round(I/(W1*T1**3/12), 2), ' upper limit [MPa]', round(4*np.pi**2*E*I/(A*L*L), 1))
    for k in (1, 2, 3, 4, 8, 16):
        print(k-1, 'locks: critical stress', round(critical(L, [L*i/k for i in range(1, k)])[0], 1), 'MPa')
    c8 = lambda l: critical(l, [l*i/round(l/50) for i in range(1, round(l/50))], n=round(l/2))[0]
    for q in (10, 20):
        print(q, 'MPa: longest beam, Poly1 alone', round(np.pi*T1*np.sqrt(E/3/q)), 'um; locks every 50 um:', max(l for l in range(300, 1001, 50) if c8(l) >= q), 'um')
    # tethers of the design: pushed by the drive, Lec 8-3 Eq. 8-31
    w, l = 2.5, 250
    print('drive tether buckles at', round(np.pi**2*E*T1*w**3/12/l**2, 1), 'uN sideways,', round(np.pi**2*E*w*T1**3/12/l**2, 1), 'uN up or down; load 16 uN')
    print('force to bend the pusher tether by 10 um: 2.5 x 2.0', round(12*E*2*2.5**3/12*10/240**3, 2), 'uN; stacked 3.5 x 3.5', round(12*E*3.5**4/12*10/240**3, 1), 'uN')
