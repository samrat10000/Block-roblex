"""Scene: terrain meshes from terrain.H, snow/rock/ice material, high-altitude sky, cloud sea, summit plume."""
import bpy, math
import numpy as np
from mathutils import Vector
import terrain as T


def grid_mesh(name, x0, x1, y0, y1, step, mat, lower_inside=None, drop=3.0):
    nx = int((x1 - x0) / step) + 1
    ny = int((y1 - y0) / step) + 1
    xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny)
    X, Y = np.meshgrid(xs, ys)
    Z = T.H(X, Y)
    if lower_inside is not None:
        a0, a1, b0, b1 = lower_inside
        m = (X > a0 + step) & (X < a1 - step) & (Y > b0 + step) & (Y < b1 - step)
        Z = np.where(m, Z - drop, Z)
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    i = np.arange(nx * ny).reshape(ny, nx)
    a = i[:-1, :-1].ravel(); b = i[:-1, 1:].ravel(); c = i[1:, 1:].ravel(); d = i[1:, :-1].ravel()
    faces = np.stack([a, b, c, d], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.astype(np.float32).ravel())
    me.loops.add(len(faces) * 4); me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', (np.arange(len(faces)) * 4).astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = True
    return ob


def node(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t); n.location = loc
    for k, v in kw.items():
        if k in n.inputs:
            n.inputs[k].default_value = v
        else:
            setattr(n, k, v)
    return n


