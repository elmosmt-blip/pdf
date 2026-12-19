"""Independent 2D finite-difference solver for microstrip / stripline Z0.

WARNING: the differential branch (geom['diff']) is NOT VALIDATED and is known to be
wrong: against the published odd-mode ratios it gives Zodd/Z0 = 0.778 and 0.642 where the
reference (Hammerstad-Jensen, cross-checked against a MoM-fitted model) gives 0.863 and
0.769. Do not use diff= for reference numbers; see audit/Rftools_survey_RU.md sec. 3.
Solves div(eps*grad V) = 0 on the cross-section (symmetric half-domain),
then Z0 = 1/(c0*sqrt(C_air*C_dielectric)).  Geometry only, no empirical fit.
Lengths handled in metres.
"""
import numpy as np, math, sys
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

C0 = 299792458.0
EPS0 = 8.8541878128e-12

def build(geom, N, epsr, air):
    H = geom['H'] * 1e-3          # metres
    W = geom['W'] * 1e-3
    T = geom['T'] * 1e-3
    dx = H / N
    Xmax = geom.get('Xmax', 20) * H
    if geom['type'] == 'microstrip':
        Ymax = 10 * H
    else:
        Ymax = 2 * H
    nx = int(round(Xmax / dx)) + 1
    ny = int(round(Ymax / dx)) + 1
    eps = np.ones((ny, nx))
    if not air:
        kd = int(round((H if geom['type'] == 'microstrip' else 2 * H) / dx))
        eps[:kd + 1, :] = epsr
        msk = geom.get('mask')            # (thickness_mm, eps_r) of solder mask
        if msk:
            km = int(round((H + T + msk[0] * 1e-3) / dx))
            eps[kd + 1:km + 1, :] = msk[1]
    Vfix = -np.ones((ny, nx))
    Vfix[0, :] = 0.0
    Vfix[:, -1] = 0.0
    if geom['type'] == 'stripline':
        Vfix[-1, :] = 0.0          # top ground plane at y = 2H
        y0, y1 = H - T / 2, H + T / 2
    else:
        y0, y1 = H, H + T
    j0 = int(round(y0 / dx)); j1 = int(round(y1 / dx))
    i1 = int(round((W / 2) / dx))
    Vfix[j0:j1 + 1, 0:i1 + 1] = 1.0
    if geom.get('diff'):
        import warnings
        warnings.warn('fdm_z0: diff mode is not validated (see audit/Rftools_survey_RU.md)',
                      RuntimeWarning)
        iw = int(round((W / 2 + geom['diff'] * 1e-3 / 2) / dx))
        Vfix[:, iw] = 0.0          # odd-mode symmetry plane (grounded) at gap/2
    if geom.get('cpw'):
        g = geom['S'] * 1e-3
        ig0 = int(round((W / 2 + g) / dx))
        ig1 = int(round((W / 2 + g + geom.get('Gw', 4.0) * H) / dx))
        Vfix[j0:j1 + 1, ig0:ig1 + 1] = 0.0        # coplanar ground strips
    return eps, Vfix, dx, nx, ny

def solve_case(geom, N, epsr, air=False):
    eps, Vfix, dx, nx, ny = build(geom, N, epsr, air)
    idx = -np.ones((ny, nx), dtype=np.int64)
    free = Vfix < 0
    idx[free] = np.arange(int(free.sum()))
    n = int(free.sum())
    rows, cols, vals = [], [], []
    b = np.zeros(n)
    diag = np.zeros(n)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        i1 = slice(max(0, di), ny + min(0, di)); j1 = slice(max(0, dj), nx + min(0, dj))
        i2 = slice(max(0, -di), ny + min(0, -di)); j2 = slice(max(0, -dj), nx + min(0, -dj))
        m = free[i1, j1]
        w = 0.5 * (eps[i1, j1] + eps[i2, j2])[m]
        r = idx[i1, j1][m]; c = idx[i2, j2][m]
        ok = c >= 0
        rows.append(r[ok]); cols.append(c[ok]); vals.append(-w[ok])
        bad = ~ok
        b[r[bad]] += w[bad] * Vfix[i2, j2][m][bad]
        diag[idx[i1, j1][m]] += w
    rows.append(idx[free]); cols.append(idx[free]); vals.append(diag)
    A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                   shape=(n, n)).tocsr()
    V = Vfix.copy()
    V[free] = spsolve(A, b)
    return V, eps, dx

