"""8849 v2 "AVALANCHE": same riders, same mountain; the cornice breaks behind them and an avalanche chases them down.
Built on reel.py (camera, riders, motion blur, sprays). usage: python reel2.py SHOT W H SPP STEP OUTDIR [first last]"""
import sys, math, os
sys.path.insert(0, '/home/user/ev')
import bpy
import numpy as np
from mathutils import Vector
import reel as R
from reel import shot, ground, gz_arr, ramp, ease, knots, Cam, new_rider, Carve, carve_source, place_carve, emit, TRANS
import terrain as T, fx, fx2, poses as PS
import shots as S

UP = Vector((0, 0, 1))
_AV = {}


def av_mat():
    """avalanche cloud: denser, more solid billows than the board mist, so they catch sun and shadow."""
    if 'm' in _AV:
        return _AV['m']
    m = fx2.mist_surf_mat().copy(); m.name = 'AvSurf'
    nt = m.node_tree
    for nd in nt.nodes:
        if nd.type == 'MATH' and nd.operation == 'POWER':
            nd.inputs[1].default_value = 1.1
        if nd.type == 'MIX_SHADER' and not nd.inputs[0].is_linked:
            nd.inputs[0].default_value = 0.22
        if nd.type == 'TEX_NOISE':
            nd.inputs['Scale'].default_value = 1.3
        if nd.type == 'MAP_RANGE' and nd.inputs['From Min'].default_value == 0.3:
            nd.inputs['From Min'].default_value = 0.22; nd.inputs['From Max'].default_value = 0.5
    _AV['m'] = m
    return m


def av_obj(name, c, r, dens):
    if 'me' not in _AV or _AV['me'].name not in bpy.data.meshes:
        import bmesh
        me = bpy.data.meshes.new('AvSphere')
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0); bm.to_mesh(me); bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(av_mat())
        _AV['me'] = me
    ob = bpy.data.objects.new(name, _AV['me'])
    bpy.context.scene.collection.objects.link(ob)
    ob.location = tuple(c); ob.scale = (r, r, r * 0.85)
    ob.color = (1, 1, 1, min(1.0, dens))
    return ob


class Avalanche:
    """powder avalanche: a lobed, churning cloud front moving down the fall line, rising and thinning behind the head.
    front(t) -> s of the head; width across the slope; built from soft mist shells plus thrown snow."""

    def __init__(self, name, s_front, width=70.0, n=220, depth=140.0, seed=5, xoff=0.0, dens=1.0, scale=1.0):
        rng = np.random.RandomState(seed)
        self.name, self.front, self.width, self.xoff = name, s_front, width, xoff
        self.a = rng.uniform(-1, 1, n)                          # across the slope
        self.d = np.minimum(depth, rng.exponential(depth * 0.28, n))   # behind the head
        self.r = (3.2 + 0.2 * self.d + 2.5 * rng.rand(n)) * scale
        self.h = 0.5 * self.r + scale * (26.0 * rng.rand(n) ** 0.7 * np.exp(-self.d / 50.0) + 0.12 * self.d)
        self.ph = rng.rand(n) * 6.283
        self.w = 0.6 + 0.8 * rng.rand(n)
        self.rot = rng.rand(n, 3) * 6.283
        self.dens = dens * (0.55 + 0.6 * np.exp(-self.d / 25.0)) * (0.8 + 0.4 * rng.rand(n))
        self.lobe = rng.rand() * 6.283

    def head(self, t):
        return self.front(t)

    def shells(self, t):
        sf = self.front(t)
        out = []
        for i in range(len(self.a)):
            # lobed front: some fingers of the cloud run ahead of others
            de = self.d[i] + 7.0 * (1 + math.sin(self.a[i] * 3.1 + self.lobe + 0.6 * t))
            s = sf - de
            x = float(T.line_x(s)) + self.xoff + self.a[i] * self.width / 2 * (1 + 0.004 * self.d[i])
            g = ground(x, -s)
            # billows roll forward and up: each shell rises and swells as the head passes it
            age = max(0.0, de / 30.0)
            r = self.r[i] * (1 + 0.25 * math.sin(self.w[i] * t * 2 + self.ph[i]))
            z = g + self.h[i] + 2.5 * age + 0.12 * r * math.sin(self.w[i] * t * 3 + self.ph[i])
            z = max(z, g + 0.6 * r)
            out.append((Vector((x, -s, z)), r, float(self.dens[i]), i))
        return out

    def build(self, t, cam_pos=None, near=4.0):
        objs = []
        for c, r, dn, i in self.shells(t):
            if cam_pos is not None and (c - cam_pos).length < r + near:
                dn *= max(0.0, ((c - cam_pos).length - near) / (r + 1e-6))
                if dn < 0.03:
                    continue
            ob = av_obj(f'{self.name}{i}', c, r, dn)
            ob.rotation_mode = 'XYZ'
            ob.rotation_euler = tuple(self.rot[i] + np.array([0.0, 0.0, 0.35]) * t * self.w[i])
            objs.append(ob)
        return objs

    def spray_source(self, speed_fn):
        """snow thrown out of the head: a wall of chunks along the whole front."""
        def src(te):
            sf = self.front(te)
            p = S.P(float(T.line_x(sf)) + self.xoff, sf, 1.0)
            tr = S.travel_at(sf)
            n = S.normal_at(p.x, sf)
            side = n.cross(tr).normalized()
            return dict(o=tuple(p), d=tuple(tr * 0.7 + n * 0.8), speed=14, spread=0.6, on=1.0, w=tuple(side),
                        width=self.width * 0.9, carry=tuple(tr * speed_fn(te) * 0.8))
        return src


