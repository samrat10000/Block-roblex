"""8849: the Block-roblex Everest reel. Each shot builds its scene once, then steps time frame by frame:
riders follow carve paths or jump arcs, poses blend, the camera moves, snow is simulated, motion blur from keys.
usage: python reel.py SHOT W H SPP STEP OUTDIR [first last]"""
import sys, math, os, time
sys.path.insert(0, '/home/user/ev')
import bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion
import terrain as T, world as W, riders as Rd, fx, fx2, fx3, poses as PS
import shots as S

FPS = 24
SHUTTER = 0.35   # fraction of a frame the shutter is open (0.5 = 180 degrees); crisp action look
GRAV = Vector((0, 0, -30.0))
TRANS = []
RIDERS = []


def ground(x, y):
    a = np.atleast_1d(np.asarray(x, float)); b = np.atleast_1d(np.asarray(y, float))
    z = T.H(a, b)
    return z if np.ndim(x) else float(z[0])


def gz_arr(x, y):
    return T.H(np.asarray(x, float), np.asarray(y, float))


PS.GROUND = lambda x, y: ground(x, y)


_SURF = {}


def surf_z(x, y):
    """height of the rendered terrain mesh (Fine, else Mid) under each (x, y); falls back to the analytic field."""
    from mathutils.bvhtree import BVHTree
    x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float))
    trees = []
    for nm in ('Fine', 'Mid'):
        o = bpy.data.objects.get(nm)
        if o is None:
            continue
        key = (nm, o.as_pointer(), len(o.data.vertices))
        if key not in _SURF:
            _SURF.clear() if any(k[0] == nm for k in _SURF) else None
            _SURF[key] = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
        trees.append((_SURF[key], o.matrix_world.copy()))
    z = gz_arr(x, y).astype(float)
    down = Vector((0, 0, -1))
    for i in range(len(x)):
        for tr, M in trees:
            Mi = M.inverted()
            o_ = Mi @ Vector((x[i], y[i], z[i] + 60.0))
            hit = tr.ray_cast(o_, (Mi.to_3x3() @ down).normalized(), 400.0)
            if hit[0] is not None:
                z[i] = (M @ hit[0]).z
                break
    return z


def board_gap(r):
    """world-space height of the board's base above the snow: (lowest gap, gap at the 50th percentile of base verts)."""
    me = r.board.data
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(n, 3)
    M = np.array(r.board.matrix_world)
    w = co @ M[:3, :3].T + M[:3, 3]
    lo_i = np.argsort(w[:, 2] - gz_arr(w[:, 0], w[:, 1]))[:400]
    w = w[lo_i]
    g = w[:, 2] - surf_z(w[:, 0], w[:, 1])
    lo = g.min()
    base = g[g < lo + 0.08]
    return float(lo), float(np.median(base)), float(g.max() if False else np.percentile(base, 95))


def seat(r, target=-0.025, w=1.0):
    """move the whole rider vertically so the lowest point of the board base sits `target` above the snow
    (negative: pressed in). w blends from the pose as placed (0) to fully seated (1)."""
    if w <= 0:
        return
    lo = board_gap(r)[0]
    M = r.root.matrix_world.copy()
    M.translation = M.translation + Vector((0, 0, (target - lo) * w))
    r.root.matrix_world = M
    bpy.context.view_layer.update()


def plant(r, loc, travel, sink=0.025, upright=0.0, **kw):
    """stand the rider so the board base rests on the snow: fit the slope under the board's footprint
    (nose, middle, tail, both edges), lay the board on it, then measure the base vertices and lift or drop the
    whole rider so the lowest point sits just `sink` into the snow (a board pressed into soft snow, no gap)."""
    loc = Vector(loc)
    t = Vector((travel[0], travel[1], 0)).normalized()
    sd = Vector((-t.y, t.x, 0))
    A = np.array([-2.2, -1.1, 0, 1.1, 2.2]); B = np.array([-0.55, 0, 0.55])
    aa, bb = np.meshgrid(A, B); aa = aa.ravel(); bb = bb.ravel()
    xs = loc.x + t.x * aa + sd.x * bb; ys = loc.y + t.y * aa + sd.y * bb
    zs = surf_z(xs, ys)
    G = np.c_[np.ones_like(xs), xs - loc.x, ys - loc.y]
    c = np.linalg.lstsq(G, zs, rcond=None)[0]
    n = Vector((-c[1], -c[2], 1.0)).normalized()
    if upright:
        n = (n * (1 - upright) + Vector((0, 0, 1)) * upright).normalized()
    loc.z = float(c[0])
    r.place(loc, t, n, **kw)
    lo = board_gap(r)[0]
    M = r.root.matrix_world.copy()
    M.translation = M.translation + Vector((0, 0, -lo - sink))
    r.root.matrix_world = M
    bpy.context.view_layer.update()


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def knots(xs, ys):
    """shot time -> sim time. Monotone cubic (Fritsch-Carlson) so speed ramps into and out of slow motion
    ease instead of changing speed in one frame."""
    xs = np.asarray(xs, float); ys = np.asarray(ys, float)
    n = len(xs)
    if n < 3:
        return lambda t: float(np.interp(t, xs, ys))
    h = np.diff(xs); dl = np.diff(ys) / h
    m = np.zeros(n)
    m[0], m[-1] = dl[0], dl[-1]
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])

    def f(t):
        if t <= xs[0]:
            return float(ys[0] + m[0] * (t - xs[0]))
        if t >= xs[-1]:
            return float(ys[-1] + m[-1] * (t - xs[-1]))
        i = int(np.searchsorted(xs, t) - 1)
        u = (t - xs[i]) / h[i]
        h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u
        h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
        return float(h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1])
    return f


def clear_trans():
    for o in TRANS:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0 and me.name not in ('PuffCube', 'PuffSphere', 'AvSphere', 'SlabCube', 'ArchMesh', 'RockMesh'):
            if isinstance(me, bpy.types.Mesh):
                bpy.data.meshes.remove(me)
            elif isinstance(me, bpy.types.Curve):
                bpy.data.curves.remove(me)
    TRANS.clear()


# ------------------------------------------------------------------ camera
class Cam:
    def __init__(self, lens=30):
        c = bpy.data.cameras.new('ReelCam'); c.lens = lens; c.clip_end = 600000; c.clip_start = 0.1; c.sensor_width = 36
        self.o = bpy.data.objects.new('ReelCam', c); bpy.context.scene.collection.objects.link(self.o)
        self.o.rotation_mode = 'QUATERNION'
        bpy.context.scene.camera = self.o

    def set(self, loc, target, lens=None, roll=0.0, focus=None, fstop=5.6):
        self.o.location = Vector(loc)
        q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
        if roll:
            q = q @ Quaternion((0, 0, 1), math.radians(roll))
        self.o.rotation_quaternion = q
        if lens:
            self.o.data.lens = lens
        if focus:
            self.o.data.dof.use_dof = True; self.o.data.dof.focus_distance = focus; self.o.data.dof.aperture_fstop = fstop


def new_rider(name):
    r = Rd.Rider(name, flip_board=True)
    r.root.rotation_mode = 'QUATERNION'
    r.board.rotation_mode = 'QUATERNION'
    RIDERS.append(r)
    return r


def keyables(cam):
    ks = [(cam.o, ('location', 'rotation_quaternion'))]
    for r in RIDERS:
        ks += [(r.root, ('location', 'rotation_quaternion')), (r.arm, ('location',)), (r.board, ('location', 'rotation_quaternion'))]
    return ks


def snapshot(cam):
    snap = []
    for o, props in keyables(cam):
        for p in props:
            snap.append((o, p, None, getattr(o, p).copy()))
    for r in RIDERS:
        for b in Rd.BONES:
            pb = r.arm.pose.bones[b]
            snap.append((pb, 'rotation_quaternion', None, pb.rotation_quaternion.copy()))
            snap.append((pb, 'location', None, pb.location.copy()))
    return snap


def key_pair(sa, sb):
    """key frame 1 = state B (current), frame 0 = state A; quaternion signs aligned."""
    for (o, p, _, va), (_, _, _, vb) in zip(sa, sb):
        if p == 'rotation_quaternion' and va.dot(vb) < 0:
            va = -va
        setattr(o, p, va)
        o.keyframe_insert(p, frame=0)
        setattr(o, p, vb)
        o.keyframe_insert(p, frame=1)


def clear_keys(cam):
    cam.o.animation_data_clear()
    for r in RIDERS:
        r.root.animation_data_clear(); r.arm.animation_data_clear(); r.board.animation_data_clear()


