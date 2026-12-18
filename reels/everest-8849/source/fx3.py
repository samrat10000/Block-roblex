"""Cloth flags that wave in the wind (Tibetan prayer flags, race gates), poles, ropes, tents and rocks for base camp.
Flags are rebuilt every frame from time t, so they flap continuously; callers put the returned objects in TRANS."""
import math, bpy
import numpy as np
from mathutils import Vector, Matrix

WIND = Vector((1.0, 0.3, 0.0)).normalized()
LUNGTA = [(0.008, 0.05, 0.30), (0.75, 0.75, 0.72), (0.30, 0.006, 0.004), (0.008, 0.16, 0.03), (0.45, 0.25, 0.003)]


def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cloth_mat(name, rgb, ink=True, glow=0.35):
    """thin printed cloth: the sun shines through it (translucent), woodblock-print ink marks in the middle."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    P = nt.nodes.new('ShaderNodeBsdfPrincipled')
    P.inputs['Roughness'].default_value = 0.85
    TL = nt.nodes.new('ShaderNodeBsdfTranslucent')
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs[0].default_value = glow
    col = nt.nodes.new('ShaderNodeRGB'); col.outputs[0].default_value = (*rgb, 1)
    base = col.outputs[0]
    if ink:
        # faded edges + rows of printed marks (prayer text / wind horse) in a darker ink
        uv = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs['UV'], sep.inputs[0])
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Y'
        wv.inputs['Scale'].default_value = 9.0; wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 3.0
        nt.links.new(uv.outputs['UV'], wv.inputs['Vector'])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 28.0; nz.inputs['Detail'].default_value = 4.0
        nt.links.new(uv.outputs['UV'], nz.inputs['Vector'])
        mk = nt.nodes.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'
        nt.links.new(wv.outputs['Fac'], mk.inputs[0]); nt.links.new(nz.outputs['Fac'], mk.inputs[1])
        th = nt.nodes.new('ShaderNodeMath'); th.operation = 'GREATER_THAN'; th.inputs[1].default_value = 0.34
        nt.links.new(mk.outputs[0], th.inputs[0])
        # keep the ink inside a centre panel
        bx = nt.nodes.new('ShaderNodeMath'); bx.operation = 'PINGPONG'; bx.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs['X'], bx.inputs[0])
        by = nt.nodes.new('ShaderNodeMath'); by.operation = 'PINGPONG'; by.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs['Y'], by.inputs[0])
        mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'
        nt.links.new(bx.outputs[0], mn.inputs[0]); nt.links.new(by.outputs[0], mn.inputs[1])
        inside = nt.nodes.new('ShaderNodeMath'); inside.operation = 'GREATER_THAN'; inside.inputs[1].default_value = 0.12
        nt.links.new(mn.outputs[0], inside.inputs[0])
        ink_m = nt.nodes.new('ShaderNodeMath'); ink_m.operation = 'MULTIPLY'
        nt.links.new(th.outputs[0], ink_m.inputs[0]); nt.links.new(inside.outputs[0], ink_m.inputs[1])
        ink_s = nt.nodes.new('ShaderNodeMath'); ink_s.operation = 'MULTIPLY'; ink_s.inputs[1].default_value = 0.55
        nt.links.new(ink_m.outputs[0], ink_s.inputs[0])
        mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
        nt.links.new(ink_s.outputs[0], mixc.inputs['Factor'])
        nt.links.new(col.outputs[0], mixc.inputs[6])
        mixc.inputs[7].default_value = (rgb[0] * 0.15, rgb[1] * 0.15, rgb[2] * 0.15, 1)
        # weathering: slightly faded, uneven dye
        fade = nt.nodes.new('ShaderNodeTexNoise'); fade.inputs['Scale'].default_value = 4.0
        nt.links.new(uv.outputs['UV'], fade.inputs['Vector'])
        mixf = nt.nodes.new('ShaderNodeMix'); mixf.data_type = 'RGBA'
        fsc = nt.nodes.new('ShaderNodeMath'); fsc.operation = 'MULTIPLY'; fsc.inputs[1].default_value = 0.25
        nt.links.new(fade.outputs['Fac'], fsc.inputs[0]); nt.links.new(fsc.outputs[0], mixf.inputs['Factor'])
        nt.links.new(mixc.outputs[2], mixf.inputs[6])
        mixf.inputs[7].default_value = (min(1, rgb[0] * 0.8 + 0.18), min(1, rgb[1] * 0.8 + 0.18), min(1, rgb[2] * 0.8 + 0.18), 1)
        base = mixf.outputs[2]
    nt.links.new(base, P.inputs['Base Color']); nt.links.new(base, TL.inputs['Color'])
    nt.links.new(P.outputs[0], mix.inputs[1]); nt.links.new(TL.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


def plain_mat(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    P = m.node_tree.nodes['Principled BSDF']
    P.inputs['Base Color'].default_value = (*rgb, 1); P.inputs['Roughness'].default_value = rough
    P.inputs['Metallic'].default_value = metal
    return m


def _mesh(name, verts, faces, uvs, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uvl = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    if smooth:
        me.shade_smooth() if hasattr(me, 'shade_smooth') else None
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    return _link(ob)


def flag(name, a, b, length, t, mat, wind=WIND, droop=0.45, amp=0.22, freq=2.6, phase=0.0, nx=10, ny=6, gust=1.0):
    """a cloth rectangle hung from the edge a-b, flying away from it with the wind.
    length: how far the free edge is from a-b. droop: how much gravity pulls it down (0 = straight out)."""
    a, b = Vector(a), Vector(b)
    e = (b - a); el = e.length; e.normalize()
    w = Vector(wind); w = w - e * w.dot(e); w.normalize()
    fly = (w * (1 - droop) + Vector((0, 0, -1)) * droop)
    fly = fly - e * fly.dot(e); fly.normalize()
    nrm = e.cross(fly).normalized()
    verts, uvs, faces = [], [], []
    g = gust * (0.8 + 0.2 * math.sin(t * 1.7 + phase))
    for i in range(nx + 1):
        u = i / nx                      # 0 at the attached edge, 1 at the free edge
        for j in range(ny + 1):
            v = j / ny
            ph = 2 * math.pi * (u * 1.25 - freq * t) + phase + v * 0.9
            d = amp * g * (u ** 1.25) * (math.sin(ph) + 0.35 * math.sin(2.3 * ph + 1.1 + v * 2.0))
            lift = 0.06 * u * math.cos(ph)               # the free corner lifts and falls a little
            shrink = 1 - 0.06 * u * (1 + math.cos(ph))   # cloth bunches as it flaps
            p = a + e * (el * v) + fly * (length * u * shrink) + nrm * (d * length) + Vector((0, 0, lift * length))
            verts.append(tuple(p)); uvs.append((u, v))
    for i in range(nx):
        for j in range(ny):
            k = i * (ny + 1) + j
            faces.append((k, k + ny + 1, k + ny + 2, k + 1))
    return _mesh(name, verts, faces, uvs, mat)


def banner(name, a0, a1, b0, b1, t, mat, amp=0.12, phase=0.0, nx=12, ny=6, wind=WIND):
    """cloth panel pinned along two vertical edges (a0-a1 on one pole, b0-b1 on the other): billows in the middle."""
    a0, a1, b0, b1 = map(Vector, (a0, a1, b0, b1))
    across = (b0 - a0); W = across.length
    up = (a1 - a0).normalized()
    nrm = across.normalized().cross(up).normalized()
    if nrm.dot(Vector(wind)) < 0:
        nrm = -nrm
    verts, uvs, faces = [], [], []
    for i in range(nx + 1):
        u = i / nx
        for j in range(ny + 1):
            v = j / ny
            p = (a0 * (1 - v) + a1 * v) * (1 - u) + (b0 * (1 - v) + b1 * v) * u
            ph = 2 * math.pi * (u * 0.8 - 1.4 * t) + phase
            bil = math.sin(math.pi * u) * (0.55 + 0.45 * math.sin(math.pi * v))
            d = W * amp * bil * (0.7 + 0.3 * math.sin(ph + v * 2.0))
            verts.append(tuple(p + nrm * d)); uvs.append((u, v))
    for i in range(nx):
        for j in range(ny):
            k = i * (ny + 1) + j
            faces.append((k, k + ny + 1, k + ny + 2, k + 1))
    return _mesh(name, verts, faces, uvs, mat)


def tube(name, pts, radius, mat, sides=6):
    """a thin rope / pole along points."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    cu.bevel_depth = radius; cu.bevel_resolution = max(1, sides // 4); cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(mat)
    return _link(ob)


