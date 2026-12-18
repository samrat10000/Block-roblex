"""Preview frames for the 8849 Everest snowboard reel.  usage: python shots.py SHOT [W H samples] [--clay]"""
import sys, math, time
sys.path.insert(0, '/home/user/ev')
import bpy
import numpy as np
from mathutils import Vector, Matrix
import terrain as T, world as W, riders as Rd, fx
import poses as PS

SUN = dict(elev=15.0, rot=275.0)   # low morning sun from the east (+X), plume streams east too


def P(x, s, dz=0.0):
    return Vector((x, -s, float(T.H(np.array([x]), np.array([-s]))[0]) + dz))


def on_line(s, off=0.0, dz=0.0):
    return P(float(T.line_x(s)) + off, s, dz)


def travel_at(s, off=0.0, ds=2.0):
    return (on_line(s + ds, off) - on_line(s - ds, off)).normalized()


def normal_at(x, s):
    n = T.normal(np.array([x]), np.array([-s]))
    return Vector((float(n[0][0]), float(n[1][0]), float(n[2][0])))


def cam(loc, target, lens=35, name='Cam', dof=None, fstop=4.0, roll=0.0):
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_end = 600000; c.clip_start = 0.1
    c.sensor_width = 36
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    o.rotation_euler = (q @ Matrix.Rotation(math.radians(roll), 4, 'Z').to_quaternion()).to_euler() if roll else q.to_euler()
    if dof:
        c.dof.use_dof = True; c.dof.focus_distance = dof; c.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o
    return o


def aim(loc, toward, pitch):
    d = Vector(toward) - Vector(loc); d.z = 0; d.normalize()
    p = math.radians(pitch)
    return Vector(loc) + Vector((d.x * math.cos(p), d.y * math.cos(p), math.sin(p))) * 100


def ride_pose(r, lean=-14, lead='Right'):
    if lead == 'Right':
        r.pose(torso=(6, lean, 0), head=(0, 0, 55), larm=(-15, 45, 0), rarm=(20, -62, 0), **Rd.STANCE)
    else:
        r.pose(torso=(6, -lean, 0), head=(0, 0, -55), larm=(20, 62, 0), rarm=(-15, -45, 0), **Rd.STANCE)


def solve_grab(r, side, target_fn, iters=1):
    """grid-search the arm (and torso pitch already set) so the hand end meets the board point."""
    best = None
    for p in range(-40, 181, 8):
        for ro in range(-90, 91, 8):
            for yw in (-30, -15, 0, 15, 30):
                Rd.set_bone(r.arm, side + ' Arm', p, ro, yw)
                bpy.context.view_layer.update()
                d = (r.hand(side) - target_fn()).length
                if best is None or d < best[0]:
                    best = (d, p, ro, yw)
    d, p, ro, yw = best
    for dp in range(-6, 7, 2):
        for dr in range(-6, 7, 2):
            Rd.set_bone(r.arm, side + ' Arm', p + dp, ro + dr, yw)
            bpy.context.view_layer.update()
            dd = (r.hand(side) - target_fn()).length
            if dd < best[0]:
                best = (dd, p + dp, ro + dr, yw)
    Rd.set_bone(r.arm, side + ' Arm', *best[1:])
    bpy.context.view_layer.update()
    return best


def board_point(r, x, y, z=None):
    return lambda: r.board.matrix_world @ Vector((x, y, r.deck if z is None else z))