# ------------------------------------------------------------------ motion
class Carve:
    """ride down the fall line, weaving: x = line_x(s) + off + A sin(2 pi s / lam + ph)."""

    def __init__(self, s0, v, off=0.0, A=8.0, lam=120.0, ph=0.0, acc=0.0, xbase=None):
        self.s0, self.v, self.off, self.A, self.lam, self.ph, self.acc = s0, v, off, A, lam, ph, acc
        self.xbase = xbase

    def s_at(self, t):
        return self.s0 + self.v * t + 0.5 * self.acc * t * t

    def pos(self, s, dz=0.0):
        xb = float(T.line_x(s)) if self.xbase is None else self.xbase(s)
        x = xb + self.off + self.A * math.sin(2 * math.pi * s / self.lam + self.ph)
        return S.P(x, s, dz)

    def xy(self, s):
        xb = float(T.line_x(s)) if self.xbase is None else self.xbase(s)
        return Vector((xb + self.off + self.A * math.sin(2 * math.pi * s / self.lam + self.ph), -s, 0.0))

    def roll_at(self, s, speed):
        # lean from the horizontal curvature of the line (terrain bumps don't count), soft limit instead of a hard clamp
        h = 4.0
        a, c, b = self.xy(s - h), self.xy(s), self.xy(s + h)
        t1 = (c - a).normalized(); t2 = (b - c).normalized()
        cr = t1.x * t2.y - t1.y * t2.x
        kap = cr / h
        r0 = math.degrees(math.atan2(speed * speed * kap, 30.0))
        return 46.0 * math.tanh(r0 / 46.0)

    def state(self, t):
        s = self.s_at(t)
        p = self.pos(s)
        a, b = self.pos(s - 1.5), self.pos(s + 1.5)
        tr = (b - a).normalized()
        # deck normal averaged over the board's footprint so small bumps don't jolt the body
        n = Vector((0, 0, 0))
        for dx, dy in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)):
            n += S.normal_at(p.x + dx, -p.y + dy)
        n.normalize()
        side = n.cross(tr).normalized()
        speed = self.v + self.acc * t
        # edge change takes time: average the lean over a few metres of line either side
        roll = sum(w * self.roll_at(s + ds, speed) for w, ds in ((1, -6), (2, -3), (3, 0), (2, 3), (1, 6))) / 9.0
        # sign: positive roll = toe edge when the turn's centre is on the rider's toe side
        sgn = 1.0 if side.dot(Vector((0, 0, 1)).cross(tr)) >= 0 else -1.0
        return p, tr, n, -roll * sgn, speed


def carve_spec(roll):
    w = roll / 40.0
    if w >= 0:
        base = PS.mix(PS.FLAT, PS.TOE, w)
        return PS.mix(base, PS.TOE_DRAG, (roll - 24) / 14.0) if roll > 24 else base
    return PS.mix(PS.FLAT, PS.HEEL, -w)


def place_carve(r, p, tr, n, roll, spec=None):
    lift = 0.12 + 0.55 * abs(math.sin(math.radians(roll)))
    PS.apply(r, lambda: r.place(p + n * lift, tr, n, roll=roll), spec or carve_spec(roll))


def carve_source(path, tail=1.3, gain=1.0, minroll=8.0):
    """snow thrown off the edge: from the tail, out the base side, more the harder the edge."""
    def src(te):
        p, tr, n, roll, speed = path.state(te)
        on = min(1.0, max(0.0, (abs(roll) - minroll) / 26.0)) * gain
        if on <= 0:
            return None
        side = n.cross(tr).normalized()
        base = side if roll > 0 else -side
        d = base * 0.85 + n * 0.55 - tr * 0.25
        o = p - tr * tail + n * 0.15 - base * 0.3
        return dict(o=tuple(o), d=tuple(d), speed=10 + 0.35 * abs(roll) + speed * 0.15, spread=0.42, on=on,
                    w=tuple(tr), width=2.6, carry=tuple(tr * speed * 0.35))
    return src


def burst_source(o, d, t0, t1, speed=22, spread=0.5, width_dir=None, width=3.0, peak=1.0):
    def src(te):
        if te < t0 or te > t1:
            return None
        u = (te - t0) / (t1 - t0)
        on = peak * math.sin(math.pi * min(1.0, u * 1.6)) ** 0.7 * (1 - u) ** 0.6
        r = dict(o=tuple(o), d=tuple(d), speed=speed, spread=spread, on=on)
        if width_dir is not None:
            r['w'] = tuple(width_dir); r['width'] = width
        return r
    return src


class Air:
    def __init__(self, p0, v0, g=GRAV):
        self.p0, self.v0, self.g = Vector(p0), Vector(v0), Vector(g)
        tl = None
        for i in range(1, 2000):
            tt = i * 0.005
            q = self.pos(tt)
            if q.z < ground(q.x, q.y) + 0.35 and tt > 0.2:
                tl = tt; break
        self.t_land = tl or 4.0

    def pos(self, tau):
        return self.p0 + self.v0 * tau + self.g * (0.5 * tau * tau)

    def vel(self, tau):
        return self.v0 + self.g * tau


DT = 1 / 48.0


def emit(spray, t):
    if os.environ.get('NOSPRAY') == spray.name:
        return
    fx2.CAM = tuple(bpy.context.scene.camera.location)
    objs = spray.build(t, dt=DT)
    TRANS.extend(objs)


def course_gates(pth, s_lo, s_hi, tag, t, d=4.5, width=4.0, height=5.2, first=0, col=None):
    """GS course on a Carve: one gate at every turn apex, inside pole d off the rider's line, panel reaching into the turn,
    red and blue alternating like a real course."""
    obs = []
    k0 = int(math.floor((2 * math.pi * s_lo / pth.lam + pth.ph - math.pi / 2) / math.pi)) - 1
    for k in range(k0, k0 + 40):
        s = (math.pi / 2 + k * math.pi - pth.ph) * pth.lam / (2 * math.pi)
        if s < s_lo:
            continue
        if s > s_hi:
            break
        c = pth.xy(s)
        sg = math.sin(2 * math.pi * s / pth.lam + pth.ph)
        inward = Vector((-1.0 if sg > 0 else 1.0, 0, 0))
        b = c + inward * d
        b.z = ground(b.x, b.y)
        cc = col or ('red' if (k + first) % 2 == 0 else 'blue')
        obs += fx3.gate(f'{tag}g{k}', b, t, color=cc, side=inward, width=width, height=height, phase=k * 0.7)
    return obs


# ------------------------------------------------------------------ shots
SHOTS = {}


def shot(name, dur):
    def deco(f):
        SHOTS[name] = (dur, f)
        return f
    return deco


def summit_scene():
    """the summit set: both riders standing on the peak, mani stones and a flag mast behind them, lungta strings fanning
    down the ridges, spindrift blowing off. returns the riders and a per-frame fx call."""
    S.base(fine=(-160, 160, -200, 120), sun=dict(elev=19.0, rot=90.0))
    rs = []
    for name, yy in (('Frost-White', -2.8), ('Frost-Black', 2.8)):
        r = new_rider(name)
        rs.append((r, S.P(-3.0, -yy, -0.25), yy))
    ridge = S.P(4, 0, 0.4)
    rng = np.random.RandomState(3)

    def src(te):
        jit = Vector((rng.uniform(-2, 5), rng.uniform(-9, 9), 0))
        gust = 0.55 + 0.45 * math.sin(te * 5.0)
        o = ridge + jit; o.z = ground(o.x, o.y) + 2.5
        return dict(o=tuple(o), d=(0.55, 0.2, 1.0), speed=15, spread=0.45, on=gust, carry=(7, 2.0, 7))
    cpos = Vector((1.6, 0.0, 0)); cpos.z = ground(cpos.x, cpos.y) - 0.2
    fx3.cairn('summitcairn', cpos, h=2.4, r=2.0, seed=2)
    _, tie = fx3.pole('summitmast', cpos, 8.5, radius=0.11, mat=fx3.plain_mat('Mast', (0.35, 0.24, 0.14), 0.8), tilt=(0.5, 0.2, 0))
    ends = []
    for (ex, ey, dz, sag) in ((2.5, -11.0, 3.0, 0.05), (2.5, 11.0, 3.0, 0.05), (7.0, -7.0, 3.5, 0.04), (7.0, 7.0, 3.5, 0.04),
                              (12.0, -2.5, 4.0, 0.03), (-3.0, -8.5, 2.5, 0.06), (-3.0, 8.5, 2.5, 0.06)):
        q = Vector((ex, ey, 0)); q.z = ground(ex, ey) + dz
        ends.append((q, sag))
    drift = fx2.Spray('drift', src, -2.0, 2.6, rate=30000, life=(0.8, 2.2), size=(0.004, 0.039), seed=5,
                      ground=gz_arr, drag=(0.4, 2.0), mist=True, mist_scale=2.0, mist_density=1.6)

    def fx_(t, flags=True, snow=True):
        if snow:
            emit(drift, t)
        if flags:
            for k, (q, sag) in enumerate(ends):
                TRANS.extend(fx3.prayer_string(f'lungta{k}', tie + Vector((0, 0, -0.3 * k)), q, t, sag=sag, size=1.05, phase=k * 1.3,
                                               start=k, gust=1.3))
    return rs, fx_


def stand_riders(rs, t, black_look=None, white_look=None):
    for r, loc, yy in rs:
        st = dict(PS.STAND)
        if r.name == 'Frost-Black' and black_look:
            st = PS.mix(PS.STAND, dict(PS.STAND, head=black_look[0]), black_look[1])
        if r.name == 'Frost-White' and white_look:
            st = PS.mix(PS.STAND, dict(PS.STAND, head=white_look[0]), white_look[1])
        PS.apply(r, lambda r=r, loc=loc: plant(r, loc, (0, -1, 0)), st)


