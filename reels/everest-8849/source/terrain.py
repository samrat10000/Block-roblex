"""Everest heightfield (numpy). Units are studs (1 stud ~ 0.28 m). Summit at origin, z up.
The riding face (SW face) falls toward -Y. s = -y is the distance down the face."""
import numpy as np

_rng = np.random.RandomState(7)
_PERM = np.concatenate([_rng.permutation(256)] * 2)
_VAL = _rng.rand(256)


def _vn(x, y):
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
    xf = x - xi; yf = y - yi
    u = xf * xf * (3 - 2 * xf); v = yf * yf * (3 - 2 * yf)
    xi &= 255; yi &= 255
    def h(a, b):
        return _VAL[_PERM[_PERM[a] + b] & 255]
    n00 = h(xi, yi); n10 = h((xi + 1) & 255, yi); n01 = h(xi, (yi + 1) & 255); n11 = h((xi + 1) & 255, (yi + 1) & 255)
    return (n00 * (1 - u) + n10 * u) * (1 - v) + (n01 * (1 - u) + n11 * u) * v


def fbm(x, y, octaves=5, lac=2.03, gain=0.5):
    a, f, s, n = 1.0, 1.0, 0.0, 0.0
    for i in range(octaves):
        s += a * (_vn(x * f + 17.3 * i, y * f - 9.1 * i) * 2 - 1)
        n += a; a *= gain; f *= lac
    return s / n


def ridged(x, y, octaves=4):
    a, f, s, n = 1.0, 1.0, 0.0, 0.0
    for i in range(octaves):
        r = 1 - np.abs(_vn(x * f + 3.7 * i, y * f + 5.3 * i) * 2 - 1)
        s += a * r * r; n += a; a *= 0.5; f *= 2.1
    return s / n


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


T33 = np.tan(np.radians(33))

# course features along the face (s = distance down)
CLIFF_S = 980.0      # Yellow Band style rock step
GAP_S = 1500.0       # crevasse
ROLL_S = (1750.0, 1980.0)
FLAT_S = 2500.0
CAMP_S = 2800.0      # base camp terrace on the glacier
CAMP_Z = -1641.0


def line_x(s):
    """meandering centre line of the gully the riders follow"""
    return 40 * np.sin(s / 520.0) + 18 * np.sin(s / 190.0 + 1.0)


def pyramid(x, y):
    # three faces 120 deg apart; ride face points to -Y at 33 deg, others 52 deg
    d1 = -y
    d2 = 0.866 * x + 0.5 * y
    d3 = -0.866 * x + 0.5 * y
    z = -np.maximum.reduce([d1 * T33 * 1.0, d2 * np.tan(np.radians(52)), d3 * np.tan(np.radians(52))])
    return z


def peak(x, y, cx, cy, top, slope):
    r = np.hypot(x - cx, y - cy)
    a = np.arctan2(y - cy, x - cx)
    # ridged spurs and a warped outline so the peaks read as mountains, not cones
    spur = ridged(np.cos(a) * 2.2 + cx * 1e-3, np.sin(a) * 2.2 + r / 3000.0, 3)
    r = r * (0.75 + 0.55 * (1 - spur)) + 600 * fbm(x / 1500 + cx, y / 1500 + cy, 3)
    return top - np.maximum(r, 0) * slope


PADS = [(-2.8, -3.2, 1.6, 1.0, -0.9), (-3.0, 2.8, 1.0, 1.0, 0.0)]   # world (x, y, stretch x, stretch y) of the summit standing pads
PAD_R0, PAD_R1 = 2.7, 5.6


