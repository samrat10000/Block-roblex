"""Natural riding poses for the R6 rigs, built in rider (armature) space so legs stay on the board
whatever the torso does. Rider frame: faces -Y (toe edge), board nose at +X, up +Z. NB the rig's 'Right Arm'/'Right Leg' sit at +X (nose side),
so Right is the lead arm/leg and Left the rear."""
import math, bpy
from mathutils import Vector, Matrix, Euler
import riders as Rd


def E(p=0.0, r=0.0, y=0.0):
    return Euler((math.radians(p), math.radians(r), math.radians(y)), 'YXZ').to_matrix()


def set_arm_space(r, bone, R3):
    """give a bone the armature-space rotation R3 (relative to its rest), keeping its head where the parent puts it."""
    bpy.context.view_layer.update()
    pb = r.arm.pose.bones[bone]
    head = pb.matrix.translation.copy()
    M = (R3 @ pb.bone.matrix_local.to_3x3()).to_4x4()
    M.translation = head
    pb.matrix = M
    bpy.context.view_layer.update()


def body(r, torso=(0, 0, 0), head=(0, 0, 0), legs=0.0, spread=9.8, legs_yaw=0.0, lsplit=0.0):
    """torso/head as (pitch fwd, roll, yaw-open-to-nose) in rider space. legs: world pitch (negative = shins forward).
    lsplit: extra pitch difference front/back leg (tweak)."""
    for b in Rd.BONES:
        r.arm.pose.bones[b].rotation_quaternion = (1, 0, 0, 0)
    set_arm_space(r, 'Torso', E(*torso))
    set_arm_space(r, 'Head', E(*head))
    set_arm_space(r, 'Left Leg', E(legs - lsplit, spread, legs_yaw))
    set_arm_space(r, 'Right Leg', E(legs + lsplit, -spread, legs_yaw))


def local(r, v):
    """rider-space point -> world (root frame, origin at board centre)."""
    return r.root.matrix_world @ Vector(v)


def aim(r, side, v):
    return Rd.aim_arm(r, side, local(r, v))


# ---------- poses -----------------------------------------------------------------------------
def ride(r, place, edge='toe', angle=0.0, drag=None, drag_side='Left'):
    """carving stance. edge toe: hips and shoulders over the toe edge, knees driven forward.
    heel: sits back toward the heel edge, chest up. drag: 'Left'/'Right' hand reaches the snow on the inside of the turn."""
    if edge == 'toe':
        body(r, torso=(14, 0, 22), head=(4, 0, 70), legs=-16)
    else:
        body(r, torso=(24, 0, 30), head=(-14, 0, 72), legs=16)
    place()
    # lead arm reaches down the line over the nose, rear arm low behind the back hip
    aim(r, 'Right', (3.4, -0.9 if edge == 'toe' else 0.4, 2.4))
    aim(r, 'Left', (-2.6, -1.0 if edge == 'toe' else 1.0, 1.4))
    if drag:
        sh = r.arm.matrix_world @ r.arm.pose.bones[drag_side + ' Arm'].head
        tgt = drag(sh) if callable(drag) else None
        return Rd.aim_arm(r, drag_side, tgt)
    return 0.0


def stand(r, place):
    """summit: relaxed, weight on the back foot, head up to the horizon, rear hand on the hip side."""
    body(r, torso=(4, 3, 12), head=(-8, 0, 28), legs=2)
    place()
    aim(r, 'Right', (1.9, -0.5, 0.6))
    aim(r, 'Left', (-1.8, 0.2, 0.8))


def method(r, place):
    """method: front hand grabs the heel edge between the feet, board pulled up and tweaked behind, chest arched."""
    best = None
    for tp in range(-30, 16, 3):
        for lp in range(10, 100, 4):
            body(r, torso=(tp, 0, 35), head=(-10, 0, 75), legs=lp, lsplit=-10)
            place()
            mid = (r.bxL + r.bxR) / 2
            tgt = r.board.matrix_world @ Vector((mid + 0.15, r.by1 + 0.05, -0.5))
            sh = r.arm.matrix_world @ r.arm.pose.bones['Right Arm'].head
            d = abs((tgt - sh).length - 1.95)
            if best is None or d < best[0]:
                best = (d, tp, lp)
    d, tp, lp = best
    body(r, torso=(tp, 0, 35), head=(-10, 0, 75), legs=lp, lsplit=-10)
    place()
    mid = (r.bxL + r.bxR) / 2
    g = Rd.aim_arm(r, 'Right', r.board.matrix_world @ Vector((mid + 0.15, r.by1 + 0.05, -0.5)))
    aim(r, 'Left', (-2.2, 1.2, 5.6))
    return tp, lp, g