def build_av(av, t, spray=None):
    if spray is not None:
        emit(spray, t)
    TRANS.extend(av.build(t, cam_pos=Vector(bpy.context.scene.camera.location)))


# ------------------------------------------------------------------ shots
@shot('V3_outrun', 3.0)
def V3_outrun():
    """outrun: both riders straight-lining flat out, the avalanche cloud rolling right behind them; camera ahead, low, looking back."""
    s0 = 300.0
    x0 = float(T.line_x(s0))
    S.base(fine=(x0 - 160, x0 + 160, -s0 - 260, -s0 + 200), plume=False)
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    V = 52.0
    pw = Carve(s0, V, off=-5, A=2.5, lam=80, ph=0.3)
    pb = Carve(s0 + 3, V, off=5, A=2.5, lam=80, ph=2.0)
    gap = lambda t: 17.0 - 7.0 * ramp(t, 0.0, 3.0)        # the cloud gains on them
    av = Avalanche('av', lambda t: pw.s_at(t) - gap(t), width=90.0, n=260, scale=1.7)
    sp = fx2.Spray('avs', av.spray_source(lambda t: V), -1.2, 3.2, rate=50000, life=(0.6, 1.6), size=(0.01, 0.14), seed=9,
                   ground=gz_arr, mist=False)
    cam = Cam(24)

    def update(t, final):
        for r, pth in ((w, pw), (b, pb)):
            p, tr, n, roll, spd = pth.state(t)
            place_carve(r, p, tr, n, roll * 0.5, spec=PS.mix(PS.FLAT, PS.CROUCH, 0.7))
        s_r = (pw.s_at(t) + pb.s_at(t)) / 2
        u = ramp(t, 0, 3.0)
        cp = S.P(float(T.line_x(s_r + 20)) + 3 * math.sin(t * 0.8), s_r + 20 - 6 * u, 2.4)
        tg = S.P(float(T.line_x(s_r - 10)), s_r - 10, 13.0 + 3 * u)
        cam.set(cp, tg, lens=18, focus=(cp - tg).length, fstop=5.6)
        if final:
            build_av(av, t, sp)
    return cam, knots([0, 3.0], [0, 3.0]), update



# ------------------------------------------------------------------ helpers
def slab_mesh():
    if 'slab' in _AV and _AV['slab'].name in bpy.data.meshes:
        return _AV['slab']
    import bmesh
    me = bpy.data.meshes.new('SlabCube')
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.08, segments=2, affect='EDGES')
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(fx._kicker_mat())
    _AV['slab'] = me
    return me