def prayer_string(name, p0, p1, t, n=None, sag=0.12, size=0.55, phase=0.0, gust=1.0, start=0):
    """a rope of lungta from p0 to p1 sagging under its own weight, flags in the five colours, each flapping a little
    behind its neighbour so a wave runs down the line."""
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    n = n or max(3, int(L / (size * 1.25)))
    rope = plain_mat('Rope', (0.55, 0.5, 0.42), 0.9)
    pts = []
    for k in range(25):
        u = k / 24
        pts.append(tuple(p0 * (1 - u) + p1 * u + Vector((0, 0, -4 * sag * L * u * (1 - u))) + WIND * (0.04 * L * 4 * u * (1 - u)) * gust))
    obs = [tube(name + '_rope', pts, 0.012, rope)]
    for i in range(n):
        u0 = (i + 0.12) / n; u1 = (i + 0.88) / n
        q0 = p0 * (1 - u0) + p1 * u0 + Vector((0, 0, -4 * sag * L * u0 * (1 - u0))) + WIND * (0.04 * L * 4 * u0 * (1 - u0)) * gust
        q1 = p0 * (1 - u1) + p1 * u1 + Vector((0, 0, -4 * sag * L * u1 * (1 - u1))) + WIND * (0.04 * L * 4 * u1 * (1 - u1)) * gust
        col = LUNGTA[(i + start) % 5]
        m = cloth_mat(f'Lungta{(i + start) % 5}', col)
        obs.append(flag(f'{name}_{i}', q0, q1, size * 1.15, t, m, droop=0.42, amp=0.2, freq=2.2 + 0.25 * math.sin(i * 1.7),
                        phase=phase + i * 0.55, nx=7, ny=4, gust=gust))
    return obs


