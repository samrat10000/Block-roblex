"""where are the riders on screen through a shot (x,y in 0..1, depth)? usage: python framecheck.py SHOT [step]"""
import sys
sys.path.insert(0, '/home/user/ev')
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import reel, world as W
name = sys.argv[1]; step = int(sys.argv[2]) if len(sys.argv) > 2 else 6
dur, fn = reel.SHOTS[name]
cam, tmap, update = fn()
W.setup_render((1080, 1920), 4)
sc = bpy.context.scene
for f in range(0, int(round(dur * reel.FPS)) + 1, step):
    T_ = tmap(min(f, dur * reel.FPS - 1) / reel.FPS)
    update(T_, False); bpy.context.view_layer.update()
    out = []
    for r in reel.RIDERS:
        v = world_to_camera_view(sc, sc.camera, r.root.matrix_world @ Vector((0, 0, 2.5)))
        out.append(f'{r.name[6:]}:({v.x:.2f},{v.y:.2f},{v.z:.0f})')
    c = sc.camera.location
    print('FR', f, round(T_, 2), ' '.join(out), 'cam z-ground', round(c.z - reel.ground(c.x, c.y), 1), flush=True)