@shot('O1_eyes', 0.8)
def O1_eyes():
    """intro 1: macro on Frost White's goggles, the sun sliding across the lens, flags soft behind."""
    rs, fx_ = summit_scene()
    cam = Cam(85)
    w = rs[0][0]

    def update(t, final):
        stand_riders(rs, t + 3.0)
        g = w.root.matrix_world @ Vector((0, 0, 0))
        head = g + Vector((0, 0, 4.85))
        u = ease(t / 0.8)
        cp = head + Vector((-6.2 + 0.6 * u, -1.6 + 2.4 * u, 0.35 - 0.25 * u))
        cam.set(cp, head + Vector((0, -0.55, 0.05)), lens=85, focus=(cp - head).length - 0.55, fstop=2.0)
        if final:
            fx_(t + 3.0)
    return cam, knots([0, 0.8], [0, 0.8]), update


@shot('O2_black', 0.75)
def O2_black():
    """intro 2: Frost Black, camera tilting up from his board and boots to the scarf and goggles."""
    rs, fx_ = summit_scene()
    cam = Cam(40)
    b = rs[1][0]

    def update(t, final):
        stand_riders(rs, t + 3.8, black_look=((-4, 0, 25), 0.5 + 0.5 * ramp(t, 0.2, 0.7)))
        g = b.root.matrix_world @ Vector((0, 0, 0))
        u = ease(t / 0.75)
        tgt = g + Vector((0, 0, 0.2 + 4.3 * u))
        cp = g + Vector((-8.5, 2.2 - 1.2 * u, 0.6 + 2.8 * u))
        cam.set(cp, tgt, lens=40, focus=(cp - tgt).length, fstop=2.4)
        if final:
            fx_(t + 3.8)
    return cam, knots([0, 0.75], [0, 0.75]), update


@shot('O3_boards', 0.6)
def O3_boards():
    """intro 3: right down at the snow, both boards' noses close, the two riders standing tall against the flags."""
    rs, fx_ = summit_scene()
    cam = Cam(18)

    def update(t, final):
        stand_riders(rs, t + 4.55)
        u = ease(t / 0.6)
        mid = (rs[0][1] + rs[1][1]) / 2
        cp = mid + Vector((-7.5 + 0.9 * u, 0.4, 0.0))
        cp.z = max(ground(cp.x, cp.y) + 0.5, mid.z + 1.9)
        tgt = mid + Vector((0.6, 0, 1.9))
        cam.set(cp, tgt, lens=14, focus=5.6, fstop=4)
        if final:
            fx_(t + 4.55)
    return cam, knots([0, 0.6], [0, 0.6]), update


@shot('A_top', 1.5)
def A_top():
    """summit hook: both riders on the top, sun between them, spindrift blowing off the ridge, slow push in."""
    rs, fx_ = summit_scene()
    cam = Cam(28)
    tgt = S.P(0, 0, 2.6)

    def update(t, final):
        u = ease(t / 1.5)
        stand_riders(rs, t, black_look=((-4, 0, 70), ramp(t, 0.3, 1.2)))
        cp = tgt + Vector((-18.5 + 3.0 * u, 1.2 * u, -3.4 + 0.7 * u))
        cam.set(cp, S.aim(cp, tgt, 21 - 2 * u), lens=28, focus=(cp - tgt).length, fstop=8)
        if final:
            fx_(t)
    return cam, knots([0, 1.5], [0, 1.5]), update


@shot('P_drop', 2.25)
def P_drop():
    """the push-off: side by side on the edge below the flags, a bounce, a hop forward and they tip into the face;
    the camera follows them over the edge and tilts down the whole drop."""
    rs, fx_ = summit_scene()
    cam = Cam(20)
    riders = [(rs[0][0], -5.2, 0.0), (rs[1][0], -0.4, 0.22)]   # rider, x across the slope, start delay
    S0, VH, HOP, TH, ACC = 3.6, 6.0, 1.4, 0.32, 9.0
    T_GO = 0.55
    up = Vector((0, 0, 1))

    def st(x, t):
        """s along the fall line, height above snow, phase"""
        if t < T_GO:
            return S0, 0.0, 'stand', 0.0
        tau = t - T_GO
        if tau < TH:
            f = tau / TH
            return S0 + VH * tau, HOP * 4 * f * (1 - f), 'air', f
        tau -= TH
        return S0 + VH * TH + VH * tau + 0.5 * ACC * tau * tau, 0.0, 'ride', tau

    def place(r, x, t):
        s, h, ph, f = st(x, t)
        p = S.P(x, s)
        n = S.normal_at(x, s)
        tr = Vector((0, -1, 0))
        if ph == 'stand':
            crouch = ramp(t, T_GO - 0.32, T_GO - 0.04)
            bounce = 0.5 * math.sin(math.pi * ramp(t, 0.05, 0.35))
            spec = PS.mix(PS.mix(PS.STAND, PS.CROUCH, 0.35 * bounce), PS.CROUCH, crouch)
            upv = (n * 0.15 + up * 0.85).normalized()
            PS.apply(r, lambda: plant(r, p, tr), spec)
            return p
        if ph == 'air':
            n0 = S.normal_at(x, S0)
            upv = n0.lerp(n, ease(f)).normalized()
            spec = PS.mix(PS.CROUCH, PS.FLAT, ease(min(1, f * 1.6)) * 0.6)
            PS.apply(r, lambda: (r.place(p + up * (h - 0.05 + 0.17 * f), tr, upv, nose=-8 * math.sin(math.pi * f)),
                                  seat(r, h - 0.025 * (1 - f) + 0.04 * f)), spec)
            return p
        land = 1 - ramp(f, 0.0, 0.35)
        spec = PS.mix(PS.FLAT, PS.CROUCH, 0.75 * land)
        PS.apply(r, lambda: (r.place(p + n * 0.12, tr, n), seat(r, 0.02)), spec)
        return p

    def src_for(x, dly):
        def src(te):
            t = te - dly
            s, h, ph, f = st(x, t)
            if ph != 'ride':
                return None
            p = S.P(x, s); n = S.normal_at(x, s)
            on = max(0.0, 1 - f / 0.25) + 0.25
            return dict(o=tuple(p + Vector((0, 2.0, 0)) + n * 0.2), d=tuple(n * 0.9 + Vector((0, 0.5, 0))), speed=7 + 6 * (1 - min(1, f / 0.25)),
                        spread=0.6, on=on, w=(1, 0, 0), width=1.2, carry=(0, -VH * 0.4, 0))
        return src
    sprays = [fx2.Spray(f'pd{i}', src_for(x, d), 0.6, 2.3, rate=60000, life=(0.5, 1.6), size=(0.004, 0.05), seed=40 + i,
                        ground=gz_arr, mist_scale=1.2, mist_density=0.8) for i, (_, x, d) in enumerate(riders)]

    def update(t, final):
        ps = [place(r, x, t - d) for r, x, d in riders]
        mid = (ps[0] + ps[1]) / 2
        L = 11.0 - 2.0 * ramp(t, 1.0, 2.25)
        lead = min(p_.y for p_ in ps)          # stay ahead of whoever is furthest down, so nobody runs into the lens
        cp = Vector((mid.x - 6.8 + 1.0 * ramp(t, 0.6, 2.25), lead - L, 0))
        cp.z = max(ground(cp.x, cp.y) + 2.2, max(p_.z for p_ in ps) + 0.8)   # above the lip, so its edge never hides them
        tg = mid + Vector((0, 0, 2.4))
        near = min((cp - p_).length for p_ in ps)
        cam.set(cp, tg, lens=20, roll=-7.0, focus=near, fstop=5.6)
        if final:
            fx_(t + 2.0)
            for s_ in sprays:
                emit(s_, t)
    return cam, knots([0, 2.25], [0, 2.25]), update


@shot('B_heli', 2.0)
def B_heli():
    """heli wide: twin S-carves down the face, tracks behind them, camera flying with them."""
    sA = 430.0
    x0 = float(T.line_x(sA))
    S.base(fine=(x0 - 150, x0 + 150, -sA - 140, -sA + 260))
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    pw = Carve(sA, 42, off=-7, A=11, lam=2 * math.pi * 24, ph=0.0)
    pb = Carve(sA - 11, 42, off=9, A=11, lam=2 * math.pi * 24, ph=1.6)
    cam = Cam(50)
    sw = fx2.Spray('sw', carve_source(pw), -0.8, 2.1, rate=40000, seed=1, ground=gz_arr, mist_scale=1.6, mist_rate=6, mist_life=1.3)
    sb = fx2.Spray('sb', carve_source(pb), -0.8, 2.1, rate=40000, seed=2, ground=gz_arr, mist_scale=1.6, mist_rate=6, mist_life=1.3)
    tmat = None

    def update(t, final):
        for r, pth in ((w, pw), (b, pb)):
            p, tr, n, roll, sp = pth.state(t)
            place_carve(r, p, tr, n, roll)
        a = pw.pos(pw.s_at(t)); c = pb.pos(pb.s_at(t))
        tgt = (a + c) / 2 + Vector((0, 0, 1.5))
        cp = tgt + Vector((-36, -52, 32))
        cp.z = max(cp.z, ground(cp.x, cp.y) + 25)
        cam.set(cp, tgt, lens=55)
        if final:
            for pth, nm in ((pw, 'tw'), (pb, 'tb')):
                ss = np.arange(pth.s0 - 260, pth.s_at(t) - 1.0, 1.5)
                TRANS.append(fx.track(nm, [tuple(pth.pos(s)) for s in ss], width=1.3))
            TRANS.extend(course_gates(pw, pw.s0 - 120, pw.s_at(t) + 220, 'Bw', t, col='red'))
            TRANS.extend(course_gates(pb, pb.s0 - 120, pb.s_at(t) + 220, 'Bb', t, col='blue'))
            emit(sw, t); emit(sb, t)
    return cam, knots([0, 2.0], [0, 2.0]), update