def cairn(name, base, h=1.4, r=1.1, seed=1):
    """stacked stones (a mani pile) the flag lines tie on to."""
    rng = np.random.RandomState(seed)
    mat = plain_mat('CairnRock', (0.32, 0.30, 0.28), 0.85)
    obs = []
    for k in range(int(14 + 10 * h)):
        z = rng.uniform(0, h) ** 1.2
        rr = r * (1 - z / (h * 1.25)) * rng.uniform(0.3, 1.0)
        a = rng.uniform(0, 6.28)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1, location=(base.x + rr * math.cos(a), base.y + rr * math.sin(a), base.z + z))
        ob = bpy.context.active_object; ob.name = f'{name}{k}'
        s = rng.uniform(0.18, 0.42) * (1.1 - z / (h * 1.6))
        ob.scale = (s * rng.uniform(1, 1.6), s * rng.uniform(1, 1.5), s * rng.uniform(0.5, 0.8))
        ob.rotation_euler = (rng.uniform(0, 0.4), rng.uniform(0, 0.4), rng.uniform(0, 6.28))
        ob.data.materials.append(mat); obs.append(ob)
    return obs


def pole(name, base, height, radius=0.035, mat=None, tilt=(0, 0, 0)):
    mat = mat or plain_mat('Pole', (0.85, 0.85, 0.82), 0.4)
    top = Vector(base) + Vector((tilt[0], tilt[1], height))
    return tube(name, [tuple(base), tuple(top)], radius, mat), top