def H(x, y, detail=True, pads=True):
    s = -y
    z = pyramid(x, y)
    # gully down the middle of the ride face
    sw = 25 + 0.12 * np.clip(s, 0, None)
    gx = x - line_x(s)
    z -= ss(0, 300, s) * (6 + 0.012 * np.clip(s, 0, 4000)) * np.exp(-(gx / sw) ** 2)
    # flatten into a glacier bowl at the bottom of the course
    flat = ss(FLAT_S - 400, FLAT_S + 600, s)
    z = z * (1 - 0.55 * flat) + (-FLAT_S * T33) * 0.55 * flat * 1.0
    # neighbour peaks (Lhotse-like to the south east, Nuptse wall, far spires)
    others = [
        peak(x, y, 5200, -9800, -1250, 0.62),
        peak(x, y, -6200, -11800, -3600, 0.55),
        peak(x, y, 16000, -26000, -5200, 0.75),
        peak(x, y, -21000, -34000, -6000, 0.9),
        peak(x, y, 30000, -14000, -4800, 0.55),
        peak(x, y, -32000, -9000, -5600, 0.6),
    ]
    z = np.maximum.reduce([z] + others)
    if detail:
        sc = np.clip(np.abs(z) / 3000.0, 0, 1)
        # big massif noise grows with distance from summit
        z += (fbm(x / 2600, y / 2600, 5) * 900 + ridged(x / 1300, y / 1700, 6) * 1700) * ss(1500, 6000, np.hypot(x, y))
        # rock ribs down the face (stretched down-slope)
        rib = ridged(x / 32.0 + fbm(x / 160, y / 300, 3) * 3.0, y / 240.0 + fbm(x / 400, y / 400, 2) * 2.0, 4)
        z += rib * (5 + 24 * ss(60, 1400, s)) * (1 - 0.75 * np.exp(-(gx / sw) ** 2)) * ss(-40, 40, s)
        z += fbm(x / 320, y / 320, 4) * (14 + 30 * sc)
        z += fbm(x / 90, y / 90, 4) * 4
        z += fbm(x / 18, y / 18, 3) * 0.6
        # cliff band (Yellow Band) across the face
        z -= 55 * ss(CLIFF_S - 3, CLIFF_S + 6, s) * ss(-2000, -1900, y + 2000)
        # crevasse: a narrow slot with an overhanging-ish lip
        band = np.exp(-((s - GAP_S - 6 * np.sin(x / 60)) / 5.5) ** 2)
        z -= 40 * band * ss(260, 200, np.abs(x - line_x(GAP_S)))
        # rollers
        win = ss(ROLL_S[0], ROLL_S[0] + 40, s) * (1 - ss(ROLL_S[1] - 40, ROLL_S[1], s))
        z += 5.0 * np.sin(2 * np.pi * (s - ROLL_S[0]) / 46.0) * win
        z = np.minimum(z, -0.105 * np.hypot(x, y) + 20)
        z = np.maximum(z, 9.5 - 0.04 * (x * x + y * y))
    # summit stance pads: packed snow where the riders stand (they'd slide off a 30 degree slope), a gentle
    # 4 degree tilt down the fall line, blended out over a few metres; the summit cone stays as a small mound
    if detail and pads:
        for px, py, ax, ay, dz in PADS:
            away = np.sign(py)          # the fall line runs away from the summit: -y on the south side, +y on the north
            d = np.hypot((x - px) / ax, (y - py) / (ay * np.where((y - py) * away > 0, 1.15, 1.0)))
            wp = ss(PAD_R1, PAD_R0, d)
            if np.any(wp > 0):
                z0 = float(H(np.array([px]), np.array([py]), detail=True, pads=False)[0]) + dz
                z = z * (1 - wp) + (z0 - 0.12 * away * (y - py)) * wp
        z = np.maximum(z, 11.7 - 1.3 * (x * x + y * y))
    # base camp: a near-flat moraine terrace on the glacier, small hummocks, the face rising behind it
    cx = float(line_x(CAMP_S))
    dc = np.hypot((x - cx) / 1.3, (s - CAMP_S))
    wc = ss(250.0, 120.0, dc)
    if np.any(wc > 0):
        hum = fbm(x / 30.0, y / 30.0, 3) * 1.4 + fbm(x / 7.0, y / 7.0, 2) * 0.25
        z = z * (1 - wc) + (CAMP_Z + hum) * wc
    return z


def normal(x, y, e=2.0):
    x = np.atleast_1d(x).astype(float); y = np.atleast_1d(y).astype(float)
    dzx = (H(x + e, y) - H(x - e, y)) / (2 * e)
    dzy = (H(x, y + e) - H(x, y - e)) / (2 * e)
    n = np.stack([-dzx, -dzy, np.ones_like(dzx)])
    return n / np.linalg.norm(n, axis=0)