@shot('C_fpv', 1.75)
def C_fpv():
    """FPV chase: drone low behind Frost White, banking with each carve, Frost Black weaving ahead."""
    s0 = 600.0
    x0 = float(T.line_x(s0))
    S.base(fine=(x0 - 120, x0 + 120, -s0 - 160, -s0 + 40))
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    pw = Carve(s0, 46, off=0, A=7, lam=95, ph=0.4)
    pb = Carve(s0 + 30, 46, off=6, A=8, lam=95, ph=0.4 + math.pi)
    cam = Cam(22)
    sw = fx2.Spray('sw', carve_source(pw, gain=1.2), -0.8, 1.9, rate=60000, seed=3, ground=gz_arr, mist_scale=1.4, mist_rate=8, mist_life=1.3)
    sb = fx2.Spray('sb', carve_source(pb), -0.8, 1.9, rate=40000, seed=4, ground=gz_arr, mist_scale=1.4, mist_rate=8, mist_life=1.3)

    def update(t, final):
        for r, pth in ((w, pw), (b, pb)):
            p, tr, n, roll, sp = pth.state(t)
            place_carve(r, p, tr, n, roll)
        p, tr, n, roll, sp = pw.state(t)
        # drone sits on the rider's path 12 units back (so it follows the S), smoothed by sampling
        sb_ = pw.s_at(t) - 12
        q = sum((Carve(pw.s0, pw.v, pw.off, pw.A * 0.6, pw.lam, pw.ph).pos(sb_ + k) for k in (-2, 0, 2)), Vector()) / 3
        cp = q + n * 4.2
        cp.z = max(cp.z, ground(cp.x, cp.y) + 2.5)
        tg = p + tr * 9 + n * 1.4
        cam.set(cp, tg, lens=22, roll=-0.35 * roll, focus=(cp - p).length, fstop=2.8)
        if final:
            for pth, nm in ((pw, 'tw'), (pb, 'tb')):
                ss = np.arange(pth.s0 - 200, pth.s_at(t) - 1.2, 0.8)
                TRANS.append(fx.track(nm, [tuple(pth.pos(s)) for s in ss], width=1.1))
            TRANS.extend(course_gates(pw, pw.s0 - 30, pw.s_at(t) + 160, 'Cw', t, col='red'))
            TRANS.extend(course_gates(pb, pb.s0 - 30, pb.s_at(t) + 160, 'Cb', t, col='blue'))
            emit(sw, t); emit(sb, t)
    return cam, knots([0, 1.75], [0, 1.75]), update


@shot('D_slash', 2.25)
def D_slash():
    """toeside slash with a hand on the snow, backlit spray wall, speed ramp into slow motion."""
    s0 = 800.0
    x0 = float(T.line_x(s0)) + 4
    S.base(fine=(x0 - 120, x0 + 120, -s0 - 160, -s0 + 120))
    n = S.normal_at(x0, s0)
    sunv = W.sun_vector(S.SUN['elev'], S.SUN['rot'])
    sh = Vector((sunv.x, sunv.y, 0)).normalized()
    side = (sh - n * sh.dot(n)).normalized()
    tr0 = side.cross(n).normalized()
    R = S.P(x0, s0, -0.4)
    b = new_rider('Frost-Black')
    cam = Cam(30)
    TS = 0.85   # scene time of the slash peak

    def path(T_):
        """integrate: straight approach at 42, then the board swings 70 deg across and slows."""
        steps = 60
        pos = R - tr0 * 42 * TS
        ang = 0.0
        tt = 0.0
        dt = T_ / steps if T_ > 0 else 0
        for i in range(steps):
            tt = i * dt
            a = 70 * ramp(tt, TS - 0.25, TS + 0.35)
            v = 42 - 30 * ramp(tt, TS - 0.15, TS + 0.6)
            d = Matrix.Rotation(math.radians(a), 3, n) @ tr0
            pos = pos + d * v * dt
            ang = a
        a = 70 * ramp(T_, TS - 0.25, TS + 0.35)
        d = (Matrix.Rotation(math.radians(a), 3, n) @ tr0).normalized()
        v = 42 - 30 * ramp(T_, TS - 0.15, TS + 0.6)
        p = Vector((pos.x, pos.y, ground(pos.x, pos.y)))
        roll = 44 * ramp(T_, TS - 0.3, TS) * (1 - 0.35 * ramp(T_, TS + 0.5, TS + 0.9))
        return p, d, v, roll

    def src(te):
        p, d, v, roll = path(te)
        on = min(1.0, max(0.0, (roll - 12) / 24)) * (0.4 + 0.6 * min(1, v / 30))
        if on <= 0:
            return None
        sd = n.cross(d).normalized()
        dd = sd * 0.9 + n * 0.75 - d * 0.1
        return dict(o=tuple(p - d * 1.0 + n * 0.2 - sd * 0.2), d=tuple(dd), speed=17 + v * 0.3, spread=0.4, on=on,
                    w=tuple(d), width=3.6, carry=tuple(d * v * 0.4))
    sp = fx2.Spray('slash', src, 0.0, 1.5, rate=140000, life=(0.6, 2.0), size=(0.004, 0.09), seed=7, ground=gz_arr,
                   mist_scale=1.6, mist_density=1.1)
    cpos = R - sh * 15 + tr0 * 4
    cpos = S.P(cpos.x, -cpos.y, 1.6)
    look = R + Vector((0, 0, 2.6)) + sh * 2.5

    def update(T_, final):
        p, d, v, roll = path(T_)
        place_carve(b, p, d, n, roll)
        tg = look * 0.6 + (p + Vector((0, 0, 2.5))) * 0.4
        cam.set(cpos, tg, lens=30, focus=(cpos - p).length, fstop=4)
        if final:
            # the slash leaves a wide fan-shaped scrape behind the board
            tt = np.arange(0.0, max(0.0, T_ - 0.03), 0.02)
            if len(tt) > 2:
                pts = [tuple(path(x)[0]) for x in tt]
                TRANS.append(fx.track('tslash', pts, width=[1.2 + 1.6 * ramp(x, TS - 0.2, TS + 0.3) for x in tt], berm=1.6))
            emit(sp, T_)
    return cam, knots([0, 0.75, 2.25], [0, 0.75, 1.3]), update