def gate(name, base, t, color='red', side=Vector((1, 0, 0)), width=1.3, height=1.75, phase=0.0, up=Vector((0, 0, 1))):
    """giant-slalom gate: two poles and a cloth panel between them, panel billowing in the wind."""
    rgb = (0.30, 0.006, 0.004) if color == 'red' else (0.006, 0.04, 0.30)
    pm = plain_mat('GatePole' + color, rgb, 0.35)
    side = Vector(side).normalized()
    b0 = Vector(base); b1 = b0 + side * width
    lean = Vector((0, 0, 0))
    pr = max(0.03, 0.018 * height)
    o1, t0 = pole(name + 'p0', b0 - up * 0.3, height + 0.6, pr, pm)
    o2, t1 = pole(name + 'p1', b1 - up * 0.3, height + 0.6, pr, pm)
    cm = cloth_mat('GateCloth' + color, rgb, ink=False, glow=0.3)
    pan = banner(name + 'pan', b0 + up * (height * 0.55), b0 + up * (height * 0.98), b1 + up * (height * 0.55), b1 + up * (height * 0.98),
                 t, cm, amp=0.07, phase=phase)
    # white stripe like a real panel's sponsor band
    wm = cloth_mat('GateStripe', (0.95, 0.95, 0.95), ink=False, glow=0.3)
    st = banner(name + 'st', b0 + up * (height * 0.72) + side * 0.01, b0 + up * (height * 0.8) + side * 0.01,
                b1 + up * (height * 0.72) - side * 0.01, b1 + up * (height * 0.8) - side * 0.01, t, wm, amp=0.075, phase=phase, ny=1)
    st.location = st.location + Vector((0, 0, 0))
    return [o1, o2, pan, st]


def dome_tent(name, base, heading, r=1.6, h=1.25, rgb=(0.62, 0.18, 0.01), seed=0, t=0.0):
    """expedition dome tent: fly sheet ellipsoid, darker door, guy lines to the snow, poles showing as seams."""
    rng = np.random.RandomState(seed)
    fly = plain_mat(f'TentFly{rgb}', rgb, 0.55)
    obs = []
    nu, nv = 20, 10
    verts, uvs, faces = [], [], []
    c, s_ = math.cos(heading), math.sin(heading)
    for i in range(nu):
        a = 2 * math.pi * i / nu
        for j in range(nv + 1):
            e = (math.pi / 2) * j / nv
            rr = r * math.cos(e) * (1 + 0.06 * math.cos(4 * a)) * (1.0 + 0.25 * max(0, math.cos(a)))
            z = h * math.sin(e)
            # wind ripple on the fly
            z += 0.015 * math.sin(6 * a + 7 * t) * math.cos(e)
            x, y = rr * math.cos(a), rr * math.sin(a) * 0.85
            verts.append((base.x + x * c - y * s_, base.y + x * s_ + y * c, base.z + z - 0.05)); uvs.append((i / nu, j / nv))
    for i in range(nu):
        for j in range(nv):
            k0 = i * (nv + 1) + j; k1 = ((i + 1) % nu) * (nv + 1) + j
            faces.append((k0, k1, k1 + 1, k0 + 1))
    obs.append(_mesh(name, verts, faces, uvs, fly))
    # crossing poles as dark seams
    pm = plain_mat('TentPole', (0.15, 0.15, 0.17), 0.4)
    for q in (0.25, -0.25):
        pts = []
        for k in range(13):
            e = math.pi * k / 12
            x, y = r * math.cos(e) * 1.03, 0
            xx = x * math.cos(q * math.pi) ; yy = x * math.sin(q * math.pi) * 0.85
            z = h * math.sin(e) * 1.01
            pts.append((base.x + xx * c - yy * s_, base.y + xx * s_ + yy * c, base.z + z - 0.05))
        obs.append(tube(f'{name}pole{q}', pts, 0.018, pm))
    # door: darker oval on the front
    dm = plain_mat(f'TentDoor{rgb}', tuple(x * 0.35 for x in rgb), 0.7)
    fx, fy = r * 1.12, 0
    dpos = Vector((base.x + fx * c, base.y + fx * s_, base.z + h * 0.35))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=dpos)
    d = bpy.context.active_object; d.name = name + 'door'; d.scale = (0.08, 0.45, 0.42); d.rotation_euler = (0, 0, heading)
    d.data.materials.append(dm); obs.append(d)
    # guy lines
    rope = plain_mat('GuyLine', (0.9, 0.9, 0.85), 0.6)
    for k in range(4):
        a = heading + math.pi / 4 + k * math.pi / 2
        p_top = Vector((base.x + r * 0.6 * math.cos(a), base.y + r * 0.6 * math.sin(a), base.z + h * 0.75))
        p_gnd = Vector((base.x + r * 2.0 * math.cos(a), base.y + r * 2.0 * math.sin(a), base.z - 0.02))
        obs.append(tube(f'{name}guy{k}', [tuple(p_top), tuple(p_gnd)], 0.006, rope))
    return obs


