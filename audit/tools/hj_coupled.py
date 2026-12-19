"""Hammerstad-Jensen coupled symmetric microstrip, even/odd modes.
Equations transcribed from M. Steer, Microwave and RF Design II: Transmission Lines,
LibreTexts, sec. 5.6 (eqs. 5.6.1-5.6.28), after Hammerstad & Jensen, IEEE MTT-S 1980.
Zero-thickness model; copper thickness added via the Hammerstad width correction.
All lengths in mm; Z in ohm.
"""
import math

ETA0 = 376.730313668


def _Fu(u):
    return 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)


def z0_air(u):
    return ETA0 / (2 * math.pi) * math.log(_Fu(u) / u + math.sqrt(1 + 4 / u ** 2))


def a_u(u):
    return (1 + 1 / 49 * math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432))
            + 1 / 18.7 * math.log(1 + (u / 18.1) ** 3))


def b_er(er):
    return 0.564 * ((er - 0.9) / (er + 3)) ** 0.053


def eps_single(u, er):
    return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a_u(u) * b_er(er))


def z0_single(u, er):
    return z0_air(u) / math.sqrt(eps_single(u, er))


def phi_u(u):
    return 0.8645 * u ** 0.172


def psi_g(g):
    return 1 + g / 1.45 + g ** 2.09 / 3.95


def alpha_g(g):
    return 0.5 * math.exp(-g)


def m_g(g):
    return (0.2175 + (4.113 + (20.36 / g) ** 6) ** -0.251
            + 1 / 323 * math.log(g ** 10 / (1 + (g / 13.8) ** 10)))


def mu_ug(u, g):
    return g * math.exp(-g) + u * (20 + g ** 2) / (10 + g ** 2)


def phi_e(u, g):
    a, m = alpha_g(g), m_g(g)
    return phi_u(u) / (psi_g(g) * (a * u ** m + (1 - a) * u ** -m))


def theta_g(g):
    return 1.729 + 1.175 * math.log(1 + 0.627 / (g + 0.327 * g ** 2.17))


def beta_g(g):
    return (0.2306 + 1 / 301.8 * math.log(g ** 10 / (1 + (g / 3.73) ** 10))
            + 1 / 5.3 * math.log(1 + 0.646 * g ** 1.175))


def n_g(g):
    return ((1 / 17.7 + math.exp(-6.424 - 0.76 * math.log(g) - (g / 0.23) ** 5))
            * math.log((10 + 68.3 * g ** 2) / (1 + 32.5 * g ** 3.093)))


def phi_o(u, g):
    return phi_e(u, g) - theta_g(g) / psi_g(g) * math.exp(beta_g(g) * u ** n_g(g) * math.log(u))


def r_g(g, er):
    return 1 + 0.15 * (1 - math.exp(1 - (er - 1) ** 2 / 8.2) / (1 + g ** -6))


def fo1(g, er):
    return 1 - math.exp(-0.179 * g ** 0.15
                        - 0.328 * g ** r_g(g, er) / math.log(math.e + (g / 7) ** 2.8))


def p_g(g):
    return math.exp(-0.745 * g ** 0.295) / math.cosh(g ** 0.68)


def q_g(g):
    return math.exp(-1.366 - g)


def fo_ug(u, g, er):
    return fo1(g, er) * math.exp(p_g(g) * math.log(u)
                                 + q_g(g) * math.sin(math.pi * math.log(u) / math.log(10)))


def w_thick(W, H, T):
    """Hammerstad strip-thickness widening (T=0 returns W)."""
    if T <= 0:
        return W
    u = W / H
    return W + T / math.pi * math.log(1 + 4 * math.e / ((T / H) * math.cosh(math.sqrt(6.517 * u)) ** 2))


def modes(W, S, H, T, er):
    u = w_thick(W, H, T) / H
    g = S / H
    ab = a_u(u) * b_er(er)
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / mu_ug(u, g)) ** (-ab)
    z01e = z0_air(u) / (1 - z0_air(u) * phi_e(u, g) / ETA0)
    eo = (er + 1) / 2 + (er - 1) / 2 * fo_ug(u, g, er) * (1 + 10 / u) ** (-ab)
    z01o = z0_air(u) / (1 - z0_air(u) * phi_o(u, g) / ETA0)
    return z01e / math.sqrt(ee), z01o / math.sqrt(eo)


def zdiff(W, S, H, T=0.0, er=3.9):
    ze, zo = modes(W, S, H, T, er)
    return 2 * zo, zo, ze


if __name__ == '__main__':
    print("limit g->large: Z0e, Z0o -> single-line Z0")
    for g in (1, 3, 10, 30):
        ze, zo = modes(0.20, g * 0.20, 0.20, 0.0, 3.9)
        print(f"  g={g:5.1f}  Z0e={ze:7.2f}  Z0o={zo:7.2f}  single={z0_single(1.0,3.9):7.2f}")
    print("\nmonotonicity in S (must increase): W=0.15")
    for S in (0.10, 0.15, 0.20, 0.30, 0.50):
        zd, zo, ze = zdiff(0.15, S, 0.20, 0.035, 3.9)
        print(f"  S={S:.2f}  Z0o={zo:6.2f}  Z0e={ze:6.2f}  Zdiff={zd:6.1f}")
