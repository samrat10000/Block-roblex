"""Animated snow: analytic particle spray (emitted over time, gravity + air drag, settles on the snow)
and soft volumetric mist puffs that grow and fade. Deterministic per particle, so it is smooth frame to frame."""
import bpy, math
import numpy as np
from mathutils import Vector
import fx

G = np.array([0.0, 0.0, -30.0])
ALL = []
CAM = None   # camera position (x, y, z); particles closer than NEAR are dropped so no flake fills the lens
NEAR = 2.5
_MATS = {}


def snow_mat():
    """white clumps that glow when the sun is behind them (translucent) and sparkle a little."""
    if 'snow' in _MATS:
        return _MATS['snow']
    m = bpy.data.materials.new('FlyingSnow'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    d = nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (0.93, 0.96, 1.0, 1)
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value = (1.0, 0.97, 0.92, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.15
    a = nt.nodes.new('ShaderNodeMixShader'); a.inputs[0].default_value = 0.6
    b = nt.nodes.new('ShaderNodeMixShader'); b.inputs[0].default_value = 0.04
    nt.links.new(d.outputs[0], a.inputs[1]); nt.links.new(tl.outputs[0], a.inputs[2])
    nt.links.new(a.outputs[0], b.inputs[1]); nt.links.new(gl.outputs[0], b.inputs[2])
    nt.links.new(b.outputs[0], out.inputs['Surface'])
    _MATS['snow'] = m
    return m


def mist_mat():
    """soft powder cloud. Density comes from the object's colour alpha so one material serves every puff."""
    if 'mist' in _MATS:
        return _MATS['mist']
    m = bpy.data.materials.new('Mist'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    off = nt.nodes.new('ShaderNodeVectorMath'); off.operation = 'ADD'
    rnd = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(oi.outputs['Random'], rnd.inputs[0]); nt.links.new(oi.outputs['Random'], rnd.inputs[1])
    sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 40.0
    nt.links.new(rnd.outputs[0], sc.inputs[0])
    nt.links.new(tc.outputs['Object'], off.inputs[0]); nt.links.new(sc.outputs[0], off.inputs[1])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.6; n.inputs['Detail'].default_value = 8
    n.inputs['Roughness'].default_value = 0.6
    nt.links.new(off.outputs[0], n.inputs['Vector'])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    nt.links.new(tc.outputs['Object'], ln.inputs[0])
    fall = nt.nodes.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 1.0; fall.inputs['From Max'].default_value = 0.15
    nt.links.new(ln.outputs['Value'], fall.inputs['Value'])
    sm = nt.nodes.new('ShaderNodeMath'); sm.operation = 'POWER'; sm.inputs[1].default_value = 1.6
    nt.links.new(fall.outputs[0], sm.inputs[0])
    nr = nt.nodes.new('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = 0.35; nr.inputs['From Max'].default_value = 0.75
    nt.links.new(n.outputs['Fac'], nr.inputs['Value'])
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
    nt.links.new(sm.outputs[0], m1.inputs[0]); nt.links.new(nr.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'
    nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(oi.outputs['Alpha'], m2.inputs[1])
    v = nt.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (0.97, 0.98, 1.0, 1)
    v.inputs['Anisotropy'].default_value = 0.55
    nt.links.new(m2.outputs[0], v.inputs['Density']); nt.links.new(v.outputs[0], out.inputs['Volume'])
    _MATS['mist'] = m
    return m


class Spray:
    """source(te) -> dict(o, d, up, speed, spread, on, w (width dir), width) or None.
    Particles are pre-sampled over [t0, t1]; each frame computes who is alive and where."""

    def __init__(self, name, source, t0, t1, rate=20000, life=(0.5, 1.6), size=(0.004, 0.06), seed=0,
                 ground=None, drag=(0.6, 4.0), mist=True, mist_scale=1.0, mist_density=3.0, mist_rate=20, mist_life=1.8):
        rng = np.random.RandomState(seed)
        n = int(rate * (t1 - t0))
        self.name, self.ground = name, ground
        self.te = np.sort(rng.uniform(t0, t1, n))
        self.u = rng.rand(n)                        # 0 = big clump, 1 = fine dust
        self.size = size[0] + (size[1] - size[0]) * (1 - self.u) ** 3.5
        self.k = drag[0] + (drag[1] - drag[0]) * self.u ** 1.5   # fine dust brakes hard and hangs
        self.life = life[0] + (life[1] - life[0]) * rng.rand(n)
        # real snow doesn't vanish: clumps fall and stay on the snow; only the fine dust thins out into the haze
        self.clump = self.u < 0.72
        self.life[self.clump] = 30.0
        self.r3 = rng.randn(n, 3)
        self.rs = rng.rand(n)
        self.rw = rng.rand(n) - 0.5
        self.keep = rng.rand(n)
        # evaluate the source at each emission time (quantised to 1/480 s)
        q = np.round(self.te * 480).astype(int)
        cache = {}
        O = np.zeros((n, 3)); V = np.zeros((n, 3)); ok = np.zeros(n, bool)
        for i, qi in enumerate(q):
            if qi not in cache:
                cache[qi] = source(qi / 480.0)
            s = cache[qi]
            if s is None or self.keep[i] > s.get('on', 1.0):
                continue
            d = np.array(s['d'], float); d /= np.linalg.norm(d)
            up = np.array(s.get('up', (0, 0, 1)), float)
            sp = s.get('spread', 0.35)
            dirv = d + self.r3[i] * sp
            dirv /= np.linalg.norm(dirv)
            spd = s['speed'] * (0.35 + 0.9 * self.rs[i]) * (1.0 - 0.35 * self.u[i])
            o = np.array(s['o'], float)
            if 'w' in s:
                o = o + np.array(s['w'], float) * self.rw[i] * s.get('width', 1.0)
            O[i] = o; V[i] = dirv * spd + np.array(s.get('carry', (0, 0, 0)), float); ok[i] = True
        self.O, self.V, self.ok = O, V, ok
        self.mist = mist; self.mist_scale = mist_scale; self.mist_density = mist_density
        self.mist_rate, self.mist_life = mist_rate, mist_life
        self.source = source; self.cache = cache
        ALL.append(self)

    def state(self, t):
        tau = t - self.te
        alive = self.ok & (tau >= 0) & (tau < self.life)
        tau = tau[alive]; k = self.k[alive][:, None]; v0 = self.V[alive]; o = self.O[alive]
        f1 = (1 - np.exp(-k * tau[:, None])) / k
        gk = G[None] / k
        p = o + gk * tau[:, None] + (v0 - gk) * f1
        v = gk + (v0 - gk) * np.exp(-k * tau[:, None])
        fade = np.clip(1 - (tau / self.life[alive]) ** 2, 0, 1)
        dust = ~self.clump[alive]
        size = self.size[alive] * np.where(dust, fade, 1.0) * np.clip(tau * 40, 0.5, 1)
        if self.ground is not None and len(p):
            gz = self.ground(p[:, 0], p[:, 1])
            under = p[:, 2] < gz + 0.03
            # time since it hit the snow (from how far its free path has gone below the surface)
            since = (gz[under] + 0.03 - p[under, 2]) / np.maximum(-v[under, 2], 1.0)
            p[under, 2] = gz[under] + 0.03
            v[under] *= 0.05
            # a landed chunk sits on the snow, then settles into it over about a second
            size[under] *= 0.7 * np.clip(1 - since / 1.2, 0, 1) ** 0.7
        return p, v, size

    def build(self, t, dt=1 / 48.0):
        p, v, size = self.state(t)
        if CAM is not None and len(p):
            keep = np.linalg.norm(p - np.array(CAM)[None], axis=1) > NEAR
            p, v, size = p[keep], v[keep], size[keep]
        objs = []
        if len(p) > 20:
            spd = np.linalg.norm(v, axis=1) + 1e-6
            st = 1 + np.clip(spd * dt / (2 * size + 1e-6), 0, 4)   # streak = distance moved in the shutter
            objs.append(fx.particles(self.name, p, v, size, st, snow_mat()))
        if self.mist:
            objs += self.build_mist(t)
        return objs

    def build_mist(self, t):
        """a puff per 1/16 s of emission, drifting with the spray, growing and thinning out."""
        objs = []
        life = self.mist_life; mr = self.mist_rate
        for k in range(int(life * mr)):
            te = math.floor(t * mr - k) / mr
            age = t - te
            if age < 0 or age > life:
                continue
            q = int(round(te * 480))
            s = self.cache.get(q)
            if s is None:
                s = self.source(te)
            if s is None or s.get('on', 1.0) < 0.05:
                continue
            d = np.array(s['d'], float); d /= np.linalg.norm(d)
            kk = 2.2
            f1 = (1 - math.exp(-kk * age)) / kk
            v0 = d * s['speed'] * 0.7 + np.array(s.get('carry', (0, 0, 0)), float)
            c = np.array(s['o'], float) + v0 * f1 + np.array([0, 0, -1.2]) * age * age
            r = (0.45 + 3.4 * age ** 0.7) * self.mist_scale * (0.6 + 0.4 * s.get('on', 1.0))
            if self.ground is not None:
                # keep the whole puff above the snow (check the ground under its footprint) so no shell is ever cut by the slope
                xs = c[0] + np.array([0, r, -r, 0, 0]); ys = c[1] + np.array([0, 0, 0, r, -r])
                gz = float(np.max(self.ground(xs, ys)))
                c[2] = max(c[2], gz + 0.8 * r * 0.9)
            dens = self.mist_density * s.get('on', 1.0) * (1 - age / life) ** 1.6 / (1 + age * 1.5) * min(1.0, 0.45 + age / 0.3) * (10.0 / mr)
            if dens < 0.01:
                continue
            ob = _puff_obj(f'{self.name}_m{k}', c, r, dens)
            objs.append(ob)
        return objs


_CUBE = {}


def _puff_vol(name, c, r, dens):
    if 'm' not in _CUBE:
        me = bpy.data.meshes.new('PuffCube')
        v = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        me.from_pydata(v, [], f); me.materials.append(mist_mat())
        _CUBE['m'] = me
    ob = bpy.data.objects.new(name, _CUBE['m'])
    bpy.context.scene.collection.objects.link(ob)
    ob.location = tuple(c); ob.scale = (r, r, r * 0.8)
    ob.color = (1, 1, 1, dens)
    return ob


MIST_MODE = 'surface'   # 'surface' = soft translucent shells (fast); 'volume' = true volume puffs (slow on CPU)


def mist_surf_mat():
    """soft cloud shell: opaque-ish in the middle, fading to nothing at the silhouette, broken up by noise,
    translucent so it glows with the sun behind it. Per-object density from the colour alpha."""
    if 'mists' in _MATS:
        return _MATS['mists']
    m = bpy.data.materials.new('MistSurf'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial')
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    inv = N('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L(lw.outputs['Facing'], inv.inputs[1])
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.6
    L(inv.outputs[0], pw.inputs[0])
    tc = N('ShaderNodeTexCoord'); oi = N('ShaderNodeObjectInfo')
    rnd = N('ShaderNodeCombineXYZ'); L(oi.outputs['Random'], rnd.inputs[0]); L(oi.outputs['Random'], rnd.inputs[2])
    sc = N('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 40.0; L(rnd.outputs[0], sc.inputs[0])
    ad = N('ShaderNodeVectorMath'); ad.operation = 'ADD'; L(tc.outputs['Object'], ad.inputs[0]); L(sc.outputs[0], ad.inputs[1])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.8; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = 0.62
    L(ad.outputs[0], nz.inputs['Vector'])
    nr = N('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = 0.3; nr.inputs['From Max'].default_value = 0.72
    L(nz.outputs['Fac'], nr.inputs['Value'])
    m1 = N('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L(pw.outputs[0], m1.inputs[0]); L(nr.outputs[0], m1.inputs[1])
    m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L(m1.outputs[0], m2.inputs[0]); L(oi.outputs['Alpha'], m2.inputs[1])
    sz = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sz.inputs[0])
    bot = N('ShaderNodeMapRange'); bot.inputs['From Min'].default_value = -0.85; bot.inputs['From Max'].default_value = 0.2
    bot.interpolation_type = 'SMOOTHSTEP'; L(sz.outputs['Z'], bot.inputs['Value'])
    m3 = N('ShaderNodeMath'); m3.operation = 'MULTIPLY'; L(m2.outputs[0], m3.inputs[0]); L(bot.outputs[0], m3.inputs[1])
    cl = N('ShaderNodeClamp'); L(m3.outputs[0], cl.inputs['Value'])
    d = N('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (0.92, 0.95, 1.0, 1)
    tl = N('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value = (1.0, 0.97, 0.93, 1)
    mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.55
    L(d.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2])
    tr = N('ShaderNodeBsdfTransparent')
    fin = N('ShaderNodeMixShader'); L(cl.outputs[0], fin.inputs[0]); L(tr.outputs[0], fin.inputs[1]); L(mx.outputs[0], fin.inputs[2])
    L(fin.outputs[0], out.inputs['Surface'])
    _MATS['mists'] = m
    return m


def _puff_obj(name, c, r, dens):
    if MIST_MODE == 'volume':
        return _puff_vol(name, c, r, dens)
    if 's' not in _CUBE:
        bm_me = bpy.data.meshes.new('PuffSphere')
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        bm.to_mesh(bm_me); bm.free()
        for p in bm_me.polygons:
            p.use_smooth = True
        bm_me.materials.append(mist_surf_mat())
        _CUBE['s'] = bm_me
    ob = bpy.data.objects.new(name, _CUBE['s'])
    bpy.context.scene.collection.objects.link(ob)
    ob.location = tuple(c); ob.scale = (r, r, r * 0.8)
    ob.color = (1, 1, 1, min(0.9, dens * 0.6))
    ob.visible_shadow = False
    return ob
