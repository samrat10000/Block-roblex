"""low close-up of each rider's board on the snow at scene time T.  usage: cu_board.py SHOT T outprefix"""
import sys, math, os
sys.path.insert(0, '/home/user/ev')
os.environ['NOMB'] = '1'
import bpy
from mathutils import Vector
import reel, world as W
name, T_, pre = sys.argv[1], float(sys.argv[2]), sys.argv[3]
cam, tmap, update = reel.SHOTS[name][1]()
update(T_, False)
W.setup_render((480, 360), 16, exposure=-1.6)
sc = bpy.context.scene
for r in reel.RIDERS:
    c = r.board.matrix_world @ Vector((0, 0, -0.3))
    M = r.board.matrix_world.to_3x3()
    side = (M @ Vector((0, 1, 0))); side.z = 0; side.normalize()
    ln = (M @ Vector((1, 0, 0))); ln.z = 0; ln.normalize()
    for k, d in enumerate((side, -side, (side + ln * 0.8).normalized())):
        cp = c + d * 8.0 + Vector((0, 0, 0.9))
        cp.z = max(cp.z, float(reel.surf_z(cp.x, cp.y)[0]) + 0.8)
        cam.set(cp, c + Vector((0, 0, 0.6)), lens=35)
        sc.render.filepath = f'{pre}_{r.name}_{k}.png'
        bpy.ops.render.render(write_still=True)