class Slabs:
    """broken slab blocks: thrown off the break line, tumbling, then sliding and rolling down the slope."""

    def __init__(self, name, origin_s, x0, n=40, width=50.0, t0=0.0, v=30.0, seed=3, size=(1.0, 3.5)):
        rng = np.random.RandomState(seed)
        self.name, self.n, self.t0 = name, n, t0
        self.s0 = origin_s + rng.uniform(-3, 6, n)
        self.x = x0 + rng.uniform(-width / 2, width / 2, n)
        self.dt = rng.uniform(0, 0.4, n)
        self.v = v * rng.uniform(0.6, 1.1, n)
        self.vz = rng.uniform(2, 12, n)
        self.sz = rng.uniform(size[0], size[1], n)
        self.dim = rng.uniform(0.5, 1.4, (n, 3)) * np.array([1.0, 1.0, 0.45])
        self.w = rng.uniform(-6, 6, (n, 3))
        self.rot0 = rng.uniform(0, 6.283, (n, 3))

    def build(self, t):
        objs = []
        me = slab_mesh()
        for i in range(self.n):
            tau = t - self.t0 - self.dt[i]
            if tau < 0:
                continue
            ds = self.v[i] * tau
            p = S.P(self.x[i], self.s0[i] + ds)
            g = p.z
            z = g + self.sz[i] * 0.4 + max(0.0, self.vz[i] * tau - 15 * tau * tau)
            ob = bpy.data.objects.new(f'{self.name}{i}', me)
            bpy.context.scene.collection.objects.link(ob)
            ob.location = (p.x, p.y, z)
            ob.rotation_mode = 'XYZ'
            ob.rotation_euler = tuple(self.rot0[i] + self.w[i] * tau)
            ob.scale = tuple(self.dim[i] * self.sz[i])
            objs.append(ob)
        return objs


def ride(r, pth, t, spec=None, roll_k=1.0):
    p, tr, n, roll, spd = pth.state(t)
    place_carve(r, p, tr, n, roll * roll_k, spec=spec)
    return p, tr, n


# ------------------------------------------------------------------ v2 shots
@shot('V1_drop', 2.0)
def V1_drop():
    """cornice drop: from standing on the summit both riders drop over the edge; the FPV dives over with them."""
    S.base(fine=(-160, 160, -320, 120), sun=dict(elev=19.0, rot=90.0), plume=False)
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    t_go = 0.35
    pw = Carve(40.0, 0.0, off=-3.0, A=0.0, lam=100, acc=34.0)
    pb = Carve(40.0, 0.0, off=3.0, A=0.0, lam=100, acc=34.0)
    cam = Cam(20)

    def src(pth):
        def f(te):
            tt = te - t_go
            if tt < 0.05:
                return None
            p, tr, n, roll, spd = pth.state(tt)
            return dict(o=tuple(p - tr * 1.2 + n * 0.1), d=tuple(n * 0.8 - tr * 0.5), speed=4 + spd * 0.15, spread=0.6, on=0.5,
                        w=tuple(tr), width=1.6, carry=tuple(tr * spd * 0.5))
        return f
    sw = fx2.Spray('dw', src(pw), t_go, 2.1, rate=30000, life=(0.6, 1.6), size=(0.004, 0.06), seed=21, ground=gz_arr, mist_scale=1.0, mist_density=0.8)
    sb = fx2.Spray('db', src(pb), t_go, 2.1, rate=30000, life=(0.6, 1.6), size=(0.004, 0.06), seed=22, ground=gz_arr, mist_scale=1.0, mist_density=0.8)

    def update(t, final):
        tt = max(0.0, t - t_go)
        for r, pth in ((w, pw), (b, pb)):
            p, tr, n, roll, spd = pth.state(tt)
            if t < t_go:
                st = PS.mix(PS.mix(PS.STAND, PS.CROUCH, 0.5), PS.CROUCH, ramp(t, 0.0, t_go))
                PS.apply(r, lambda r=r, p=p, tr=tr, n=n: r.place(p + n * 0.1, tr, n), st)
            else:
                place_carve(r, p, tr, n, 0.0, spec=PS.mix(PS.CROUCH, PS.FLAT, 0.35 * ramp(tt, 0.2, 0.8)))
        mid = (pw.state(tt)[0] + pb.state(tt)[0]) / 2
        tr = pw.state(tt)[1]
        # behind and above them; it follows them over the edge and pitches down the face
        lag = 15.0 - 5.0 * ramp(t, t_go, 2.0)
        sd1 = Vector((-tr.y, tr.x, 0)).normalized()
        cp = mid - tr * lag + UP * (9.0 + 1.5 * ramp(t, t_go, 2.0)) + sd1 * 4.0
        cp.z = max(cp.z, ground(cp.x, cp.y) + 3.0)
        tg = mid + tr * (6 + 12 * ramp(t, t_go, 1.6)) - UP * 1.0
        cam.set(cp, tg, lens=20, roll=0, focus=(cp - mid).length, fstop=4)
        if final:
            emit(sw, t); emit(sb, t)
    return cam, knots([0, 2.0], [0, 2.0]), update


