"""Snow spray (stretched particle clumps), powder puff volume, carve tracks, kickers."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix
import terrain as T

OCT_V = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
OCT_F = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])


def spray_mat(glow=0.0):
    m = bpy.data.materials.new('Spray'); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (0.95, 0.97, 1.0, 1)
    p.inputs['Roughness'].default_value = 0.5
    p.inputs['Subsurface Weight'].default_value = 1.0
    p.inputs['Subsurface Radius'].default_value = (1, 1, 1.2)
    p.inputs['Subsurface Scale'].default_value = 0.3
    p.inputs['Transmission Weight'].default_value = 0.35
    if glow:
        p.inputs['Emission Color'].default_value = (1.0, 0.85, 0.65, 1)
        p.inputs['Emission Strength'].default_value = glow
    return m


def particles(name, centers, vel, radius, stretch, mat):
    n = len(centers)
    v = vel / (np.linalg.norm(vel, axis=1, keepdims=True) + 1e-9)
    a = np.cross(v, np.array([0.0, 0.0, 1.0]))
    bad = np.linalg.norm(a, axis=1) < 1e-3
    a[bad] = np.cross(v[bad], np.array([1.0, 0.0, 0.0]))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(v, a)
    r = radius[:, None, None]
    o = OCT_V[None]
    pts = (centers[:, None, :] + v[:, None, :] * o[..., 0:1] * (r * stretch[:, None, None])
           + a[:, None, :] * o[..., 1:2] * r + b[:, None, :] * o[..., 2:3] * r)
    verts = pts.reshape(-1, 3)
    faces = (OCT_F[None] + (np.arange(n) * 6)[:, None, None]).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.astype(np.float32).ravel())
    me.loops.add(len(faces) * 3); me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', (np.arange(len(faces)) * 3).astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def spray(name, origin, direction, up, count=6000, length=14.0, spread=0.45, lift=0.6, gravity=0.35,
          rmin=0.03, rmax=0.22, stretch=3.0, seed=1, mat=None, width_dir=None, width=1.5):
    """a fan of snow thrown from `origin` along `direction`. spread = cone half-width per unit distance.
    width_dir/width: the fan starts as a line along the board edge."""
    rng = np.random.RandomState(seed)
    o = np.array(origin, float); d = np.array(direction, float); d /= np.linalg.norm(d)
    u = np.array(up, float); u /= np.linalg.norm(u)
    side = np.cross(d, u); side /= np.linalg.norm(side)
    t = rng.rand(count) ** 0.65
    dist = t * length
    lat = rng.randn(count) * spread * (0.25 + dist)
    vert = (rng.rand(count) * 1.2 - 0.2) * spread * (0.3 + dist) * lift * 2
    drop = gravity * dist ** 2 / max(length, 1e-3)
    c = o[None] + d[None] * dist[:, None] + side[None] * lat[:, None] + u[None] * (vert - drop)[:, None]
    if width_dir is not None:
        w = np.array(width_dir, float); w /= np.linalg.norm(w)
        c += w[None] * ((rng.rand(count) - 0.5) * width)[:, None]
    vel = d[None] * 1.0 + u[None] * (lift - 2 * gravity * t)[:, None] + side[None] * (lat / (dist + 1))[:, None] * 0.3
    # big clumps near the source, fine mist further out
    size = rmin + (rmax - rmin) * (1 - t) ** 1.5 * rng.rand(count) ** 0.5
    st = 1 + stretch * (0.4 + rng.rand(count))
    return particles(name, c, vel, size, st, mat or spray_mat())


def puff(name, center, size, density=0.6, scale=2.5, color=(1, 1, 1), anis=0.4):
    m = bpy.data.materials.new(name + 'Mat'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Generated'], n.inputs['Vector'])
    g = nt.nodes.new('ShaderNodeTexGradient'); g.gradient_type = 'SPHERICAL'
    sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    mul = nt.nodes.new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = (2, 2, 2)
    nt.links.new(tc.outputs['Generated'], sub.inputs[0]); nt.links.new(sub.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], g.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = 0.42; r.inputs['From Max'].default_value = 0.7
    nt.links.new(n.outputs['Fac'], r.inputs['Value'])
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; nt.links.new(r.outputs[0], a.inputs[0]); nt.links.new(g.outputs['Fac'], a.inputs[1])
    b = nt.nodes.new('ShaderNodeMath'); b.operation = 'MULTIPLY'; b.inputs[1].default_value = density; nt.links.new(a.outputs[0], b.inputs[0])
    v = nt.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (*color, 1); v.inputs['Anisotropy'].default_value = anis
    nt.links.new(b.outputs[0], v.inputs['Density']); nt.links.new(v.outputs[0], out.inputs['Volume'])
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object; ob.name = name
    ob.location = center; ob.scale = size
    ob.data.materials.append(m)
    return ob


def track(name, pts, width=1.0, mat=None, berm=1.0):
    """board track: a shallow groove in shading (blue-shadowed floor, bright edges) with a low berm of pushed snow
    on each side, sitting on the snow. pts are world points on the surface."""
    pts = np.array(pts, float)
    if len(pts) < 2:
        return None
    prof = [(-0.95, 0.02, 0.0), (-0.62, 0.10 * berm, 0.12), (-0.40, 0.035, 0.3), (0.0, 0.03, 0.5),
            (0.40, 0.035, 0.7), (0.62, 0.10 * berm, 0.88), (0.95, 0.02, 1.0)]
    nv = len(prof)
    verts, faces, uvs = [], [], []
    n = len(pts)
    for i, p in enumerate(pts):
        a = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        a[2] = 0; a /= np.linalg.norm(a) + 1e-9
        wi = width[i] if hasattr(width, '__len__') else width
        sd = np.array([-a[1], a[0], 0.0]) * wi / 2
        qs = np.array([p + sd * x for x, _, _ in prof])
        zs = T.H(qs[:, 0], qs[:, 1])
        fade = min(1.0, i / 6.0)          # track starts soft at its far end
        for (x, dz, u), q, z in zip(prof, qs, zs):
            verts.append((q[0], q[1], z + 0.05 + dz * fade)); uvs.append((u, fade))
        if i:
            k = nv * i
            for j in range(nv - 1):
                faces.append((k - nv + j, k - nv + j + 1, k + j + 1, k + j))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    uvl = me.uv_layers.new(name='UV')
    for poly in me.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if mat is None:
        mat = bpy.data.materials.get('TrackGroove')
        if mat is None:
            mat = bpy.data.materials.new('TrackGroove'); mat.use_nodes = True
            nt = mat.node_tree; P = nt.nodes['Principled BSDF']
            uvn = nt.nodes.new('ShaderNodeUVMap')
            sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvn.outputs['UV'], sep.inputs[0])
            # distance from the centre line: floor (blue shadow) -> walls -> white berms
            m = nt.nodes.new('ShaderNodeMath'); m.operation = 'SUBTRACT'; m.inputs[1].default_value = 0.5
            nt.links.new(sep.outputs['X'], m.inputs[0])
            ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(m.outputs[0], ab.inputs[0])
            cr = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(ab.outputs[0], cr.inputs['Fac'])
            el = cr.color_ramp.elements
            el[0].position = 0.0; el[0].color = (0.62, 0.72, 0.92, 1)
            el[1].position = 0.24; el[1].color = (0.80, 0.86, 0.97, 1)
            e2 = el.new(0.40); e2.color = (0.97, 0.98, 1.0, 1)
            # far end of the track fades into the snow colour
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
            nt.links.new(sep.outputs['Y'], mx.inputs['Factor'])
            mx.inputs['A'].default_value = (0.95, 0.97, 1.0, 1)
            nt.links.new(cr.outputs['Color'], mx.inputs['B'])
            nt.links.new(mx.outputs['Result'], P.inputs['Base Color'])
            P.inputs['Roughness'].default_value = 0.55
            sss = P.inputs.get('Subsurface Weight')
            if sss is not None:
                sss.default_value = 0.15
    me.materials.append(mat)
    return ob


def _kx(j, nv, width, height):
    """cross profile: flat riding deck, then wide soft snow shoulders (no steep side walls)."""
    skirt = max(3.0, height * 1.7)
    half = width / 2 + skirt
    x = (j / nv * 2 - 1) * half
    e = min(1.0, max(0.0, (abs(x) - width / 2) / skirt))
    prof = 1 - (3 * e * e - 2 * e * e * e)
    return x, prof


def _kicker_mat():
    """packed, shaped snow (no rock blend: the terrain material turns steep faces into rock)."""
    m = bpy.data.materials.get('KickerSnow')
    if m:
        return m
    m = bpy.data.materials.new('KickerSnow'); m.use_nodes = True
    nt = m.node_tree; P = nt.nodes['Principled BSDF']
    P.inputs['Base Color'].default_value = (0.90, 0.93, 0.98, 1)
    P.inputs['Roughness'].default_value = 0.62
    w = P.inputs.get('Subsurface Weight')
    if w is not None:
        w.default_value = 0.2
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6.0
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.12
    nt.links.new(nz.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], P.inputs['Normal'])
    return m


def kicker(name, base, travel, up, length=16.0, width=12.0, height=5.5, mat=None):
    """curved snow jump. base = point on the snow at the start of the ramp."""
    up = Vector(up).normalized(); t = (Vector(travel) - up * Vector(travel).dot(up)).normalized()
    sd = up.cross(t).normalized()
    nu, nv = 40, 32
    verts, faces = [], []
    for i in range(nu + 1):
        u = i / nu
        for j in range(nv + 1):
            x, prof = _kx(j, nv, width, height)
            h = height * (u ** 1.8) * prof
            p = Vector(base) + t * (u * length) + sd * x + up * (h - 0.6 * (1 - prof))
            verts.append(p)
    for i in range(nu):
        for j in range(nv):
            k = i * (nv + 1) + j
            faces.append((k, k + nv + 1, k + nv + 2, k + 1))
    # back of the kicker: a separate rounded slope down to the snow (no vertical wall, crisp edge at the lip)
    nb = 14; back = height * 2.2
    b0 = len(verts)
    for i in range(nb + 1):
        w = i / nb
        for j in range(nv + 1):
            x, prof = _kx(j, nv, width, height)
            h = height * (1 - w ** 1.6) * prof - 0.6 * (1 - prof) - 0.8 * w
            p = Vector(base) + t * (length + w * back) + sd * x + up * h
            verts.append(p)
    for i in range(nb):
        for j in range(nv):
            k = b0 + i * (nv + 1) + j
            faces.append((k, k + nv + 1, k + nv + 2, k + 1))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces)
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(_kicker_mat())
    lip = Vector(base) + t * length + up * height
    return ob, lip