def rocks(name, centre, n, spread, ground, seed=0, size=(0.2, 1.2), mat=None, keep=None):
    """moraine boulders scattered on the glacier."""
    rng = np.random.RandomState(seed)
    mat = mat or plain_mat('Moraine', (0.30, 0.28, 0.27), 0.9)
    obs = []
    me = bpy.data.meshes.get('RockMesh')
    if me is None:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
        ob = bpy.context.active_object
        rr = np.random.RandomState(5)
        for v in ob.data.vertices:
            v.co *= 1 + 0.25 * rr.uniform(-1, 1)
        me = ob.data; me.name = 'RockMesh'
        for pg in me.polygons:
            pg.use_smooth = True
        bpy.data.objects.remove(ob, do_unlink=True)
        me.materials.append(mat)
    for k in range(n):
        x = centre.x + rng.uniform(-spread[0], spread[0]); y = centre.y + rng.uniform(-spread[1], spread[1])
        s = size[0] + (size[1] - size[0]) * rng.uniform(0, 1) ** 3
        if keep is not None and not keep(x, y):
            continue
        ob = bpy.data.objects.new(f'{name}{k}', me)
        ob.location = (x, y, ground(x, y) + s * 0.25)
        ob.scale = (s * rng.uniform(0.9, 1.5), s * rng.uniform(0.8, 1.3), s * rng.uniform(0.45, 0.8))
        ob.rotation_euler = (rng.uniform(0, 0.5), rng.uniform(0, 0.5), rng.uniform(0, 6.28))
        obs.append(_link(ob))
    return obs


def pole_flag(name, base, t, color='red', height=8.0, fly=3.6, drop=3.0, phase=0.0):
    """contest flag: a tall pole with a long flag flying from its top third, like the ones lining a slopestyle course."""
    rgb = {'red': (0.30, 0.006, 0.004), 'blue': (0.006, 0.04, 0.30), 'yellow': (0.45, 0.25, 0.003)}[color]
    pm = plain_mat('FlagPole', (0.08, 0.08, 0.09), 0.35)
    base = Vector(base)
    o, top = pole(name + 'p', base - Vector((0, 0, 0.4)), height + 0.4, 0.09, pm)
    m = cloth_mat('ContestFlag' + color, rgb, ink=False, glow=0.3)
    f = flag(name + 'f', top - Vector((0, 0, drop)), top - Vector((0, 0, 0.15)), fly, t, m, droop=0.18, amp=0.18, freq=1.9,
             phase=phase, nx=12, ny=6, gust=1.2)
    return [o, f]