@shot('V2_break', 1.75)
def V2_break():
    """the break: a slab cracks off below the summit behind them, the powder cloud explodes upward; telephoto from below."""
    S.base(fine=(-200, 200, -420, 80), sun=dict(elev=19.0, rot=90.0), plume=False)
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    V = 34.0
    pw = Carve(60.0, V, off=-4, A=3, lam=70, ph=0.2, acc=8)
    pb = Carve(63.0, V, off=4, A=3, lam=70, ph=2.2, acc=8)
    t_break = 0.15
    front = lambda t: 18.0 + 46.0 * max(0.0, t - t_break) + 10.0 * max(0.0, t - t_break) ** 2
    av = Avalanche('av', front, width=70.0, n=200, depth=70.0, scale=1.6, seed=7)
    slabs = Slabs('sl', 16.0, float(T.line_x(16.0)), n=36, width=60, t0=t_break, v=36, seed=4)

    def burst(te):
        if te < t_break or te > t_break + 0.7:
            return None
        sf = front(te)
        p = S.P(float(T.line_x(sf)), sf, 0.5)
        return dict(o=tuple(p), d=(0, 0, 1), speed=26, spread=0.7, on=1.0 - (te - t_break) / 0.7, w=(1, 0, 0), width=60,
                    carry=tuple(S.travel_at(sf) * 30))
    sp = fx2.Spray('brk', burst, t_break, t_break + 0.7, rate=90000, life=(0.6, 2.0), size=(0.01, 0.16), seed=8, ground=gz_arr, mist=False)
    cam = Cam(85)

    def update(t, final):
        for r, pth in ((w, pw), (b, pb)):
            ride(r, pth, t, spec=PS.mix(PS.FLAT, PS.CROUCH, 0.6))
        s_r = pw.s_at(t)
        cp = S.P(float(T.line_x(s_r + 42)) - 16, s_r + 42, 2.5)
        rp = (pw.state(t)[0] + pb.state(t)[0]) / 2 if hasattr(pw, 'state') else S.P(float(T.line_x(s_r)), s_r, 0)
        tg = rp + UP * (4 + 10 * ramp(t, t_break, 1.5))
        cam.set(cp, tg, lens=32 - 6 * ramp(t, 0.2, 1.7), focus=(cp - rp).length, fstop=8)
        if final:
            build_av(av, t, sp)
            TRANS.extend(slabs.build(t))
    return cam, knots([0, 1.75], [0, 1.75]), update