def base(fine=None, sun=SUN, plume=True, clouds=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat, objs = W.build_terrain(fine)
    W.sky(sun_elev=sun['elev'], sun_rot=sun['rot'])
    if clouds:
        W.cloud_sea()
    if plume:
        W.plume(origin=(60, 40, -14), direction=(0.95, 0.3, 0.03), length=2600, width=200, density=0.008)
    return mat


VEL = []  # (object, world velocity per second) for motion blur


def moving(obj, v):
    VEL.append((obj, Vector(v)))


def gdrag(dx=0.0, dy=0.0):
    """hand-drag target: the snow straight under the shoulder (plus an offset)."""
    def f(sh):
        x, y = sh.x + dx, sh.y + dy
        return Vector((x, y, float(T.H(np.array([x]), np.array([y]))[0]) + 0.05))
    return f


# ------------------------------------------------------------------ shots
def shot_P1():
    """S01 THE TOP: both riders on the summit, sun rising behind them, plume streaming east."""
    base(fine=(-160, 160, -200, 120), sun=dict(elev=19.0, rot=90.0))
    for name, yy in (('Frost-White', -2.8), ('Frost-Black', 2.8)):
        r = Rd.Rider(name, flip_board=True)
        loc = P(0, -yy, -0.25)
        PS.stand(r, lambda r=r, loc=loc, yy=yy: r.place(loc, (0, -1, 0), normal_at(0, -yy) * 0.15 + Vector((0, 0, 0.85))))
    fx.puff('SpinDrift', P(30, 4, 2), (50, 14, 6), density=0.06, scale=3.0)
    tgt = P(0, 0, 2.6)
    cp = tgt + Vector((-17.0, 0.0, -8.0))
    return cam(cp, aim(cp, tgt, 21), lens=28, dof=19, fstop=8)


def shot_P2():
    """S04 HELI WIDE: two riders carving twin S-tracks down the SW face, cloud sea below."""
    sA = 520.0
    base(fine=None)
    ss = np.linspace(60, sA, 140)
    RP = []
    for name, off, ph, s_at in (('Frost-White', -7, 0.0, sA), ('Frost-Black', 9, 1.6, sA - 22)):
        pts = []
        for s in ss[ss <= s_at]:
            o = off + 11 * math.sin(s / 24.0 + ph)
            pts.append(tuple(P(float(T.line_x(s)) + o, s)))
        fx.track(f'trk_{name}', pts, width=1.3)
        r = Rd.Rider(name, flip_board=True)
        o = off + 11 * math.sin(s_at / 24.0 + ph)
        x = float(T.line_x(s_at)) + o
        tr = (P(x + 11 * math.cos(s_at / 24 + ph) / 24 * 2, s_at + 2) - P(x, s_at)).normalized()
        edge, rl = ('toe', 34) if name == 'Frost-White' else ('heel', -32)
        PS.ride(r, lambda r=r, x=x, tr=tr, rl=rl: r.place(P(x, s_at, 0.1), tr, normal_at(x, s_at), roll=rl), edge,
                drag=gdrag() if edge == 'toe' else None)
        moving(r.root, tr * 22)
        RP.append(P(x, s_at, 1.0))
        fx.spray(f'spr_{name}', tuple(P(x, s_at, 0.4)), tuple(-tr + Vector((0.4, 0, 0.3))), (0, 0, 1),
                 count=3000, length=9, spread=0.35, rmax=0.3)
    c = on_line(sA - 25)
    tgt = (RP[0] + RP[1]) / 2
    cp = tgt + Vector((-48, -70, 40))
    cp.z = max(cp.z, float(T.H(cp.x, cp.y)) + 25)
    return cam(cp, tgt + Vector((0, 0, 1.5)), lens=50)


def sun_toward(cpos, target, delev=0.0):
    d = Vector(target) - Vector(cpos)
    rot = math.degrees(math.atan2(d.x, d.y))
    el = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))) + delev
    return dict(elev=el, rot=rot)


def shot_P3():
    """S05 FPV CHASE: low and tight behind Frost White, Frost Black ahead, spray in the lens."""
    s0 = 640.0
    x0 = float(T.line_x(s0))
    base(fine=(x0 - 120, x0 + 120, -s0 - 180, -s0 + 60))
    tr = travel_at(s0)
    n = normal_at(x0, s0)
    side = n.cross(tr).normalized()
    w = Rd.Rider('Frost-White', flip_board=True)
    PS.ride(w, lambda: w.place(P(x0, s0, 0.1), tr, n, roll=36), 'toe', drag=gdrag())
    b = Rd.Rider('Frost-Black', flip_board=True)
    s1 = s0 + 24
    PS.ride(b, lambda: b.place(on_line(s1, 7, 0.1), travel_at(s1, 7), normal_at(float(T.line_x(s1)) + 7, s1), roll=-30), 'heel')
    moving(w.root, tr * 24); moving(b.root, travel_at(s1, 7) * 24)
    sm = fx.spray_mat()
    fx.spray('sprW', tuple(P(x0, s0, 0.25) - tr * 1.6 + side * 0.6), tuple((-tr * 0.6 + side * 0.8 + n * 0.5).normalized()), tuple(n),
             count=9000, length=7, spread=0.45, lift=0.4, rmin=0.015, rmax=0.07, stretch=6, mat=sm)
    fx.spray('sprB', tuple(on_line(s1, 7, 0.25) - travel_at(s1, 7) * 1.6), tuple((-travel_at(s1, 7) * 0.7 - side * 0.6 + n * 0.5).normalized()), tuple(n),
             count=7000, length=6, spread=0.45, rmin=0.015, rmax=0.07, stretch=6, seed=4, mat=sm)
    fx.puff('puffW', P(x0, s0, 1.0) - tr * 4 + side * 1.5, (7, 7, 3), density=0.3, scale=3)
    cpos = P(x0, s0, 0) - tr * 12 - side * 1.5 + n * 4.5
    c = cam(cpos, P(x0, s0, 1.6) + tr * 10, lens=24, dof=(cpos - P(x0, s0, 2)).length, fstop=2.8, roll=-6)
    moving(c, tr * 24)
    return c