def indy(r, place):
    """indy tuck: knees pulled to the chest, rear hand on the toe edge between the feet, front arm out for balance."""
    best = None
    for tp in range(15, 70, 3):
        for lp in range(-120, -20, 4):
            body(r, torso=(tp, 0, 20), head=(-tp * 0.5, 0, 60), legs=lp)
            place()
            mid = (r.bxL + r.bxR) / 2
            tgt = r.board.matrix_world @ Vector((mid - 0.2, r.by0 - 0.05, -0.5))
            sh = r.arm.matrix_world @ r.arm.pose.bones['Left Arm'].head
            d = abs((tgt - sh).length - 1.95)
            if best is None or d < best[0]:
                best = (d, tp, lp)
    d, tp, lp = best
    body(r, torso=(tp, 0, 20), head=(-tp * 0.5, 0, 60), legs=lp)
    place()
    mid = (r.bxL + r.bxR) / 2
    g = Rd.aim_arm(r, 'Left', r.board.matrix_world @ Vector((mid - 0.2, r.by0 - 0.05, -0.5)))
    aim(r, 'Right', (3.4, -1.6, 4.4))
    return tp, lp, g


def layout(r, place):
    """laid-out flip: body long and straight, arms spread wide, head looking for the landing."""
    body(r, torso=(-8, 0, 10), head=(-25, 0, 20), legs=6)
    place()
    aim(r, 'Right', (5.0, 0.4, 3.4))
    aim(r, 'Left', (-5.0, 0.4, 3.0))


# ---------- pose specs for animation: blendable dicts ------------------------------------------
GROUND = None  # set by the shot: callable(x, y) -> ground z


def spec(torso, head, legs, lsplit=0.0, R=None, L=None, spread=9.8):
    return dict(torso=torso, head=head, legs=legs, lsplit=lsplit, spread=spread,
                R=[(1.0, R)] if R else [], L=[(1.0, L)] if L else [])


FLAT = spec((8, 0, 24), (0, 0, 66), -6, R=('rs', (3.4, -0.5, 2.6)), L=('rs', (-2.6, -0.2, 1.5)))
TOE = spec((14, 0, 22), (4, 0, 70), -16, R=('rs', (3.4, -0.9, 2.4)), L=('rs', (-2.6, -1.0, 1.4)))
HEEL = spec((24, 0, 30), (-14, 0, 72), 16, R=('rs', (3.4, 0.4, 2.4)), L=('rs', (-2.6, 1.0, 1.4)))
STAND = spec((4, 3, 12), (-8, 0, 28), 2, R=('rs', (1.9, -0.5, 0.6)), L=('rs', (-1.8, 0.2, 0.8)))
CROUCH = spec((30, 0, 20), (-20, 0, 60), -30, R=('rs', (3.0, -1.4, 2.0)), L=('rs', (-2.4, -1.2, 1.8)))
LAYOUT = spec((-8, 0, 10), (-25, 0, 20), 6, R=('rs', (5.0, 0.4, 3.4)), L=('rs', (-5.0, 0.4, 3.0)))
TOE_DRAG = dict(TOE, L=[(1.0, ('ground', (-0.4, -0.6)))])


def grab_params(r, kind):
    """search (once per rider) torso/leg pitch that puts the grab point one arm-length from the shoulder."""
    key = '_gp_' + kind
    if key in r.__dict__:
        return r.__dict__[key]
    pl = lambda: r.place(Vector((0, 0, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)))
    res = (method if kind == 'method' else indy)(r, pl)
    r.__dict__[key] = res[:2]
    return res[:2]