@shot('V4_arch', 1.75)
def V4_arch():
    """ice arch: locked inside a blue serac arch, the riders blast past the lens, the cloud bursts through after them."""
    s0 = 760.0
    x0 = float(T.line_x(s0))
    S.base(fine=(x0 - 140, x0 + 140, -s0 - 220, -s0 + 120), plume=False)
    tr = S.travel_at(s0); n = S.normal_at(x0, s0)
    side = n.cross(tr).normalized()
    arch = ice_arch('Arch', S.P(x0, s0), tr, n, span=20.0, height=13.0, depth=9.0)
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    V = 50.0
    t_pass = 0.75
    pw = Carve(s0 - V * t_pass, V, off=-3.5, A=0.8, lam=60)
    pb = Carve(s0 - V * t_pass - 4, V, off=3.5, A=0.8, lam=60, ph=1.5)
    av = Avalanche('av', lambda t: pw.s_at(t) - 26 + 6 * t, width=60.0, n=200, scale=1.5, seed=11)
    sp = fx2.Spray('avs', av.spray_source(lambda t: V), -1.0, 2.0, rate=40000, life=(0.6, 1.6), size=(0.01, 0.12), seed=12,
                   ground=gz_arr, mist=False)
    cp0 = S.P(x0 + 1.5, s0 + 6, 1.6)
    cam = Cam(16)

    def update(t, final):
        for r, pth in ((w, pw), (b, pb)):
            ride(r, pth, t, spec=PS.mix(PS.FLAT, PS.CROUCH, 0.8), roll_k=0.4)
        tg = S.P(x0, s0 - 40, 6.0) * (1 - ramp(t, 0.6, 1.0)) + S.P(x0, s0 + 40, 3.0) * ramp(t, 0.6, 1.0)
        tg2 = S.P(x0, s0 - 40, 6.0)
        cam.set(cp0, tg2, lens=16, focus=20.0, fstop=5.6)
        if final:
            build_av(av, t, sp)
    return cam, knots([0, 0.6, 1.1, 1.75], [0, 0.55, 0.85, 1.75]), update


def ice_arch(name, base, tr, n, span=20.0, height=12.0, depth=8.0):
    """a serac arch of blue ice over the run: a thick half ring across the slope, irregular, translucent blue."""
    import bmesh
    side = n.cross(tr).normalized()
    rng = np.random.RandomState(2)
    verts = []; faces = []
    nu, nv = 28, 10
    for i in range(nu + 1):
        a = math.pi * i / nu
        for j in range(nv):
            b = 2 * math.pi * j / nv
            th = 2.2 + 0.8 * math.sin(a * 3 + 1.0)
            rr = th * (1 + 0.18 * math.sin(b * 3 + i * 0.7))
            c = base + side * (math.cos(a) * span / 2) + n * (math.sin(a) * height)
            radial = side * math.cos(a) + n * math.sin(a)
            p = c + radial * (math.cos(b) * rr) + tr * (math.sin(b) * depth / 2 * (0.8 + 0.2 * math.sin(a * 5)))
            verts.append(p)
    for i in range(nu):
        for j in range(nv):
            k = i * nv + j; k2 = i * nv + (j + 1) % nv
            faces.append((k, k + nv, k2 + nv, k2))
    me = bpy.data.meshes.new('ArchMesh'); me.from_pydata([tuple(v) for v in verts], [], faces)
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    m = bpy.data.materials.new('BlueIce'); m.use_nodes = True
    P = m.node_tree.nodes['Principled BSDF']
    P.inputs['Base Color'].default_value = (0.12, 0.42, 0.85, 1)
    P.inputs['Roughness'].default_value = 0.18
    for k, v in (('Transmission Weight', 0.35), ('Subsurface Weight', 0.25), ('IOR', 1.31)):
        if P.inputs.get(k) is not None:
            P.inputs[k].default_value = v
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    # a snow cap on the arch
    return ob