@shot('E_kicker', 3.0)
def E_kicker():
    """kicker: approach, pop, method grab with a 540, slow-motion orbit at the peak, landing in a powder burst."""
    s0 = 420.0
    x0 = float(T.line_x(s0))
    mat = S.base(fine=(x0 - 120, x0 + 120, -s0 - 140, -s0 + 120))
    n = S.normal_at(x0, s0)
    tr = S.travel_at(s0)
    side = n.cross(tr).normalized()
    up = Vector((0, 0, 1))
    base = S.P(x0, s0 - 14, -0.6)
    k, lip = fx.kicker('K1', base, tr, n, length=15, width=12, height=5.5, mat=mat)
    w = new_rider('Frost-White')
    M = PS.METHOD(w)
    cam = Cam(30)
    V = 40.0
    rampv = lambda u: base + tr * (15 * u) + n * (5.5 * max(u, 0) ** 1.8 + 0.6)
    tang = (tr * 15 + n * 9.9).normalized()
    t_lip = (18 + 16) / V
    air = Air(rampv(1.0), tang * V)
    t_land = t_lip + air.t_land
    apex_tau = max(0.05, min(air.t_land, (air.v0.z / 30.0)))
    apex = air.pos(apex_tau * 0.9)

    def state(T_):
        if T_ < t_lip:
            dist = V * T_ - 18
            if dist < 0:
                p = base + tr * dist + n * 0.6; nn = n; d = tr
            else:
                u = min(1.0, dist / 16)
                p = rampv(u); d = (rampv(min(1, u + 0.02)) - rampv(max(0, u - 0.02))).normalized(); nn = d.cross(tr).cross(d) if False else (n * 0.6 + up * 0.0 + (d.cross(side)).normalized() * -0.4).normalized()
                nn = side.cross(d).normalized() * -1 if side.cross(d).dot(n) < 0 else side.cross(d).normalized()
            return p, d, nn, 0.0, 'ride', 0.0
        tau = T_ - t_lip
        if tau < air.t_land:
            p = air.pos(tau); f = tau / air.t_land
            spin = 540 * ease(min(1, (f - 0.05) / 0.85))
            nn = (up * 0.75 + n * 0.25).normalized()
            k1 = ease(tau / 0.22)
            nn = (LIPN[0] * (1 - k1) + nn * k1).normalized()
            pl = air.pos(air.t_land)
            k2 = ease((f - 0.75) / 0.25)
            nn = (nn * (1 - k2) + S.normal_at(pl.x, -pl.y) * k2).normalized()
            return p, tr, nn, spin, 'air', f
        dt = tau - air.t_land
        p0 = air.pos(air.t_land)
        p = p0 + tr * (V * 0.9 * dt)
        p = Vector((p.x, p.y, ground(p.x, p.y)))
        return p, tr, S.normal_at(p.x, -p.y), 540, 'land', dt
    LIPN = [Vector((0, 0, 1))]
    LIPN[0] = state(t_lip - 1e-3)[2]

    def src_land(te):
        tau = te - t_land
        if tau < 0 or tau > 0.45:
            return None
        p, d, nn, *_ = state(te)
        on = (1 - tau / 0.45) ** 0.8
        return dict(o=tuple(p + nn * 0.2), d=tuple(nn * 0.8 + side * 0.5 - tr * 0.2), speed=16, spread=0.7, on=on,
                    w=tuple(side), width=2.4, carry=tuple(tr * 9))
    def src_lip(te):
        if te < t_lip - 0.05 or te > t_lip + 0.12:
            return None
        return dict(o=tuple(rampv(1.0)), d=tuple(tang + n * 0.3), speed=14, spread=0.5, on=0.6, w=tuple(side), width=2.0,
                    carry=tuple(tang * 18))
    sl = fx2.Spray('land', src_land, t_land - 0.01, t_land + 0.5, rate=150000, life=(0.6, 2.0), size=(0.004, 0.08), seed=8,
                   ground=gz_arr, mist_scale=1.1, mist_density=0.7)
    sk = fx2.Spray('lip', src_lip, t_lip - 0.06, t_lip + 0.13, rate=160000, life=(0.6, 1.6), size=(0.004, 0.066), seed=9,
                   ground=gz_arr, mist_scale=1.0, mist_density=0.6)

    def update(T_, final):
        p, d, nn, spin, phase, f = state(T_)
        if phase == 'ride':
            sp = PS.mix(PS.FLAT, PS.CROUCH, ramp(T_, t_lip - 0.35, t_lip - 0.05))
            PS.apply(w, lambda: w.place(p + nn * 0.1, d, nn), sp)
        elif phase == 'air':
            g = ramp(f, 0.12, 0.3) * (1 - ramp(f, 0.58, 0.84))
            sp = PS.mix(PS.mix(PS.CROUCH, PS.FLAT, ramp(f, 0, 0.15)), M, g)
            sp = PS.mix(sp, PS.CROUCH, ramp(f, 0.6, 0.92))
            PS.apply(w, lambda: w.place(p, tr, nn, spin=spin, roll=-8 * g), sp)
        else:
            sp = PS.mix(PS.CROUCH, PS.FLAT, ramp(f, 0.18, 0.6))
            PS.apply(w, lambda: w.place(p + nn * 0.1, d, nn, spin=180), sp)
        # orbit around the apex while the rider is up, then hold and pan for the landing
        th = math.radians(-15 + 55 * ramp(T_, t_lip - 0.3, t_land))
        R = 17.0
        off = (-side * math.cos(th) - tr * math.sin(th)) * R
        # drone flies alongside: orbit centred on the rider (blend from the apex before take-off)
        ctr = apex * (1 - ramp(T_, t_lip - 0.4, t_lip + 0.1)) + p * ramp(T_, t_lip - 0.4, t_lip + 0.1)
        lift = ramp(T_, t_land - 0.35, t_land + 0.15)
        cp = ctr + off * (1 + 0.25 * lift) + up * (-3.5 + 6.0 * lift)
        cp.z = max(cp.z, ground(cp.x, cp.y) + 1.5 + 2.0 * lift)
        tg = p + up * (1.5 - 0.6 * lift)
        cam.set(cp, tg, lens=30, roll=6, focus=(cp - p).length, fstop=5.6)
        if final:
            emit(sk, T_); emit(sl, T_)
    tk = t_lip
    return cam, knots([0, 0.8, 2.4, 3.0], [0, tk - 0.05, tk + air.t_land * 0.72, t_land + 0.28]), update


@shot('F_cliff', 2.25)
def F_cliff():
    """Yellow Band: the drone follows Frost Black to the lip, he front-flips off the rock band into the void."""
    s0 = T.CLIFF_S
    x0 = float(T.line_x(s0)) + 10
    S.base(fine=(x0 - 120, x0 + 120, -s0 - 160, -s0 + 100))
    top = S.P(x0, s0 - 6)
    tr = S.travel_at(s0)
    up = Vector((0, 0, 1))
    th = Vector((tr.x, tr.y, 0)).normalized()
    sd = Vector((-th.y, th.x, 0))
    b = new_rider('Frost-Black')
    I = PS.INDY(b)
    cam = Cam(20)
    V = 34.0
    t_lip = 1.0
    air = Air(top + up * 0.3, th * V + up * 9.0)

    def state(T_):
        if T_ < t_lip:
            q = top - th * V * (t_lip - T_)
            p = Vector((q.x, q.y, ground(q.x, q.y)))
            return p, (top - p).normalized() if (top - p).length > 0.1 else th, S.normal_at(p.x, -p.y), 0.0, 'ride', 0
        tau = T_ - t_lip
        f = min(1.0, tau / 0.95)
        return air.pos(tau), th, up, -360 * ease(f), 'air', f

    def src_lip(te):
        if te < t_lip - 0.08 or te > t_lip + 0.1:
            return None
        return dict(o=tuple(top + up * 0.2), d=tuple(th * 0.6 + up * 0.6 - sd * 0.4), speed=12, spread=0.45, on=0.8, w=tuple(sd), width=2.2,
                    carry=tuple(th * 7))
    def src_trail(te):
        if te < t_lip:
            p, d, nn, *_ = state(te)
            return dict(o=tuple(p - d * 1.2 + nn * 0.1), d=tuple(nn + sd * 0.3 - d * 0.3), speed=7, spread=0.5, on=0.5,
                        w=tuple(d), width=1.5, carry=tuple(d * 16))
        if te < t_lip + 0.3:
            p = air.pos(te - t_lip)
            return dict(o=tuple(p), d=(0, 0, -1), speed=2, spread=0.8, on=0.12 * (1 - (te - t_lip) / 0.3), carry=tuple(air.vel(te - t_lip) * 0.5))
        return None
    s1 = fx2.Spray('lip', src_lip, t_lip - 0.09, t_lip + 0.11, rate=160000, life=(0.8, 2.0), size=(0.004, 0.077), seed=11,
                   ground=gz_arr, mist_scale=1.2, mist_density=0.7)
    s2 = fx2.Spray('trail', src_trail, 0.0, t_lip + 0.7, rate=40000, life=(0.6, 1.8), size=(0.004, 0.05), seed=12,
                   ground=gz_arr, mist=False)

    def update(T_, final):
        p, d, nn, nose, phase, f = state(T_)
        if phase == 'ride':
            sp = PS.mix(PS.FLAT, PS.CROUCH, ramp(T_, t_lip - 0.35, t_lip - 0.05))
            PS.apply(b, lambda: b.place(p + nn * 0.15, d, nn), sp)
        else:
            g = ramp(f, 0.1, 0.3) * (1 - ramp(f, 0.58, 0.88))
            sp = PS.mix(PS.mix(PS.CROUCH, PS.FLAT, ramp(f, 0, 0.1)), I, g)
            sp = PS.mix(sp, PS.LAYOUT, ramp(f, 0.6, 0.95))
            n_lip = S.normal_at(top.x, -top.y); kk = ease(f * 0.95 / 0.25)
            upb = (n_lip * (1 - kk) + up * kk).normalized()
            PS.apply(b, lambda: b.place(p, th, upb, nose=nose), sp)
        u = ramp(T_, t_lip - 0.25, t_lip + 0.05)
        rider_back = top - th * (V * max(0.0, t_lip - T_) + 9) + up * 4.0 + sd * 3.0
        hold = top - th * 7 + up * 4.5 + sd * 3.5
        if T_ < t_lip:
            cp = rider_back
        else:
            # the drone dives off the lip with him and keeps the whole flip in frame
            tau_c = T_ - t_lip
            cp = air.pos(tau_c) - th * 9.0 + up * (4.3 + 2.0 * tau_c) + sd * 3.0
        cp = cp + sd * 3.0 * ramp(T_, t_lip - 0.3, t_lip + 0.2)
        cp.z = max(cp.z, ground(cp.x, cp.y) + 2.0)
        tg = p + up * 1.0
        cam.set(cp, tg, lens=20, roll=-4, focus=(cp - p).length, fstop=8)
        if final:
            emit(s1, T_); emit(s2, T_)
    return cam, knots([0, 0.85, 1.9, 2.25], [0.25, t_lip - 0.05, t_lip + 0.6, t_lip + 1.15]), update