def haze_mix(nt, shader_out, haze=(0.42, 0.58, 0.9), dist=60000.0):
    """blend a surface toward sky blue by camera distance (aerial perspective)."""
    cam = node(nt, 'ShaderNodeCameraData', (-600, -500))
    div = node(nt, 'ShaderNodeMath', (-400, -500), operation='DIVIDE')
    nt.links.new(cam.outputs['View Distance'], div.inputs[0]); div.inputs[1].default_value = dist
    ex = node(nt, 'ShaderNodeMath', (-250, -500), operation='MULTIPLY'); ex.inputs[1].default_value = -1
    nt.links.new(div.outputs[0], ex.inputs[0])
    e = node(nt, 'ShaderNodeMath', (-100, -500), operation='EXPONENT'); nt.links.new(ex.outputs[0], e.inputs[0])
    inv = node(nt, 'ShaderNodeMath', (50, -500), operation='SUBTRACT'); inv.inputs[0].default_value = 1
    nt.links.new(e.outputs[0], inv.inputs[1])
    em = node(nt, 'ShaderNodeEmission', (50, -650)); em.inputs['Color'].default_value = (*haze, 1); em.inputs['Strength'].default_value = 1.0
    mix = node(nt, 'ShaderNodeMixShader', (300, -300))
    nt.links.new(inv.outputs[0], mix.inputs[0]); nt.links.new(shader_out, mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    return mix


def snow_material():
    m = bpy.data.materials.new('EverestSnow'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputMaterial', (900, 0))
    geo = node(nt, 'ShaderNodeNewGeometry', (-1400, 0))
    tc = node(nt, 'ShaderNodeTexCoord', (-1400, -300))
    sep = node(nt, 'ShaderNodeSeparateXYZ', (-1200, 0)); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    # slope mask: steep = rock
    nz = node(nt, 'ShaderNodeMath', (-1000, 0), operation='ADD'); nt.links.new(sep.outputs['Z'], nz.inputs[0])
    rn = node(nt, 'ShaderNodeTexNoise', (-1200, -300), noise_dimensions='3D'); rn.inputs['Scale'].default_value = 0.08; rn.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], rn.inputs['Vector'])
    jit = node(nt, 'ShaderNodeMath', (-1000, -250), operation='MULTIPLY_ADD'); jit.inputs[1].default_value = 0.22; jit.inputs[2].default_value = -0.11
    nt.links.new(rn.outputs['Fac'], jit.inputs[0])
    cn = node(nt, 'ShaderNodeTexNoise', (-1200, -450), noise_dimensions='3D'); cn.inputs['Scale'].default_value = 0.006; cn.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], cn.inputs['Vector'])
    cj = node(nt, 'ShaderNodeMath', (-1000, -450), operation='MULTIPLY_ADD'); cj.inputs[1].default_value = 0.8; cj.inputs[2].default_value = -0.42
    nt.links.new(cn.outputs['Fac'], cj.inputs[0])
    jj = node(nt, 'ShaderNodeMath', (-900, -350), operation='ADD'); nt.links.new(jit.outputs[0], jj.inputs[0]); nt.links.new(cj.outputs[0], jj.inputs[1])
    nt.links.new(jj.outputs[0], nz.inputs[1])
    ramp = node(nt, 'ShaderNodeValToRGB', (-800, 0))
    ramp.color_ramp.elements[0].position = 0.74; ramp.color_ramp.elements[1].position = 0.79
    nt.links.new(nz.outputs[0], ramp.inputs[0])
    # snow
    sn_bump_n = node(nt, 'ShaderNodeTexNoise', (-800, -500)); sn_bump_n.inputs['Scale'].default_value = 1.6; sn_bump_n.inputs['Detail'].default_value = 8
    # wind ripples (sastrugi): stretched wave
    mp = node(nt, 'ShaderNodeMapping', (-1000, -700)); mp.inputs['Scale'].default_value = (1.0, 0.18, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wave = node(nt, 'ShaderNodeTexWave', (-800, -750)); wave.inputs['Scale'].default_value = 0.9; wave.inputs['Distortion'].default_value = 6; wave.inputs['Detail'].default_value = 4
    nt.links.new(mp.outputs[0], wave.inputs['Vector']); nt.links.new(tc.outputs['Object'], sn_bump_n.inputs['Vector'])
    addb = node(nt, 'ShaderNodeMath', (-600, -600), operation='MULTIPLY_ADD'); addb.inputs[1].default_value = 0.35
    nt.links.new(wave.outputs['Fac'], addb.inputs[0]); nt.links.new(sn_bump_n.outputs['Fac'], addb.inputs[2])
    bump = node(nt, 'ShaderNodeBump', (-400, -600)); bump.inputs['Strength'].default_value = 0.18; bump.inputs['Distance'].default_value = 0.4
    nt.links.new(addb.outputs[0], bump.inputs['Height'])
    # sparkle: tiny voronoi glints
    vor = node(nt, 'ShaderNodeTexVoronoi', (-800, -1000)); vor.inputs['Scale'].default_value = 9.0
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    glr = node(nt, 'ShaderNodeMapRange', (-600, -1000)); glr.inputs['From Min'].default_value = 0.0; glr.inputs['From Max'].default_value = 0.06
    glr.inputs['To Min'].default_value = 0.05; glr.inputs['To Max'].default_value = 0.55
    nt.links.new(vor.outputs['Distance'], glr.inputs['Value'])
    snow = node(nt, 'ShaderNodeBsdfPrincipled', (-200, -200))
    snow.inputs['Base Color'].default_value = (0.90, 0.93, 0.98, 1)
    snow.inputs['Subsurface Weight'].default_value = 0.25
    snow.inputs['Subsurface Radius'].default_value = (0.8, 1.0, 1.4)
    snow.inputs['Subsurface Scale'].default_value = 0.5
    snow.inputs['Specular IOR Level'].default_value = 0.6
    nt.links.new(glr.outputs[0], snow.inputs['Roughness'])
    nt.links.new(bump.outputs[0], snow.inputs['Normal'])
    # rock (dark schist) + yellow band tint by height + blue ice low down
    rock = node(nt, 'ShaderNodeBsdfPrincipled', (-200, 300))
    rc = node(nt, 'ShaderNodeValToRGB', (-600, 400))
    rc.color_ramp.elements[0].color = (0.035, 0.032, 0.03, 1); rc.color_ramp.elements[1].color = (0.13, 0.11, 0.09, 1)
    nt.links.new(rn.outputs['Fac'], rc.inputs[0])
    rock.inputs['Roughness'].default_value = 0.85
    zsep = node(nt, 'ShaderNodeSeparateXYZ', (-1200, 600)); nt.links.new(geo.outputs['Position'], zsep.inputs[0])
    yb = node(nt, 'ShaderNodeMapRange', (-1000, 600)); yb.inputs['From Min'].default_value = -640; yb.inputs['From Max'].default_value = -760
    nt.links.new(zsep.outputs['Z'], yb.inputs['Value'])
    ybb = node(nt, 'ShaderNodeMath', (-800, 600), operation='PINGPONG'); ybb.inputs[1].default_value = 0.5
    nt.links.new(yb.outputs[0], ybb.inputs[0])
    ybm = node(nt, 'ShaderNodeMath', (-650, 600), operation='MULTIPLY'); ybm.inputs[1].default_value = 2.0
    nt.links.new(ybb.outputs[0], ybm.inputs[0])
    ymix = node(nt, 'ShaderNodeMix', (-400, 500), data_type='RGBA')
    ymix.inputs['B'].default_value = (0.19, 0.12, 0.055, 1)
    nt.links.new(ybm.outputs[0], ymix.inputs['Factor']); nt.links.new(rc.outputs['Color'], ymix.inputs['A'])
    # sedimentary strata: thin bands along height, wobbled by noise, darken/lighten and bump the rock
    sw = node(nt, 'ShaderNodeMath', (-1000, 350), operation='MULTIPLY'); sw.inputs[1].default_value = 3.0
    nt.links.new(rn.outputs['Fac'], sw.inputs[0])
    sa = node(nt, 'ShaderNodeMath', (-850, 350), operation='ADD')
    nt.links.new(zsep.outputs['Z'], sa.inputs[0]); nt.links.new(sw.outputs[0], sa.inputs[1])
    s1 = node(nt, 'ShaderNodeMath', (-700, 350), operation='SINE')
    sm1 = node(nt, 'ShaderNodeMath', (-760, 300), operation='MULTIPLY'); sm1.inputs[1].default_value = 1.9
    nt.links.new(sa.outputs[0], sm1.inputs[0]); nt.links.new(sm1.outputs[0], s1.inputs[0])
    s2 = node(nt, 'ShaderNodeMath', (-700, 250), operation='SINE')
    sm2 = node(nt, 'ShaderNodeMath', (-760, 200), operation='MULTIPLY'); sm2.inputs[1].default_value = 0.53
    nt.links.new(sa.outputs[0], sm2.inputs[0]); nt.links.new(sm2.outputs[0], s2.inputs[0])
    st = node(nt, 'ShaderNodeMath', (-550, 300), operation='ADD')
    nt.links.new(s1.outputs[0], st.inputs[0]); nt.links.new(s2.outputs[0], st.inputs[1])
    sr = node(nt, 'ShaderNodeMapRange', (-450, 300)); sr.inputs['From Min'].default_value = -2; sr.inputs['From Max'].default_value = 2
    sr.inputs['To Min'].default_value = 0.45; sr.inputs['To Max'].default_value = 1.35
    nt.links.new(st.outputs[0], sr.inputs['Value'])
    smul = node(nt, 'ShaderNodeMix', (-300, 450), data_type='RGBA'); smul.blend_type = 'MULTIPLY'
    smul.inputs['Factor'].default_value = 1.0
    nt.links.new(ymix.outputs['Result'], smul.inputs['A'])
    nt.links.new(sr.outputs[0], smul.inputs['B'])
    nt.links.new(smul.outputs['Result'], rock.inputs['Base Color'])
    hsum = node(nt, 'ShaderNodeMath', (-550, 150), operation='MULTIPLY_ADD'); hsum.inputs[1].default_value = 0.25
    nt.links.new(st.outputs[0], hsum.inputs[0]); nt.links.new(rn.outputs['Fac'], hsum.inputs[2])
    rbump = node(nt, 'ShaderNodeBump', (-400, 200)); rbump.inputs['Strength'].default_value = 0.8
    nt.links.new(hsum.outputs[0], rbump.inputs['Height']); nt.links.new(rbump.outputs[0], rock.inputs['Normal'])
    # blue glacier ice in the crevasse band
    ice = node(nt, 'ShaderNodeBsdfPrincipled', (-200, 700))
    ice.inputs['Base Color'].default_value = (0.25, 0.62, 0.95, 1); ice.inputs['Roughness'].default_value = 0.12
    ice.inputs['Transmission Weight'].default_value = 0.2
    ice.inputs['Emission Color'].default_value = (0.2, 0.55, 1.0, 1); ice.inputs['Emission Strength'].default_value = 0.6
    iy = node(nt, 'ShaderNodeMath', (-1000, 800), operation='ADD'); iy.inputs[1].default_value = 1500.0
    nt.links.new(zsep.outputs['Y'], iy.inputs[0])
    ia = node(nt, 'ShaderNodeMath', (-850, 800), operation='ABSOLUTE'); nt.links.new(iy.outputs[0], ia.inputs[0])
    im = node(nt, 'ShaderNodeMapRange', (-700, 800)); im.inputs['From Min'].default_value = 22; im.inputs['From Max'].default_value = 10
    nt.links.new(ia.outputs[0], im.inputs['Value'])
    rmix = node(nt, 'ShaderNodeMixShader', (0, 500))
    nt.links.new(im.outputs[0], rmix.inputs[0]); nt.links.new(rock.outputs[0], rmix.inputs[1]); nt.links.new(ice.outputs[0], rmix.inputs[2])
    mix = node(nt, 'ShaderNodeMixShader', (200, 0))
    nt.links.new(ramp.outputs['Color'], mix.inputs[0])
    nt.links.new(rmix.outputs[0], mix.inputs[1]); nt.links.new(snow.outputs[0], mix.inputs[2])
    hz = haze_mix(nt, mix.outputs[0])
    nt.links.new(hz.outputs[0], out.inputs['Surface'])
    return m


def sky(sun_elev=14.0, sun_rot=200.0, strength=1.0):
    w = bpy.data.worlds.new('Altitude'); w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputWorld', (400, 0))
    bg = node(nt, 'ShaderNodeBackground', (200, 0)); bg.inputs['Strength'].default_value = strength
    s = node(nt, 'ShaderNodeTexSky', (0, 0))
    s.sky_type = 'MULTIPLE_SCATTERING'
    s.altitude = 8849.0
    s.air_density = 1.0; s.aerosol_density = 0.05; s.ozone_density = 3.0
    s.sun_elevation = math.radians(sun_elev); s.sun_rotation = math.radians(sun_rot)
    s.sun_disc = True; s.sun_size = math.radians(0.8); s.sun_intensity = 1.0
    nt.links.new(s.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    bpy.context.scene.world = w
    return s


def sun_vector(elev, rot):
    e = math.radians(elev); r = math.radians(rot)
    return Vector((math.sin(r) * math.cos(e), math.cos(r) * math.cos(e), math.sin(e)))


def cloud_sea(z=-9000.0):
    m = bpy.data.materials.new('CloudSea'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputMaterial', (800, 0))
    tc = node(nt, 'ShaderNodeTexCoord', (-1000, 0))
    n = node(nt, 'ShaderNodeTexNoise', (-800, 0), noise_dimensions='3D'); n.inputs['Scale'].default_value = 0.00012; n.inputs['Detail'].default_value = 12; n.inputs['Roughness'].default_value = 0.62
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    r = node(nt, 'ShaderNodeValToRGB', (-600, 0)); r.color_ramp.elements[0].position = 0.38; r.color_ramp.elements[1].position = 0.58
    nt.links.new(n.outputs['Fac'], r.inputs[0])
    bump = node(nt, 'ShaderNodeBump', (-400, -200)); bump.inputs['Strength'].default_value = 1.0; bump.inputs['Distance'].default_value = 400
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    p = node(nt, 'ShaderNodeBsdfPrincipled', (-200, 0)); p.inputs['Base Color'].default_value = (0.95, 0.95, 0.97, 1)
    p.inputs['Roughness'].default_value = 1.0; p.inputs['Subsurface Weight'].default_value = 0.5
    p.inputs['Subsurface Radius'].default_value = (1, 1, 1); p.inputs['Subsurface Scale'].default_value = 200
    nt.links.new(bump.outputs[0], p.inputs['Normal'])
    tr = node(nt, 'ShaderNodeBsdfTransparent', (-200, 200))
    mix = node(nt, 'ShaderNodeMixShader', (100, 0))
    nt.links.new(r.outputs['Color'], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(p.outputs[0], mix.inputs[2])
    hz = haze_mix(nt, mix.outputs[0], haze=(0.62, 0.72, 0.92), dist=90000.0)
    nt.links.new(hz.outputs[0], out.inputs['Surface'])
    m.blend_method = 'HASHED' if hasattr(m, 'blend_method') else None
    me = bpy.data.meshes.new('CloudSea')
    S = 400000
    me.from_pydata([(-S, -S, z), (S, -S, z), (S, S, z), (-S, S, z)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new('CloudSea', me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(m)
    # second softer layer above for depth
    ob2 = ob.copy(); ob2.location.z = 700; ob2.scale = (1, 1, 1); bpy.context.scene.collection.objects.link(ob2)
    ob2.rotation_euler.z = 0.7
    return ob


def plume(origin=(0, 0, 0), direction=(1, 0.15, 0.05), length=2600, width=260, density=0.02):
    """wind-blown snow plume streaming off the summit (volume box with stretched noise)."""
    m = bpy.data.materials.new('Plume'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputMaterial', (800, 0))
    tc = node(nt, 'ShaderNodeTexCoord', (-1000, 0))
    sep = node(nt, 'ShaderNodeSeparateXYZ', (-800, 300)); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    n = node(nt, 'ShaderNodeTexNoise', (-800, 0), noise_dimensions='3D'); n.inputs['Scale'].default_value = 3.0; n.inputs['Detail'].default_value = 8
    mp = node(nt, 'ShaderNodeMapping', (-900, 0)); mp.inputs['Scale'].default_value = (0.35, 1.6, 1.6)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], n.inputs['Vector'])
    r = node(nt, 'ShaderNodeMapRange', (-600, 0)); r.inputs['From Min'].default_value = 0.45; r.inputs['From Max'].default_value = 0.75
    nt.links.new(n.outputs['Fac'], r.inputs['Value'])
    # fade: strong at root (x=0), thin toward tail; round cross-section
    fx = node(nt, 'ShaderNodeMapRange', (-600, 300)); fx.inputs['From Min'].default_value = 0.0; fx.inputs['From Max'].default_value = 1.0
    fx.inputs['To Min'].default_value = 1.0; fx.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs['X'], fx.inputs['Value'])
    gr = node(nt, 'ShaderNodeTexGradient', (-600, 500), gradient_type='SPHERICAL')
    mp2 = node(nt, 'ShaderNodeMapping', (-800, 500)); mp2.inputs['Location'].default_value = (0, -0.5, -0.5); mp2.inputs['Scale'].default_value = (0.0, 2.0, 2.0)
    sub = node(nt, 'ShaderNodeVectorMath', (-900, 500), operation='SUBTRACT'); sub.inputs[1].default_value = (0, 0.5, 0.5)
    nt.links.new(tc.outputs['Generated'], sub.inputs[0])
    mul = node(nt, 'ShaderNodeVectorMath', (-800, 650), operation='MULTIPLY'); mul.inputs[1].default_value = (0, 2.0, 2.0)
    nt.links.new(sub.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], gr.inputs['Vector'])
    m1 = node(nt, 'ShaderNodeMath', (-400, 200), operation='MULTIPLY'); nt.links.new(r.outputs[0], m1.inputs[0]); nt.links.new(fx.outputs[0], m1.inputs[1])
    m2 = node(nt, 'ShaderNodeMath', (-250, 200), operation='MULTIPLY'); nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(gr.outputs['Fac'], m2.inputs[1])
    m3 = node(nt, 'ShaderNodeMath', (-100, 200), operation='MULTIPLY'); m3.inputs[1].default_value = density
    nt.links.new(m2.outputs[0], m3.inputs[0])
    vol = node(nt, 'ShaderNodeVolumePrincipled', (100, 0)); vol.inputs['Color'].default_value = (1, 1, 1, 1)
    vol.inputs['Anisotropy'].default_value = 0.55
    nt.links.new(m3.outputs[0], vol.inputs['Density'])
    nt.links.new(vol.outputs[0], out.inputs['Volume'])
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object; ob.name = 'Plume'
    d = Vector(direction).normalized()
    ob.scale = (length, width, width)
    ob.rotation_euler = d.to_track_quat('X', 'Z').to_euler()
    ob.location = Vector(origin) + d * (length / 2)
    ob.data.materials.append(m)
    # generated coords start at the root end
    return ob


def build_terrain(fine=None):
    mat = snow_material()
    objs = []
    near = (-1600, 1600, -3400, 500)
    far = grid_mesh('Far', -90000, 90000, -120000, 40000, 300, mat, lower_inside=near, drop=400.0)
    mid = grid_mesh('Mid', *near, 4.0, mat, lower_inside=fine, drop=8.0)
    objs += [far, mid]
    if fine:
        objs.append(grid_mesh('Fine', *fine, 0.8, mat))
    return mat, objs


def setup_render(res=(720, 1280), samples=48, exposure=-0.5):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.volume_bounces = 1
    sc.cycles.transparent_max_bounces = 128
    sc.cycles.volume_step_rate = 4.0
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Punchy' if 'AgX - Punchy' in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'PNG'