@shot('V5_bullet', 3.0)
def V5_bullet():
    """bullet time: twin double backflip over the crevasse; time freezes mid-air, every flake hangs, the camera orbits 180 degrees."""
    s0 = T.GAP_S
    x0 = float(T.line_x(s0))
    S.base(fine=(x0 - 100, x0 + 100, -s0 - 100, -s0 + 100), plume=False)
    tr = S.travel_at(s0)
    th = Vector((tr.x, tr.y, 0)).normalized()
    sd = Vector((-th.y, th.x, 0))
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    t_lip = 0.45
    riders = []
    for r, off, dl in ((w, -3.5, 0.0), (b, 3.5, 0.04)):
        p0 = S.P(x0 + off, s0 - 13, 0.3)
        riders.append((r, R.Air(p0, th * 36 + UP * 15.0), off, dl, p0))
    # physical time: normal, then nearly frozen at the top for 1.7 s, then snaps back
    phys = knots([0, 0.75, 2.45, 3.0], [0, t_lip + 0.55, t_lip + 0.62, t_lip + 1.6])

    def src_lip(a, dl):
        def f(te):
            tl = t_lip + dl
            if te < tl - 0.05 or te > tl + 0.1:
                return None
            return dict(o=tuple(a.p0), d=tuple(th + UP * 0.8), speed=10, spread=0.6, on=0.7, w=tuple(sd), width=2.0, carry=tuple(th * 26))
        return f
    sprays = [fx2.Spray(f'bl{k}', src_lip(a, dl), t_lip - 0.06, t_lip + 0.15, rate=90000, life=(1.0, 2.5), size=(0.004, 0.07),
                        seed=40 + k, ground=gz_arr, drag=(0.3, 2.5), mist_scale=1.0, mist_density=0.9)
              for k, (r, a, off, dl, p0) in enumerate(riders)]
    cam = Cam(24)

    def place_all(Tp):
        for r, a, off, dl, p0 in riders:
            tau = Tp - t_lip - dl
            if tau < 0:
                q = p0 - th * 36 * (-tau)
                p = Vector((q.x, q.y, ground(q.x, q.y) + 0.2))
                PS.apply(r, lambda r=r, p=p: r.place(p, th, S.normal_at(p.x, -p.y)), PS.CROUCH)
            else:
                f = min(1.0, tau / 1.05)
                g = ramp(f, 0.05, 0.2) * (1 - ramp(f, 0.85, 1.0))
                sp = PS.mix(PS.mix(PS.CROUCH, PS.FLAT, ramp(f, 0, 0.08)), PS.CROUCH, g)
                PS.apply(r, lambda r=r, a=a, tau=tau, f=f: r.place(a.pos(tau), th, UP, nose=720 * ease(f)), sp)

    def update(t, final):
        Tp = phys(t)
        place_all(Tp)
        mid = (riders[0][1].pos(max(0, Tp - t_lip)) + riders[1][1].pos(max(0, Tp - t_lip - 0.04))) / 2
        ang = math.radians(-70 + 180 * ramp(t, 0.7, 2.45))
        R_ = 15.0
        off = (sd * math.cos(ang) + th * math.sin(ang)) * R_ + UP * 2.0
        cp = mid + off
        cp.z = max(cp.z, ground(cp.x, cp.y) + 3.0)
        cam.set(cp, mid, lens=24, focus=(cp - mid).length, fstop=4)
        if final:
            R.DT = max(1e-4, Tp - phys(t - R.SHUTTER / R.FPS))
            for s_ in sprays:
                emit(s_, Tp)
    return cam, knots([0, 3.0], [0, 3.0]), update


@shot('V6_spill', 1.5)
def V6_spill():
    """the spill: from the far lip, the avalanche pours over the crevasse edge like a waterfall of powder."""
    s0 = T.GAP_S
    x0 = float(T.line_x(s0))
    S.base(fine=(x0 - 120, x0 + 120, -s0 - 200, -s0 + 100), plume=False)
    lip_s = s0 - 13
    lipz = S.P(x0, lip_s).z
    front = lambda t: lip_s - 30 + 40 * t
    av = Avalanche('av', front, width=80.0, n=220, scale=1.6, seed=13)
    shells0 = av.shells

    def shells(t):
        out = []
        for c, r, dn, i in shells0(t):
            s = -c.y
            if s > lip_s:
                k = s - lip_s
                c = Vector((c.x, -(lip_s + k * 0.35), lipz - k * 1.6 + 6))
            out.append((c, r, dn, i))
        return out
    av.shells = shells
    cp = S.P(x0 + 25, s0 + 30, 3.0)
    cam = Cam(24)

    def update(t, final):
        tg = S.P(x0, lip_s, 10.0)
        cam.set(cp, tg, lens=24, focus=(cp - tg).length, fstop=8)
        if final:
            build_av(av, t)
    return cam, knots([0, 1.5], [0, 1.5]), update