@shot('G_gap', 2.0)
def G_gap():
    """the gap, from inside the blue ice: both riders fly over the slot, snow falling off their boards toward the lens."""
    s0 = T.GAP_S
    x0 = float(T.line_x(s0))
    S.base(fine=(x0 - 90, x0 + 90, -s0 - 90, -s0 + 90), plume=False)
    tr = S.travel_at(s0)
    up = Vector((0, 0, 1))
    th = Vector((tr.x, tr.y, 0)).normalized()
    sd = Vector((-th.y, th.x, 0))
    lip = S.P(x0, s0 - 13)
    lipz = lip.z
    xs, ys = np.meshgrid(np.linspace(x0 - 4, x0 + 4, 33), np.linspace(-s0 - 6, -s0 + 6, 49))
    zz = T.H(xs, ys); i = np.argmin(zz)
    cpos = Vector((xs.ravel()[i], ys.ravel()[i], lipz - 16.0))
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    Mw = PS.METHOD(w); Ib = PS.INDY(b)
    cam = Cam(17)
    riders = []
    for r, off, tl, vz, sp, G_ in ((w, -4.0, 0.55, 11.0, 0, Mw), (b, 4.5, 0.8, 13.0, 25, Ib)):
        p0 = S.P(x0 + off, s0 - 13, 0.3)
        riders.append((r, Air(p0, th * 38 + up * vz), tl, off, sp, G_, p0))

    def make_src(a, tl):
        def src(te):
            if te < tl - 0.06:
                return None
            if te < tl + 0.08:
                return dict(o=tuple(a.p0), d=tuple(th * 0.5 + up * 0.8), speed=11, spread=0.5, on=0.8, w=tuple(sd), width=2.4,
                            carry=tuple(th * 9))
            tau = te - tl
            if tau > 0.2:
                return None
            return dict(o=tuple(a.pos(tau) - up * 0.4), d=(0, 0, -1), speed=1.5, spread=1.4, on=0.2 * (1 - tau / 0.2),
                        carry=tuple(a.vel(tau) * 0.7))
        return src
    sprays = [fx2.Spray(f'gs{k}', make_src(a, tl), tl - 0.07, tl + 1.0, rate=35000, life=(0.8, 2.2), size=(0.004, 0.05),
                        seed=20 + k, ground=gz_arr, mist_scale=0.7, mist_density=0.35)
              for k, (r, a, tl, off, sp, G_, p0) in enumerate(riders)]

    def update(T_, final):
        for r, a, tl, off, sp, G_, p0 in riders:
            tau = T_ - tl
            if tau < 0:
                q = p0 - th * 38 * (-tau)
                p = Vector((q.x, q.y, ground(q.x, q.y) + 0.2))
                PS.apply(r, lambda r=r, p=p: r.place(p, th, S.normal_at(p.x, -p.y)), PS.CROUCH)
            else:
                f = tau / max(a.t_land, 0.5)
                g = ramp(f, 0.08, 0.25)
                n0 = S.normal_at(p0.x, -p0.y); kk = ease(tau / 0.25); upb = (n0 * (1 - kk) + up * kk).normalized()
                PS.apply(r, lambda r=r, a=a, tau=tau, sp=sp, g=g, upb=upb: r.place(a.pos(tau), th, upb, spin=sp * g, roll=8 * g),
                         PS.mix(PS.CROUCH, G_, g))
        mid = (riders[0][1].pos(max(0, T_ - riders[0][2])) + riders[1][1].pos(max(0, T_ - riders[1][2]))) / 2
        tg = Vector((x0, -s0, lipz)) + up * 6 + (mid - Vector((x0, -s0, lipz))) * 0.25
        cam.set(cpos, tg, lens=15, focus=max(8.0, (cpos - mid).length), fstop=4.0)
        if final:
            for s_ in sprays:
                emit(s_, T_)
    return cam, knots([0, 0.45, 1.6, 2.0], [0.35, 0.75, 1.3, 1.65]), update


@shot('H_cross', 2.75)
def H_cross():
    """the cross: twin kickers, the riders cross in mid-air in slow motion, a method and a laid-out backflip."""
    s0 = 2150.0
    x0 = float(T.line_x(s0))
    mat = S.base(fine=(x0 - 140, x0 + 140, -s0 - 140, -s0 + 120))
    n = S.normal_at(x0, s0)
    tr = S.travel_at(s0)
    side = n.cross(tr).normalized()
    up = Vector((0, 0, 1))
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    Mw = PS.METHOD(w)
    cam = Cam(32)
    V = 38.0
    kk = []
    HK = (4.5, 10.0)   # Black's kicker is taller so he crosses above White
    for sg, hk in zip((-1, 1), HK):
        d = (tr - side * sg * 0.32).normalized()
        q = S.P(x0, s0 - 16) + side * sg * 12
        base = S.P(q.x, -q.y, -0.6)
        k, lip = fx.kicker(f'K{sg}', base, d, n, length=14, width=10, height=hk, mat=mat)
        tang = (d * 14 + n * hk * 1.8).normalized()
        kk.append((base, d, lip, tang))
    t_lip = 0.75
    airs = []
    for (base, d, lip, tang), vb in zip(kk, (V, V)):
        airs.append(Air(lip + n * 0.5, tang * vb))
    cross = (airs[0].pos(0.75) + airs[1].pos(0.75)) / 2

    global RSTATE
    def rstate(i, T_):
        base, d, lip, tang = kk[i]
        a = airs[i]
        if T_ < t_lip:
            dist = V * T_ - V * t_lip + 14
            if dist < 0:
                p = base + d * dist + n * 0.6; return p, d, n, 'ride', 0
            u = dist / 14.0
            p = base + d * (14 * u) + n * (HK[i] * u ** 1.8 + 0.6)
            return p, d, n, 'ride', 0
        tau = T_ - t_lip
        return a.pos(tau), d, (up * 0.8 + n * 0.2).normalized(), 'air', tau / a.t_land

    def mk(i):
        def src(te):
            base, d, lip, tang = kk[i]
            if t_lip - 0.06 < te < t_lip + 0.1:
                return dict(o=tuple(lip + n * 0.3), d=tuple(tang + n * 0.5), speed=6, spread=0.8, on=0.04, w=tuple(side), width=2.0,
                            carry=tuple(tang * 30))
            if False and t_lip + 0.1 <= te < t_lip + 0.25:
                # a few chunks shaken off the board just after take-off, no long trail
                tau = te - t_lip
                return dict(o=tuple(airs[i].pos(tau) - up * 0.4), d=(0, 0, -1), speed=1.5, spread=1.4, on=0.3 * (1 - (tau - 0.1) / 0.15),
                            carry=tuple(airs[i].vel(tau) * 0.96))
            return None
        return src
    RSTATE = rstate
    sprays = [fx2.Spray(f'cs{i}', mk(i), t_lip - 0.07, t_lip + 1.0, rate=70000, life=(0.8, 2.0), size=(0.004, 0.066), seed=30 + i,
                        ground=gz_arr, mist_scale=1.0, mist_density=0.9) for i in (0, 1)]

    def update(T_, final):
        for i, (r, kind) in enumerate(((w, 'method'), (b, 'flip'))):
            p, d, nn, ph, f = rstate(i, T_)
            if ph == 'ride':
                sp = PS.mix(PS.FLAT, PS.CROUCH, ramp(T_, t_lip - 0.3, t_lip - 0.05))
                PS.apply(r, lambda r=r, p=p, d=d, nn=nn: r.place(p + nn * 0.1, d, nn), sp)
                continue
            if kind == 'method':
                g = ramp(f, 0.12, 0.3) * (1 - ramp(f, 0.75, 0.92))
                sp = PS.mix(PS.mix(PS.CROUCH, PS.FLAT, ramp(f, 0, 0.12)), Mw, g)
                PS.apply(r, lambda r=r, p=p, d=d, nn=nn, f=f: r.place(p, d, nn, spin=360 * ease(min(1, f / 0.9))), sp)
            else:
                g = ramp(f, 0.1, 0.3) * (1 - ramp(f, 0.8, 0.95))
                sp = PS.mix(PS.mix(PS.CROUCH, PS.FLAT, ramp(f, 0, 0.1)), PS.LAYOUT, g)
                PS.apply(r, lambda r=r, p=p, d=d, nn=nn, f=f: r.place(p, d, nn, nose=360 * ease(min(1, f / 0.9))), sp)
        u = ramp(T_, 0.0, 2.2)
        mid = (rstate(0, T_)[0] + rstate(1, T_)[0]) / 2
        cp = cross - side * 30 + up * (3.0 - 6.0 * u) + tr * (-10 + 16 * u)
        cp.z = max(cp.z, ground(cp.x, cp.y) + 2.0)
        tg = mid * 0.75 + (cross + up * 1.8) * 0.25
        cam.set(cp, tg, lens=30, focus=(cp - mid).length, fstop=8)
        if final:
            for i, (base, d, lip, tang) in enumerate(kk):
                sd = n.cross(d).normalized()
                for j, sg in enumerate((-1, 1)):
                    q = lip - d * 2.0 + sd * sg * 7.5
                    q = Vector((q.x, q.y, ground(q.x, q.y)))
                    TRANS.extend(fx3.pole_flag(f'Hf{i}{j}', q, T_, color=('red', 'blue')[i], height=HK[i] + 6.5, phase=i * 1.7 + j))
            for s_ in sprays:
                emit(s_, T_)
    return cam, knots([0, 0.5, 1.0, 2.1, 2.75], [0.3, t_lip - 0.03, t_lip + 0.45, t_lip + 0.95, t_lip + 1.5]), update


CS = T.CAMP_S
CX = float(T.line_x(CS))
S_STOP = CS - 36.0


def cpt(dx, s, dz=0.0):
    """camp point: dx across from the camp centre line, s down the face"""
    return S.P(CX + dx, s, dz)