def shot_P4():
    """S06 SLASH: Frost Black lays a heelside slash, spray wall backlit by the low sun."""
    s0 = 800.0
    x0 = float(T.line_x(s0)) + 4
    base(fine=(x0 - 120, x0 + 120, -s0 - 120, -s0 + 120))
    n = normal_at(x0, s0)
    sunv = W.sun_vector(SUN['elev'], SUN['rot'])
    sh = Vector((sunv.x, sunv.y, 0)).normalized()
    side = (sh - n * sh.dot(n)).normalized()
    tr = side.cross(n).normalized()
    R = P(x0, s0, -0.4)
    b = Rd.Rider('Frost-Black', flip_board=True)
    PS.ride(b, lambda: b.place(R + n * 0.6, tr, (n * 0.6 + Vector((0, 0, 0.4))).normalized(), roll=40), 'toe', drag=gdrag())
    moving(b.root, tr * 16)
    edge = R + n * 0.3 + side * 0.8
    fan_dir = (side * 0.8 + n * 0.85 - tr * 0.25).normalized()
    fx.spray('wall', tuple(edge), tuple(fan_dir), tuple(-tr), count=22000, length=10, spread=0.5, lift=0.2,
             gravity=0.6, rmin=0.02, rmax=0.12, stretch=3.5, width_dir=tuple(tr), width=4.2, mat=fx.spray_mat(glow=0.08))
    fx.puff('wallpuff', edge + fan_dir * 4, (9, 9, 7), density=0.35, scale=2.5, anis=0.75)
    cpos = R - sh * 15 + tr * 4
    cpos = P(cpos.x, -cpos.y, 1.6)
    look = R + Vector((0, 0, 2.6)) + sh * 2.5
    return cam(cpos, look, lens=30, dof=(cpos - R).length, fstop=4)


def shot_P5():
    """S07 KICKER: Frost White mid-air, backside spin with an indy grab, deep sky above, cloud sea below."""
    s0 = 420.0
    x0 = float(T.line_x(s0))
    mat = base(fine=(x0 - 120, x0 + 120, -s0 - 120, -s0 + 120))
    n = normal_at(x0, s0)
    tr = travel_at(s0)
    k, lip = fx.kicker('K1', P(x0, s0 - 14, -0.6), tr, n, length=15, width=12, height=5.5, mat=mat)
    w = Rd.Rider('Frost-White', flip_board=True)
    up = Vector((0, 0, 1))
    air = lip + tr * 9 + up * 6.5
    res = PS.method(w, lambda: w.place(air, tr, (up * 0.75 + n * 0.25), spin=140, roll=-8))
    moving(w.root, tr * 14 + up * 2)
    print('grab', res)
    fx.spray('lipdust', tuple(lip + tr * 0.5), tuple((tr + up * 0.6).normalized()), tuple(up), count=2500, length=6,
             spread=0.25, rmin=0.01, rmax=0.05, stretch=5, gravity=0.1)
    side = n.cross(tr).normalized()
    cpos = air - side * 17.0 - tr * 6.0 - up * 4.5
    c = cam(cpos, air - up * 1.0, lens=34, dof=(cpos - air).length, fstop=5.6, roll=6)
    moving(c, tr * 14 + up * 2)
    return c


def shot_P6():
    """S09 YELLOW BAND: Frost Black front-flips off the rock band, silhouetted against the sun."""
    s0 = T.CLIFF_S
    x0 = float(T.line_x(s0)) + 10
    base(fine=(x0 - 120, x0 + 120, -s0 - 160, -s0 + 100))
    top = P(x0, s0 - 6)
    tr = travel_at(s0)
    up = Vector((0, 0, 1))
    b = Rd.Rider('Frost-Black', flip_board=True)
    th = Vector((tr.x, tr.y, 0)).normalized()
    air = top + th * 11 + up * 1.0
    PS.indy(b, lambda: b.place(air, th, up, nose=-140))
    moving(b.root, th * 14 - up * 4)
    sd = Vector((-th.y, th.x, 0))
    cpos = top - th * 7 + up * 4.5 + sd * 3.5
    W.sky(sun_elev=SUN['elev'], sun_rot=SUN['rot'])
    fx.spray('drop', tuple(top + tr * 2 + up * 0.5), tuple((tr + up * 0.2).normalized()), tuple(up), count=5000, length=12,
             spread=0.2, rmin=0.02, rmax=0.09, stretch=4, gravity=0.8)
    return cam(cpos, air - up * 4.0 + th * 3, lens=20, dof=(cpos - air).length, fstop=8, roll=-4)