def METHOD(r):
    tp, lp = grab_params(r, 'method')
    return spec((tp, 0, 35), (-10, 0, 75), lp, lsplit=-10, R=('board', (0.15, 'heel')), L=('rs', (-2.2, 1.2, 5.6)))


def INDY(r):
    tp, lp = grab_params(r, 'indy')
    return spec((tp, 0, 20), (-tp * 0.5, 0, 60), lp, L=('board', (-0.2, 'toe')), R=('rs', (3.4, -1.6, 4.4)))


def mix(a, b, w):
    w = max(0.0, min(1.0, w))
    lt = lambda x, y: tuple(xx * (1 - w) + yy * w for xx, yy in zip(x, y))
    return dict(torso=lt(a['torso'], b['torso']), head=lt(a['head'], b['head']),
                legs=a['legs'] * (1 - w) + b['legs'] * w, lsplit=a['lsplit'] * (1 - w) + b['lsplit'] * w,
                spread=a['spread'] * (1 - w) + b['spread'] * w,
                R=[(k * (1 - w), t) for k, t in a['R']] + [(k * w, t) for k, t in b['R']],
                L=[(k * (1 - w), t) for k, t in a['L']] + [(k * w, t) for k, t in b['L']])


def _resolve(r, side, t):
    kind, v = t
    if kind == 'rs':
        return local(r, v)
    if kind == 'board':
        mid = (r.bxL + r.bxR) / 2
        y = r.by1 + 0.05 if v[1] == 'heel' else r.by0 - 0.05
        return r.board.matrix_world @ Vector((mid + v[0], y, -0.5))
    if kind == 'ground':
        sh = r.arm.matrix_world @ r.arm.pose.bones[side + ' Arm'].head
        x, y = sh.x + v[0], sh.y + v[1]
        return Vector((x, y, GROUND(x, y) + 0.05))
    raise ValueError(kind)


def apply(r, place, s):
    body(r, torso=s['torso'], head=s['head'], legs=s['legs'], spread=s['spread'], lsplit=s['lsplit'])
    place()
    for side in ('Right', 'Left'):
        lst = [(k, t) for k, t in s['R' if side == 'Right' else 'L'] if k > 1e-4]
        if not lst:
            continue
        tot = sum(k for k, _ in lst)
        p = sum((_resolve(r, side, t) * (k / tot) for k, t in lst), Vector((0, 0, 0)))
        Rd.aim_arm(r, side, p)


ABDUCT = 0.35   # max sideways (away from the body) share of an arm direction; R6 arms open a gap past this


def _limit(r, side, p):
    """keep the arm from swinging out sideways past ABDUCT so the shoulder block stays on the torso."""
    bpy.context.view_layer.update()
    A = r.arm.matrix_world
    tb = r.arm.pose.bones['Torso']
    TM = A @ tb.matrix
    R = TM.to_3x3().normalized()
    sh = A @ r.arm.pose.bones[side + ' Arm'].head
    lat = R.inverted() @ (sh - TM.translation)
    sgn = 1.0 if lat.x > 0 else -1.0
    d = R.inverted() @ (p - sh)
    L = d.length
    if L < 1e-6:
        return p
    out = sgn * d.x
    if out > ABDUCT * L:
        d.x = sgn * ABDUCT * L
        rest = Vector((0, d.y, d.z))
        k = math.sqrt(max(L * L - d.x * d.x, 1e-9)) / max(rest.length, 1e-6)
        d = Vector((d.x, d.y * k, d.z * k))
    return sh + R @ d


def apply(r, place, s):
    body(r, torso=s['torso'], head=s['head'], legs=s['legs'], spread=s['spread'], lsplit=s['lsplit'])
    place()
    for side in ('Right', 'Left'):
        lst = [(k, t) for k, t in s['R' if side == 'Right' else 'L'] if k > 1e-4]
        if not lst:
            continue
        tot = sum(k for k, _ in lst)
        p = sum((_resolve(r, side, t) * (k / tot) for k, t in lst), Vector((0, 0, 0)))
        if not any(t[0] == 'board' for _, t in lst):
            p = _limit(r, side, p)
        Rd.aim_arm(r, side, p)