def capacitance(geom, N, epsr, air=False):
    V, eps, dx = solve_case(geom, N, epsr, air)
    ex2 = (V[1:, 1:-1] - V[:-1, 1:-1]) ** 2          # (dV)^2, cells are square
    ey2 = (V[1:-1, 1:] - V[1:-1, :-1]) ** 2
    epsx = 0.5 * (eps[1:, 1:-1] + eps[:-1, 1:-1])
    epsy = 0.5 * (eps[1:-1, 1:] + eps[1:-1, :-1])
    W_e = 0.5 * EPS0 * (np.sum(epsx * ex2) + np.sum(epsy * ey2))
    return 2 * 2 * W_e       # x2 for the mirrored half-domain                                    # C, F/m   (V = 1 V)

def z0(geom, N, epsr):
    Ca = capacitance(geom, N, epsr, air=True)
    Cd = capacitance(geom, N, epsr, air=False)
    return 1.0 / (C0 * math.sqrt(Ca * Cd)), Ca, Cd

def extrap(zs, p=1.6):
    v1, v2 = zs[-2], zs[-1]
    return v2 + (v2 - v1) / (2 ** p - 1)

if __name__ == '__main__':
    tests = [
        ('air microstrip W/H=1 (expect ~126 ohm)', dict(type='microstrip', W=1.0, H=1.0, T=0.0), 1.0),
        ('microstrip W/H=1 epsr=4.4 (expect ~71 ohm)', dict(type='microstrip', W=1.0, H=1.0, T=0.0175), 4.4),
        ('TARGET microstrip W=.32 H=.20 T=.035 epsr=3.9', dict(type='microstrip', W=0.32, H=0.20, T=0.035), 3.9),
        ('TARGET stripline W=.32 b=2H=.40 T=.035 epsr=3.9', dict(type='stripline', W=0.32, H=0.20, T=0.035), 3.9),
    ]
    for name, g, er in tests:
        zs = []
        for N in (16, 32, 64):
            z, Ca, Cd = z0(g, N, er)
            zs.append(z)
            print(f"{name} N={N}: Z0={z:.2f}  eps_eff={Cd/Ca:.3f}  Ca={Ca*1e12:.3f} pF/m", flush=True)
        print(f"{name}: EXTRAPOLATED Z0 = {extrap(zs):.2f} ohm\n", flush=True)

# ---------------------------------------------------------------- ampacity
def imax_barrel(drill_mm, plate_mm, dT=10.0, layer='external'):
    """IPC-2221 chart fit I = k*dT^0.44*A^0.725, A in mil^2.
    Barrel cross-section A = pi*t*(d+t), d = finished hole, t = plating.
    k = 0.048 external / 0.024 internal."""
    d, t = drill_mm - 2 * plate_mm, plate_mm          # finished hole = drill - 2t
    if d <= 0:
        return 0.0, 0.0
    A_mm2 = math.pi * t * (d + t)
    A_mil2 = A_mm2 / 0.0254 ** 2
    k = 0.048 if layer == 'external' else 0.024
    return k * dT ** 0.44 * A_mil2 ** 0.725, A_mil2


def ring_min_mm(ipc_class=2, inner=False):
    """Absolute minimum annular ring, mm (IPC-6012 family, class 1/2/3).
    Values must be reconciled with the standard table before use."""
    table = {1: (0.025, 0.025), 2: (0.050, 0.025), 3: (0.050, 0.025)}
    return table[ipc_class][1 if inner else 0]