@shot('V7_clouds', 2.75)
def V7_clouds():
    """into the clouds: both ride off the rock band straight into the cloud sea below; the drone follows them in and the frame goes white."""
    s0 = T.CLIFF_S
    x0 = float(T.line_x(s0)) + 10
    S.base(fine=(x0 - 160, x0 + 160, -s0 - 160, -s0 + 220), plume=False)
    top = S.P(x0, s0 - 6)
    tr = S.travel_at(s0)
    th = Vector((tr.x, tr.y, 0)).normalized()
    sd = Vector((-th.y, th.x, 0))
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    V = 36.0
    t_lip = 0.8
    airs = [R.Air(top + sd * o + UP * 0.3, th * V + UP * 6.0) for o in (-3.0, 3.0)]
    sea_z = top.z - 40
    rng = np.random.RandomState(17)
    sea = []
    for _ in range(230):
        r = rng.uniform(8, 26)
        sea.append((Vector((x0 + rng.uniform(-200, 200), -s0 - rng.uniform(10, 320), sea_z + rng.uniform(-4, 4) + 0.25 * r)), r,
                    rng.uniform(0.5, 1.0)))
    cam = Cam(22)

    def state(i, T_):
        if T_ < t_lip:
            q = top + sd * (-3.0, 3.0)[i] - th * V * (t_lip - T_)
            p = Vector((q.x, q.y, ground(q.x, q.y)))
            return p, th, S.normal_at(p.x, -p.y), 'ride', 0
        tau = T_ - t_lip
        return airs[i].pos(tau), th, UP, 'air', tau

    def update(T_, final):
        for i, r in enumerate((w, b)):
            p, d, nn, ph, tau = state(i, T_)
            if ph == 'ride':
                PS.apply(r, lambda r=r, p=p, d=d, nn=nn: r.place(p + nn * 0.15, d, nn), PS.mix(PS.FLAT, PS.CROUCH, ramp(T_, t_lip - 0.3, t_lip)))
            else:
                PS.apply(r, lambda r=r, p=p, d=d: r.place(p, d, UP, nose=-25 * ramp(tau, 0, 0.6)),
                         PS.mix(PS.CROUCH, PS.LAYOUT, ramp(tau, 0.1, 0.6)))
        mid = (state(0, T_)[0] + state(1, T_)[0]) / 2
        cp = mid - th * 16 + UP * 7.0 + sd * 4.0
        cp.z = max(cp.z, ground(cp.x, cp.y) + 2.0)
        tg = mid + th * 14 - UP * (4.0 + 6.0 * ramp(T_, t_lip, t_lip + 1.0))
        cam.set(cp, tg, lens=22, focus=(cp - mid).length, fstop=5.6)
        if final:
            for k, (c, r, dn) in enumerate(sea):
                ob = av_obj(f'sea{k}', c, r, dn)
                ob.scale = (r, r, r * 0.55)
                TRANS.append(ob)
    return cam, knots([0, 2.75], [0, 2.75]), update


