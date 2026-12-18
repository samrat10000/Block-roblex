"""Frost White / Frost Black as snowboard riders: R6 rig + board under the feet, bindings, pose helpers."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector, Euler, Quaternion

RIG = '/mnt/project-files/block-roblex/rig/{}.fbx'
BONES = ['Torso', 'Head', 'Left Arm', 'Right Arm', 'Left Leg', 'Right Leg']


def set_bone(arm, bone, pitch=0.0, roll=0.0, yaw=0.0):
    """armature-space rotation: pitch about +X (forward swing toward -Y), roll about +Y, yaw about +Z (degrees)."""
    pb = arm.pose.bones[bone]
    B = pb.bone.matrix_local.to_3x3()
    R = Euler((math.radians(pitch), math.radians(roll), math.radians(yaw)), 'YXZ').to_matrix()
    pb.rotation_quaternion = (B.inverted() @ R @ B).to_quaternion()


def _canon(verts):
    c = verts.mean(0)
    u, s, vt = np.linalg.svd(verts - c, full_matrices=False)
    ax = vt  # rows: length, width, thickness
    if np.linalg.det(ax) < 0:
        ax[2] *= -1
    return c, ax


def bindings_mat():
    m = bpy.data.materials.new('Binding'); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (0.02, 0.02, 0.022, 1); p.inputs['Roughness'].default_value = 0.45
    p.inputs['Coat Weight'].default_value = 0.3
    return m


def load(name, tint_top=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=RIG.format(name))
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    arm.name = 'RIG_' + name
    for o in new:
        if o.type == 'MESH':
            o.name = f'{name}_{o.name.split(".")[0]}'
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    board = [o for o in new if o.type == 'MESH' and 'Snowboard' in o.name][0]
    # free the board from the rig and bake it into a canonical frame:
    # length along +X, width along +Y, thickness along +Z, top deck at z=0, centred.
    mw = board.matrix_world.copy()
    for md in list(board.modifiers):
        board.modifiers.remove(md)
    board.parent = None
    board.matrix_world = mw
    me = board.data
    me.transform(mw)
    board.matrix_world = Matrix.Identity(4)
    v = np.array([vv.co[:] for vv in me.vertices])
    c, ax = _canon(v)
    R = Matrix([list(ax[0]), list(ax[1]), list(ax[2])])
    M = R.to_4x4() @ Matrix.Translation(Vector(-c))
    me.transform(M)
    v = np.array([vv.co[:] for vv in me.vertices])
    board.vertex_groups.clear()
    return arm, board, new, v


def finish_board(board, flip=False):
    me = board.data
    if flip:
        me.transform(Matrix.Rotation(math.pi, 4, 'X'))
    v = np.array([vv.co[:] for vv in me.vertices])
    top = v[:, 2].max()
    me.transform(Matrix.Translation((0, 0, -top)))
    v = np.array([vv.co[:] for vv in me.vertices])
    return v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max(), v[:, 2].min()


def add_binding(board, x, mat, name):
    """highback + base + two straps, built in board space at position x (feet face -Y, toes at -Y)."""
    objs = []
    def box(nm, loc, size, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.active_object; o.name = nm
        o.scale = size; o.location = loc; o.rotation_euler = rot
        bev = o.modifiers.new('bev', 'BEVEL'); bev.width = 0.05; bev.segments = 2
        o.data.materials.append(mat)
        o.parent = board
        objs.append(o)
        return o
    box(name + '_base', (x, 0.0, 0.05), (1.12, 1.15, 0.1))
    box(name + '_high', (x, 0.62, 0.62), (1.1, 0.12, 1.15), (math.radians(-12), 0, 0))
    box(name + '_strapA', (x, -0.12, 1.35), (1.16, 0.55, 0.16))
    box(name + '_strapB', (x, -0.38, 0.28), (1.16, 0.3, 0.28))
    return objs


class Rider:
    def __init__(self, name, flip_board=False):
        self.name = name
        self.arm, self.board, self.objs, _ = load(name)
        self.bx0, self.bx1, self.by0, self.by1, self.bz0 = finish_board(self.board, flip_board)
        self.root = bpy.data.objects.new('ROOT_' + name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.arm.parent = self.root
        self.board.parent = self.root
        v = np.array([vv.co[:] for vv in self.board.data.vertices])
        hi = v[:, 2] > -0.3
        self.bxL = float(v[hi & (v[:, 0] < -0.1), 0].mean()); self.bxR = float(v[hi & (v[:, 0] > -0.1), 0].mean())
        self.by = float(v[hi, 1].mean())
        self.deck = float(np.percentile(v[np.abs(v[:, 0] + 0.1) < 0.3, 2], 95))

    # -- posing -------------------------------------------------------
    def pose(self, torso=(0, 0, 0), head=(0, 0, 0), larm=(0, 0, 0), rarm=(0, 0, 0), lleg=(0, 0, 0), rleg=(0, 0, 0)):
        for b, p in zip(BONES, (torso, head, larm, rarm, lleg, rleg)):
            set_bone(self.arm, b, *p)
        bpy.context.view_layer.update()

    def foot(self, side):
        pb = self.arm.pose.bones[side + ' Leg']
        m = self.arm.matrix_world @ pb.matrix  # bone frame in world, Y along bone (head->tail = downwards)
        bottom = m @ Vector((0, 2.0, 0))
        down = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        fwd = (m.to_3x3() @ Vector((0, 0, -1))).normalized()
        return bottom, down, fwd

    def foot_drop(self):
        a = self.arm
        L = a.pose.bones['Left Leg'].matrix @ Vector((0, 2.0, 0))
        R = a.pose.bones['Right Leg'].matrix @ Vector((0, 2.0, 0))
        return (L.z + R.z) / 2

    def hand(self, side):
        pb = self.arm.pose.bones[side + ' Arm']
        m = self.arm.matrix_world @ pb.matrix
        return m @ Vector((0, 1.95, 0))

    def stick_board(self):
        """place the board so its binding centres sit under the feet (board +X from left foot to right foot)."""
        bpy.context.view_layer.update()
        L, dl, fl = self.foot('Left'); R, dr, fr = self.foot('Right')
        x = (R - L).normalized()
        up = -(dl + dr)
        up = (up - x * up.dot(x)).normalized()
        y = up.cross(x).normalized()
        z = x.cross(y)
        M = Matrix((x, y, z)).transposed().to_4x4()
        mid_board = Vector(((self.bxL + self.bxR) / 2, self.by, self.deck))
        M.translation = (L + R) / 2 - M.to_3x3() @ mid_board
        self.board.matrix_world = M
        bpy.context.view_layer.update()

    def place(self, loc, travel, up, spin=0.0, flip=0.0, roll=0.0, nose=0.0):
        """put the rider so the board centre is at loc, board long axis along travel, deck normal up.
        spin: yaw about up (deg), flip: rotation about travel-perpendicular axis, roll about travel axis."""
        up = Vector(up).normalized()
        t = (Vector(travel) - up * Vector(travel).dot(up)).normalized()
        side = up.cross(t).normalized()
        # rider local frame: X = travel (board length), Z = up, rider faces local -Y = -side... faces toe edge
        B = Matrix((t, side, up)).transposed()
        rot = (Matrix.Rotation(math.radians(spin), 3, 'Z') @ Matrix.Rotation(math.radians(flip), 3, 'Y')
               @ Matrix.Rotation(math.radians(roll), 3, 'X') @ Matrix.Rotation(math.radians(nose), 3, 'Y'))
        M = (B @ rot).to_4x4()
        # root is at the board centre; the rig hips sit 2 + lift above
        M.translation = Vector(loc)
        self.root.matrix_world = M
        self.arm.matrix_parent_inverse = Matrix.Identity(4)
        self.arm.location = ((self.bxL + self.bxR) / 2, self.by, self.deck - self.bz0 - self.foot_drop())
        self.arm.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        self.stick_board()


STANCE = dict(lleg=(0, 9.8, 0), rleg=(0, -9.8, 0))


def aim_arm(r, side, target):
    """point the arm bone straight at a world target (keeps the shoulder fixed). returns the leftover gap."""
    bpy.context.view_layer.update()
    pb = r.arm.pose.bones[side + ' Arm']
    A = r.arm.matrix_world
    tl = A.inverted() @ Vector(target)
    m = pb.matrix.copy()
    head = m.translation.copy()
    R0 = m.to_3x3()
    want = (tl - head).normalized()
    # twist-stable aim: keep the arm's lateral (X) axis as close as possible to where the body holds it, so the
    # block never spins about its own length when the target swings overhead
    xr = R0.col[0].normalized()
    x = xr - want * xr.dot(want)
    if x.length < 1e-3:
        zr = R0.col[2].normalized(); z = zr - want * zr.dot(want); z.normalize(); x = want.cross(z)
    x.normalize()
    z = x.cross(want)
    sc = R0.to_scale()
    N3 = Matrix((x * sc.x, want * sc.y, z * sc.z)).transposed()
    nm = N3.to_4x4()
    nm.translation = head
    pb.matrix = nm
    bpy.context.view_layer.update()
    return (r.hand(side) - Vector(target)).length


def tuck_grab(r, side, edge, x_off=0.25, torsos=range(10, 76, 5), legs=range(-170, -29, 5), place=None, extra=None):
    """search torso/leg pitch so the board edge point is one arm-length from the shoulder, then aim the arm.
    edge: 'toe' or 'heel'. place: callable that re-places the rider (keeps board under feet). extra: dict of other bones."""
    best = None
    for tp in torsos:
        for lp in legs:
            pose = dict(torso=(tp, 0, 0), head=(-tp * 0.6, 0, 0), lleg=(lp, 9.8, 0), rleg=(lp, -9.8, 0))
            if extra:
                pose.update(extra)
            r.pose(**pose)
            place()
            mid = (r.bxL + r.bxR) / 2
            y = r.by0 - 0.05 if edge == 'toe' else r.by1 + 0.05
            tgt = r.board.matrix_world @ Vector((mid + (x_off if side == 'Right' else -x_off), y, -0.5))
            sh = r.arm.matrix_world @ r.arm.pose.bones[side + ' Arm'].head
            d = abs((tgt - sh).length - 2.0)
            if best is None or d < best[0]:
                best = (d, tp, lp)
    d, tp, lp = best
    pose = dict(torso=(tp, 0, 0), head=(-tp * 0.6, 0, 0), lleg=(lp, 9.8, 0), rleg=(lp, -9.8, 0))
    if extra:
        pose.update(extra)
    r.pose(**pose)
    place()
    mid = (r.bxL + r.bxR) / 2
    y = r.by0 - 0.05 if edge == 'toe' else r.by1 + 0.05
    tgt = r.board.matrix_world @ Vector((mid + (x_off if side == 'Right' else -x_off), y, -0.5))
    gap = aim_arm(r, side, tgt)
    return tp, lp, gap
