"""measure the arm-to-torso gap (min distance from arm surface to torso surface) through a shot.
usage: python gapcheck.py SHOT [step]"""
import sys, os
sys.path.insert(0, '/home/user/ev')
import bpy
from mathutils.bvhtree import BVHTree
import reel
name = sys.argv[1]; step = int(sys.argv[2]) if len(sys.argv) > 2 else 4
dur, fn = reel.SHOTS[name]
cam, tmap, update = fn()


def gaps():
    dg = bpy.context.evaluated_depsgraph_get()
    res = []
    for r in reel.RIDERS:
        ob = {o.name.split('_', 1)[1]: o for o in r.objs if o.type == 'MESH'}
        to = ob['Torso'].evaluated_get(dg)
        bt = BVHTree.FromObject(to, dg)
        Mt = to.matrix_world; Mi = Mt.inverted()
        for s in ('Left Arm', 'Right Arm'):
            ao = ob[s].evaluated_get(dg)
            md = 9e9
            for v in ao.data.vertices:
                w = ao.matrix_world @ v.co
                hit = bt.find_nearest(Mi @ w)
                if hit[0] is not None:
                    md = min(md, (Mt @ hit[0] - w).length)
            res.append((r.name[6:], s[0], round(md, 2)))
    return res


nf = int(round(dur * reel.FPS))
for f in range(0, nf, step):
    T_ = tmap(f / reel.FPS)
    reel.clear_trans()
    update(T_, False)
    print('GAP', f, round(T_, 2), gaps(), flush=True)