@shot('V8_below', 2.5)
def V8_below():
    """out below: under the cloud ceiling, both punch out of the white and land in deep powder, face shots over the lens."""
    s0 = 1180.0
    x0 = float(T.line_x(s0))
    S.base(fine=(x0 - 140, x0 + 140, -s0 - 160, -s0 + 140), plume=False)
    tr = S.travel_at(s0)
    th = Vector((tr.x, tr.y, 0)).normalized()
    sd = Vector((-th.y, th.x, 0))
    land = [S.P(x0 + o, s0) for o in (-4.0, 4.0)]
    ceil_z = land[0].z + 26
    t_land = 1.0
    # fall in from the ceiling along a parabola that lands on the landing points
    vx = 30.0

    def pos(i, T_):
        tau = T_ - t_land
        if tau < 0:
            p = land[i] + th * (vx * tau) + UP * (-15 * tau * tau - 4 * tau)
            return p, 'air'
        pth = Carve(s0, vx, off=(-4.0, 4.0)[i], A=2.0, lam=60, ph=i * 2.0)
        return pth.state(tau)[0], 'ride'
    w = new_rider('Frost-White'); b = new_rider('Frost-Black')
    rng = np.random.RandomState(19)
    ceil = [(Vector((x0 + rng.uniform(-160, 160), -s0 + rng.uniform(-140, 220), ceil_z + rng.uniform(0, 8))), rng.uniform(16, 30),
             rng.uniform(0.25, 0.5)) for _ in range(230)]

    def burst(i):
        def f(te):
            tau = te - t_land - i * 0.05
            if tau < 0 or tau > 0.5:
                return None
            p = land[i] + th * (vx * tau)
            return dict(o=tuple(p), d=tuple(UP * 1.0 + th * 0.5), speed=22, spread=0.6, on=1 - tau / 0.5, w=tuple(sd), width=3.5,
                        carry=tuple(th * vx * 0.6))
        return f
    sprays = [fx2.Spray(f'face{i}', burst(i), t_land, t_land + 0.55, rate=200000, life=(0.8, 2.2), size=(0.004, 0.1), seed=50 + i,
                        ground=gz_arr, mist_scale=1.5, mist_density=1.2) for i in (0, 1)]
    cp = land[0] + (land[1] - land[0]) * 0.5 + th * 16 + UP * 1.4
    cam = Cam(18)

    def update(T_, final):
        for i, r in enumerate((w, b)):
            p, ph = pos(i, T_)
            if ph == 'air':
                PS.apply(r, lambda r=r, p=p: r.place(p, th, UP), PS.mix(PS.LAYOUT, PS.CROUCH, ramp(T_, t_land - 0.5, t_land)))
            else:
                n = S.normal_at(p.x, -p.y)
                PS.apply(r, lambda r=r, p=p, n=n: r.place(p + n * 0.1, th, n), PS.mix(PS.CROUCH, PS.FLAT, ramp(T_, t_land + 0.2, t_land + 0.8)))
        mid = (pos(0, T_)[0] + pos(1, T_)[0]) / 2
        back = vx * 0.8 * max(0.0, T_ - t_land) + 3.0 * max(0.0, T_ - t_land) ** 2
        cpt = cp + th * back
        cpt.z = max(cpt.z, ground(cpt.x, cpt.y) + 1.4)
        tg = mid * 0.7 + (cpt + th * -20 + UP * 10) * 0.3
        cam.set(cpt, tg, lens=18, focus=max(4.0, (cpt - mid).length), fstop=5.6)
        if final:
            for k, (c, r, dn) in enumerate(ceil):
                ob = av_obj(f'ceil{k}', c, r, dn); ob.scale = (r, r, r * 0.18); TRANS.append(ob)
            for s_ in sprays:
                emit(s_, T_)
    return cam, knots([0, 2.5], [0.2, 2.2]), update


@shot('V9_end', 2.0)
def V9_end():
    """end: they stop in the flats; far above, the avalanche cloud settles over the face; slow pull back."""
    s0 = T.FLAT_S
    x0 = float(T.line_x(s0))
    S.base(fine=(x0 - 200, x0 + 200, -s0 - 120, -s0 + 300), plume=False)
    tr = S.travel_at(s0)
    th = Vector((tr.x, tr.y, 0)).normalized()
    sd = Vector((-th.y, th.x, 0))
    spots = []
    for name, off in (('Frost-White', -3.0), ('Frost-Black', 3.0)):
        r = new_rider(name)
        spots.append((r, S.P(x0 + off, s0)))
    far = Avalanche('far', lambda t: 1700.0 + 6 * t, width=260.0, n=180, depth=400.0, scale=4.0, seed=23, dens=0.7)
    cam = Cam(30)

    def update(t, final):
        for r, p in spots:
            n = S.normal_at(p.x, -p.y)
            PS.apply(r, lambda r=r, p=p, n=n: r.place(p + n * 0.1, -th, n), PS.mix(PS.CROUCH, PS.STAND, ramp(t, 0.0, 0.8)))
        u = ramp(t, 0, 2.0)
        c = (spots[0][1] + spots[1][1]) / 2
        cp = c + th * (14 + 30 * u) + UP * (3 + 14 * u) + sd * 4
        tg = c * (1 - 0.6 * u) + S.P(float(T.line_x(1650)), 1650, 60) * (0.6 * u) + UP * 2
        cam.set(cp, tg, lens=28, focus=(cp - c).length, fstop=8)
        if final:
            build_av(far, t)
    return cam, knots([0, 2.0], [0, 2.0]), update


ORDER2 = ['V1_drop', 'V2_break', 'V3_outrun', 'V4_arch', 'V7_clouds', 'V8_below', 'V5_bullet', 'V6_spill', 'V9_end']


if __name__ == '__main__':
    a = sys.argv[1:]
    R.render(a[0], (int(a[1]), int(a[2])), int(a[3]), int(a[4]), a[5],
             int(a[6]) if len(a) > 6 else None, int(a[7]) if len(a) > 7 else None)