def camp_scene(fine):
    """Everest Base Camp on the moraine: expedition dome tents, a puja altar with its mast and lungta strings radiating out,
    boulders, the painted sign rock. returns a per-frame fx call for the waving cloth."""
    S.base(fine=fine)
    cols = [(0.62, 0.18, 0.01), (0.55, 0.38, 0.01), (0.42, 0.03, 0.02), (0.62, 0.18, 0.01), (0.05, 0.20, 0.06), (0.55, 0.38, 0.01),
            (0.08, 0.10, 0.32)]
    SS = S_STOP
    spots = [(-16, SS - 6), (12, SS + 7), (-9.5, SS + 13), (10, SS + 19), (-10.5, SS - 16), (10.5, SS - 24), (-11, SS - 36), (11, SS - 46),
             (-18, SS - 20), (17, SS - 30), (-28, SS - 8), (26, SS - 8),
             (-24, CS - 12), (-13, CS - 2), (23, CS - 10), (14, CS + 2), (31, CS - 4), (25, CS + 16), (-5, CS + 14), (6, CS + 22),
             (-38, CS + 2), (40, CS - 20), (-46, CS - 30), (48, CS + 8), (-33, CS + 24), (36, CS + 28), (0, CS + 38), (-18, CS + 40),
             (20, CS + 44)]
    rng = np.random.RandomState(11)
    tents = []
    for k, (dx, s) in enumerate(spots):
        p = cpt(dx + rng.uniform(-1.5, 1.5), s + rng.uniform(-1.5, 1.5), 0.0)
        tents.append((p, rng.uniform(0, 6.28), cols[k % len(cols)], k))
    for p, hd, col, k in tents:
        fx3.dome_tent(f'tent{k}', p, hd, r=4.4, h=3.4, rgb=col, seed=k)
    rk = fx3.plain_mat('Moraine', (0.30, 0.28, 0.27), 0.9)
    for k, (dx, s, n, sp) in enumerate(((-30, CS - 40, 40, (30, 25)), (34, CS - 36, 40, (30, 25)), (0, CS + 20, 50, (60, 30)),
                                        (-60, CS - 5, 30, (20, 40)), (62, CS, 30, (20, 40)))):
        fx3.rocks(f'mor{k}', cpt(dx, s), n, sp, ground, seed=20 + k, size=(0.3, 2.6), mat=rk,
                  keep=lambda x, y: not (abs(x - CX) < 16 and S_STOP - 300 < -y < S_STOP + 30))
    # puja altar: a stone chorten with a mast, strings out to stakes and tents
    alt = cpt(13.0, S_STOP - 4.0, -0.2)
    fx3.cairn('puja', alt, h=3.2, r=2.6, seed=7)
    _, top = fx3.pole('pujamast', alt, 13.0, radius=0.14, mat=fx3.plain_mat('Mast', (0.35, 0.24, 0.14), 0.8), tilt=(0.3, -0.2, 0))
    ends = []
    for k, (dx, s, dz) in enumerate(((-6, S_STOP - 26, 2.5), (30, S_STOP - 22, 2.5), (34, S_STOP + 8, 3.0), (24, S_STOP + 22, 3.4),
                                     (2, S_STOP - 30, 2.5), (40, S_STOP - 8, 2.5))):
        ends.append(cpt(dx, s, dz))
    # sign rock by the way in
    sg = cpt(-21.0, S_STOP + 3.0, 0.4)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=sg)
    rock = bpy.context.active_object; rock.name = 'SignRock'
    rr = np.random.RandomState(9)
    for v in rock.data.vertices:
        v.co *= 1 + 0.12 * rr.uniform(-1, 1)
    rock.scale = (3.0, 1.8, 1.9); rock.data.materials.append(fx3.plain_mat('SignRockMat', (0.26, 0.24, 0.22), 0.85))
    bpy.ops.object.shade_smooth()
    cu = bpy.data.curves.new('SignText', 'FONT'); cu.body = 'EVEREST BASE CAMP\n5364m'; cu.align_x = 'CENTER'; cu.size = 0.62
    cu.extrude = 0.02; cu.space_line = 0.9
    tx = bpy.data.objects.new('SignText', cu); bpy.context.scene.collection.objects.link(tx)
    tx.location = sg + Vector((0.3, -2.12, 0.55)); tx.rotation_euler = (math.radians(84), 0, 0)
    tx.data.materials.append(fx3.plain_mat('SignPaint', (0.42, 0.012, 0.01), 0.6))

    def fx_(t):
        for k, q in enumerate(ends):
            TRANS.extend(fx3.prayer_string(f'camplung{k}', top + Vector((0, 0, -0.4 * k)), q, t, sag=0.06, size=1.1, phase=k * 0.9,
                                           start=k, gust=1.1))
    return fx_


@shot('J_arrive', 2.25)
def J_arrive():
    """arrival: down off the last slope onto the camp flats, straight at a low camera between the tents, then both throw a
    heelside stop together and a wall of snow rolls at the lens."""
    fx_ = camp_scene((CX - 70, CX + 70, -CS - 60, -CS + 140))
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    lanes = ((w, -3.4, 0.0), (b, 3.4, 0.12))
    V0, TB, DB = 30.0, 1.05, 0.85
    up = Vector((0, 0, 1))

    def path(t):
        if t < TB:
            return S_STOP - V0 * (TB + DB / 2) + V0 * t, V0, 0.0
        tau = min(t - TB, DB)
        s = S_STOP - V0 * DB / 2 + V0 * tau - 0.5 * (V0 / DB) * tau * tau
        return s, V0 * (1 - tau / DB), tau / DB

    def place(r, dx, t):
        s, v, f = path(t)
        p = cpt(dx, s)
        n = S.normal_at(p.x, -p.y)
        yaw = 90 * ease(min(1, f / 0.55))
        tr = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Vector((0, -1, 0))
        dig = math.sin(math.pi * min(1, f / 0.9)) if f > 0 else 0.0
        roll = -34 * dig
        settle = ramp(f, 0.75, 1.0)
        spec = PS.mix(PS.mix(PS.FLAT, PS.HEEL, dig), PS.STAND, settle)
        lift = 0.12 + 0.4 * abs(math.sin(math.radians(roll)))
        PS.apply(r, lambda: (r.place(p + n * lift, tr, n, roll=roll), seat(r, -0.03, ramp(f, 0.55, 0.95))), spec)
        return p

    def src_for(dx, dly):
        def src(te):
            s, v, f = path(te - dly)
            if f <= 0 or f > 0.88:
                return None
            p = cpt(dx, s)
            on = math.sin(math.pi * min(1, f / 0.88))
            return dict(o=tuple(p + Vector((0, 1.0, 0.3))), d=(0.45 * math.copysign(1, dx), -1.0, 0.55), speed=8 + 11 * on, spread=0.45, on=on,
                        w=(1, 0, 0), width=4.2, carry=(0, -v * 0.6, 0))
        return src
    sprays = [fx2.Spray(f'stop{i}', src_for(dx, d), 1.0, 2.2, rate=30000, life=(0.45, 1.0), size=(0.004, 0.07), seed=60 + i,
                        ground=gz_arr, drag=(0.6, 3.5), mist_scale=1.3, mist_density=0.55) for i, (_, dx, d) in enumerate(lanes)]
    cp0 = cpt(-1.5, S_STOP + 15.0, 1.5)

    def update(t, final):
        ps = [place(r, dx, t - d) for r, dx, d in lanes]
        mid = (ps[0] + ps[1]) / 2
        cp = cp0 + Vector((0, -2.0 * ramp(t, 1.0, 2.25), 0.5 * ramp(t, 1.0, 2.25)))
        tg = mid + Vector((0, 0, 2.6))
        cam.set(cp, tg, lens=32, roll=2.0, focus=(cp - mid).length, fstop=4)
        if final:
            fx_(t)
            tr_ = []
            for (r, dx, d) in lanes:
                ss_ = np.arange(S_STOP - 260, path(t - d)[0] - 1.0, 1.2)
                if len(ss_) > 2:
                    TRANS.append(fx.track(f'jt{dx}', [tuple(cpt(dx, x)) for x in ss_], width=1.3))
            for s_ in sprays:
                emit(s_, t)
    cam = Cam(30)
    return cam, knots([0, 0.9, 1.8, 2.25], [0, 0.95, 1.55, 2.25]), update


def camp_pair():
    """the two riders face to face at the stop, boards side by side: White on the left (looking up the face)."""
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    pw = cpt(-2.4, S_STOP, -0.15); pb = cpt(2.4, S_STOP, -0.15)
    return w, b, pw, pb