def shot_P7():
    """S10 THE GAP: from inside the crevasse, both riders sail over the blue ice slot."""
    s0 = T.GAP_S
    x0 = float(T.line_x(s0))
    base(fine=(x0 - 90, x0 + 90, -s0 - 90, -s0 + 90), plume=False)
    tr = travel_at(s0)
    up = Vector((0, 0, 1))
    lipz = P(x0, s0 - 14).z
    for name, off, h, sp in (('Frost-White', -4.0, 14.0, 0), ('Frost-Black', 4.5, 16.0, 25)):
        r = Rd.Rider(name, flip_board=True)
        p = on_line(s0, off); p.z = lipz - 10 + h
        pl = lambda r=r, p=p, sp=sp: r.place(p, tr, up, spin=sp, roll=8)
        (PS.method if name == 'Frost-White' else PS.indy)(r, pl)
        moving(r.root, tr * 20)
    bottom = on_line(s0, 0)
    fx.spray('fall', tuple(on_line(s0 - 3, 0) + up * (lipz - bottom.z - 10)), (0, 0, -1), (0, 1, 0), count=4000, length=20, spread=0.1,
             gravity=0.0, rmin=0.01, rmax=0.04, stretch=8, width_dir=(1, 0, 0), width=12)
    xs, ys = np.meshgrid(np.linspace(x0 - 4, x0 + 4, 33), np.linspace(-s0 - 6, -s0 + 6, 49))
    zz = T.H(xs, ys); i = np.argmin(zz)
    cpos = Vector((xs.ravel()[i], ys.ravel()[i], lipz - 16.0))
    print('crevasse depth', lipz - cpos.z)
    return cam(cpos, Vector((x0, -s0, lipz)) + up * 6, lens=17)


def shot_P8():
    """S12 THE CROSS: twin kickers, both riders cross in the air making an X, low gold sun between them."""
    s0 = 2150.0
    x0 = float(T.line_x(s0))
    mat = base(fine=(x0 - 140, x0 + 140, -s0 - 140, -s0 + 120))
    n = normal_at(x0, s0)
    tr = travel_at(s0)
    side = n.cross(tr).normalized()
    up = Vector((0, 0, 1))
    lips = []
    for sg in (-1, 1):
        d = (tr - side * sg * 0.5).normalized()
        k, lip = fx.kicker(f'K{sg}', P(x0 + side.x * sg * 14, s0 - 16, -0.6), d, n, length=14, width=10, height=5.0, mat=mat)
        lips.append((lip, d))
    cross = (lips[0][0] + lips[1][0]) / 2 + tr * 7 + up * 8.0
    w = Rd.Rider('Frost-White', flip_board=True)
    pw = cross - tr * 2.5 + up * 1.0
    res = PS.method(w, lambda: w.place(pw, tr, up, spin=200, roll=-10))
    moving(w.root, tr * 12)
    print('grab', res)
    b = Rd.Rider('Frost-Black', flip_board=True)
    PS.layout(b, lambda: b.place(cross + tr * 2.5 - up * 0.5, tr, up, nose=-170, spin=10))
    moving(b.root, tr * 12)
    cpos = cross - side * 24 - up * 7.5
    sn = sun_toward(cpos, cross + up * 1.5, delev=-1.5)
    W.sky(sun_elev=sn['elev'], sun_rot=sn['rot'])
    print('P8 sun', sn)
    c = cam(cpos, cross + up * 1.8, lens=32, dof=(cpos - cross).length, fstop=8)
    moving(c, tr * 12)
    return c


SHOTS = {k[5:]: v for k, v in globals().items() if k.startswith('shot_')}

if __name__ == '__main__':
    a = sys.argv[1:]
    name = a[0]
    res = (int(a[1]), int(a[2])) if len(a) > 2 else (540, 960)
    spp = int(a[3]) if len(a) > 3 else 24
    t = time.time()
    c = SHOTS[name]()
    W.setup_render(res, spp, exposure=-1.6)
    sc0 = bpy.context.scene
    if VEL:
        sc0.render.use_motion_blur = True
        sc0.render.motion_blur_shutter = 0.5
        try:
            sc0.render.motion_blur_position = 'END'
        except Exception as e:
            print('mb pos', e)
        for o, v in VEL:
            o.keyframe_insert('location', frame=1)
            o.location = o.location - v / 24.0
            o.keyframe_insert('location', frame=0)
            o.location = o.location + v / 24.0
        sc0.frame_set(1)
    bpy.context.scene.render.filepath = f'/home/user/ev/out/{name}.png'
    print('build', round(time.time() - t, 1))
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.name.startswith('ROOT_'):
            for z in (0, 5.6):
                v = world_to_camera_view(sc, sc.camera, o.matrix_world @ Vector((0, 0, z)))
                print('SCREEN', o.name, z, round(v.x, 3), round(v.y, 3), round(v.z, 1))
    bpy.ops.render.render(write_still=True)
    print('total', round(time.time() - t, 1))