@shot('K_five', 2.25)
def K_five():
    """close-up: they look at each other, grin through the goggles, a high-five, slow motion at the slap, glove snow puffs off."""
    fx_ = camp_scene((CX - 70, CX + 70, -CS - 60, -CS + 140))
    w, b, pw, pb = camp_pair()
    up = Vector((0, 0, 1))
    TS = 1.15

    rt = math.sqrt(0.5)
    tw, tb = Vector((-rt, rt, 0)), Vector((-rt, -rt, 0))   # chests open toward the camera, turned to each other

    def update(t, final):
        look = ramp(t, 0.1, 0.5)
        lean = ramp(t, 0.55, TS) * (1 - 0.6 * ramp(t, TS + 0.25, 2.0))
        sw_w = dict(PS.STAND, torso=(4 + 10 * lean, 3, 12 - 4 * look), head=(-8 + 4 * look, 0, 28 - 70 * look))
        sw_b = dict(PS.STAND, torso=(4 + 10 * lean, -3, 12 - 4 * look), head=(-8 + 4 * look, 0, 28 + 14 * look))
        PS.apply(w, lambda: plant(w, pw, tw), sw_w)
        PS.apply(b, lambda: plant(b, pb, tb), sw_b)
        bpy.context.view_layer.update()
        sh = {}
        for r, other in ((w, pb), (b, pw)):
            best = None
            for side in ('Right', 'Left'):
                q = r.arm.matrix_world @ r.arm.pose.bones[side + ' Arm'].head
                d = (q - other).length
                if best is None or d < best[0]:
                    best = (d, side, q)
            sh[r] = best[1:]
        (sw_, shw), (sb_, shb) = sh[w], sh[b]
        meet = (shw + shb) / 2 + up * 1.55
        raise_ = ramp(t, 0.45, 0.9)
        slap = ramp(t, 0.9, TS)
        back = ramp(t, TS + 0.08, TS + 0.6)
        for r, side, s0_, o0_ in ((w, sw_, shw, shb), (b, sb_, shb, shw)):
            rest = r.arm.matrix_world @ r.arm.pose.bones[side + ' Arm'].tail
            out = (s0_ - o0_); out.z = 0; out.normalize()
            wind = s0_ + up * 1.85 + out * 0.45
            tgt = rest.lerp(wind, raise_).lerp(meet + out * 0.06, slap)
            tgt = tgt.lerp(s0_ + up * 1.4 + out * 0.6, back * 0.8)
            Rd.aim_arm(r, side, tgt)
        mid = (pw + pb) / 2
        u = ease(t / 2.25)
        cp = mid + Vector((0.5, 16.0 - 2.0 * u, 4.6))
        tg = mid + Vector((0, 0.4, 4.6))
        cam.set(cp, tg, lens=32, focus=(cp - tg).length, fstop=2.2)
        if final:
            fx_(t)
            if TS - 0.02 < t < TS + 0.5:
                pass
    cam = Cam(42)
    return cam, knots([0, 0.85, 1.6, 2.25], [0, 0.95, 1.3, 2.0]), update


@shot('L_wide', 2.5)
def L_wide():
    """end: behind the two of them at camp, the camera cranes up and back until the whole of Everest stands over the tents."""
    fx_ = camp_scene((CX - 110, CX + 110, -CS - 420, -CS + 160))
    w, b, pw, pb = camp_pair()
    up = Vector((0, 0, 1))
    trk = []
    for k, dx in enumerate((-3.4, 3.4)):
        ss = np.arange(S_STOP - 600, S_STOP - 2, 1.5)
        trk.append(fx.track(f'lt{k}', [tuple(cpt(dx + 7 * math.sin(s / 30 + k * 1.6) * min(1, (S_STOP - s) / 120), s)) for s in ss],
                            width=1.3))

    def update(t, final):
        lk = ramp(t, 0.2, 1.2)
        PS.apply(w, lambda: plant(w, pw, (0, 1, 0)), dict(PS.STAND, torso=(2, 3, 12 + 14 * lk), head=(-8 - 14 * lk, 0, 28 + 30 * lk)))
        PS.apply(b, lambda: plant(b, pb, (0, -1, 0)), dict(PS.STAND, torso=(2, -3, -12 - 14 * lk), head=(-8 - 14 * lk, 0, -28 - 30 * lk)))
        u = ease(t / 2.5)
        mid = (pw + pb) / 2
        cp = mid + Vector((3.0 + 40 * u, -(16 + 440 * u ** 1.6), 4.0 + 200 * u ** 1.6))
        summit = Vector((0, 0, 0))
        a = (mid + up * 3.5 - cp).normalized(); bb = (summit - cp).normalized()
        wgt = 0.25 + 0.6 * u
        d = (a * (1 - wgt) + bb * wgt).normalized()
        cam.set(cp, cp + d * 100, lens=24 - 6 * u)
        if final:
            fx_(t)
    cam = Cam(24)
    return cam, knots([0, 2.5], [0, 2.5]), update


@shot('I_crane', 1.75)
def I_crane():
    """end: both riders stop side by side in the runout, mist settling; the camera cranes up to the whole face."""
    s0 = 2320.0
    x0 = float(T.line_x(s0))
    S.base(fine=(x0 - 220, x0 + 220, -s0 - 90, -s0 + 460))
    tr = S.travel_at(s0)
    up = Vector((0, 0, 1))
    th = Vector((tr.x, tr.y, 0)).normalized()
    sd = Vector((-th.y, th.x, 0))
    spots = []
    for name, off in (('Frost-White', -3.2), ('Frost-Black', 3.2)):
        r = new_rider(name)
        p = S.P(x0 + off, s0)
        spots.append((r, p))
    cam = Cam(24)
    for k, (r, p) in enumerate(spots):
        ss = np.arange(s0 - 420, s0 - 3, 1.5)
        TRANS.append(fx.track(f'trk{k}', [tuple(S.P(float(T.line_x(s)) + (p.x - x0) + 9 * math.sin(s / 28 + k * 1.6) * min(1, (s0 - s) / 60), s))
                                          for s in ss], width=1.3))
    TRACKS = list(TRANS); TRANS.clear()

    def mk(p):
        def src(te):
            if te > 0:
                return None
            on = 1.0 - ramp(te, -0.8, 0.0)
            return dict(o=tuple(p + sd * 1.5), d=tuple(sd + up * 0.6 + th * 0.4), speed=16, spread=0.5, on=on, w=tuple(th), width=3.0,
                        carry=tuple(th * 5))
        return src
    sprays = [fx2.Spray(f'stop{k}', mk(p), -1.0, 0.0, rate=30000, life=(1.2, 2.8), size=(0.004, 0.077), seed=40 + k, ground=gz_arr,
                        drag=(0.8, 4.5), mist_scale=1.2, mist_density=0.55) for k, (r, p) in enumerate(spots)]

    def update(T_, final):
        for r, p in spots:
            st = PS.STAND if r.name == 'Frost-White' else dict(PS.STAND, R=[(1.0, ('rs', (1.2, -0.6, 8.0)))])
            PS.apply(r, lambda r=r, p=p: r.place(p, sd * -1, S.normal_at(p.x, -p.y) * 0.3 + up * 0.7), st)
        u = ease(T_ / 1.75)
        c = (spots[0][1] + spots[1][1]) / 2
        cp = c + th * (14 + 120 * u ** 1.4) + up * (3 + 90 * u ** 1.6) + sd * (6 + 30 * u)
        summit = S.P(0, 0, 0)
        a = (c + up * 2.0 - cp).normalized(); b = (summit - cp).normalized()
        w = 0.5 * u ** 1.3
        d = (a * (1 - w) + b * w).normalized()
        cam.set(cp, cp + d * 100, lens=26)
        if final:
            for s_ in sprays:
                emit(s_, T_)
    return cam, knots([0, 1.75], [0, 1.75]), update


ORDER = ['O1_eyes', 'O2_black', 'O3_boards', 'A_top', 'P_drop', 'B_heli', 'C_fpv', 'D_slash', 'E_kicker', 'F_cliff', 'G_gap', 'H_cross', 'J_arrive', 'K_five', 'L_wide']


def render(name, res, spp, step, outdir, first=None, last=None):
    dur, fn = SHOTS[name]
    t0 = time.time()
    cam, tmap, update = fn()
    W.setup_render(res, spp, exposure=-1.6)
    sc = bpy.context.scene
    sc.render.use_motion_blur = not os.environ.get('NOMB')
    sc.render.motion_blur_shutter = 1.0
    try:
        sc.render.motion_blur_position = 'END'
    except Exception:
        pass
    sc.render.fps = FPS
    if os.environ.get('THREADS'):
        sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ['THREADS'])
    sc.cycles.volume_step_rate = float(os.environ.get('VSTEP', '10'))
    sc.cycles.volume_max_steps = 256
    os.makedirs(outdir, exist_ok=True)
    nf = int(round(dur * FPS))
    print(name, 'build', round(time.time() - t0, 1), 'frames', nf, flush=True)
    fr = range(first or 0, min(nf, last if last is not None else nf), step)
    for f in fr:
        tf = time.time()
        t = f / FPS
        Ta, Tb = tmap(t - SHUTTER / FPS), tmap(t)
        clear_trans(); clear_keys(cam)
        global DT
        DT = max(1e-4, Tb - Ta)
        update(Ta, False); sa = snapshot(cam)
        update(Tb, os.environ.get('NORENDER') is None); sb = snapshot(cam)
        if os.environ.get('POSELOG'):
            bpy.context.view_layer.update()
            with open(os.environ['POSELOG'], 'a') as fh:
                for r in RIDERS:
                    Ri = r.root.matrix_world.to_3x3().inverted()
                    vals = []
                    for bn in Rd.BONES:
                        M = Ri @ (r.arm.matrix_world.to_3x3() @ r.arm.pose.bones[bn].matrix.to_3x3())
                        vals += list(M.to_quaternion())
                    vals += list(r.root.matrix_world.to_quaternion()) + list(r.root.matrix_world.translation)
                    fh.write(f"{name} {f} {r.name} " + ' '.join(f'{v:.5f}' for v in vals) + '\n')
        if os.environ.get('NORENDER'):
            print('frame', f, flush=True); continue
        key_pair(sa, sb)
        sc.frame_set(1)
        sc.render.filepath = f'{outdir}/{name}_{f:04d}.png'
        bpy.ops.render.render(write_still=True)
        print('frame', f, round(time.time() - tf, 1), flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    render(a[0], (int(a[1]), int(a[2])), int(a[3]), int(a[4]), a[5],
           int(a[6]) if len(a) > 6 else None, int(a[7]) if len(a) > 7 else None)
