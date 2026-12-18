"""spray tuning: a tilted snow plane, low sun behind the spray, camera looking into the light."""
import sys, math
sys.path.insert(0, '/home/user/ev')
import bpy, numpy as np
from mathutils import Vector
import world as W, fx2, fx
t = float(sys.argv[1]); out = sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
W.sky(sun_elev=14, sun_rot=90)   # sun toward +X
mat = W.snow_material()
me = bpy.data.meshes.new('pl'); S = 200
me.from_pydata([(-S, -S, 0), (S, -S, 0), (S, S, 0), (-S, S, 0)], [], [(0, 1, 2, 3)]); me.materials.append(mat)
ob = bpy.data.objects.new('pl', me); bpy.context.scene.collection.objects.link(ob)
gz = lambda x, y: np.zeros_like(np.asarray(x, float))
tr = Vector((0, 1, 0))
def src(te):
    if te > 1.0: return None
    on = min(1, te * 5) * (1 - max(0, te - 0.7) / 0.3)
    p = Vector((0, -20, 0)) + tr * 20 * te
    return dict(o=tuple(p), d=(0.85, -0.2, 0.75), speed=22, spread=0.4, on=on, w=tuple(tr), width=3.6, carry=tuple(tr * 8))
kw = eval('dict(' + (sys.argv[3] if len(sys.argv) > 3 else '') + ')')
sp = fx2.Spray('s', src, 0, 1.0, seed=1, ground=gz, **kw)
for o in sp.build(t, dt=1 / 96): pass
c = bpy.data.cameras.new('c'); c.lens = 30
cam = bpy.data.objects.new('c', c); bpy.context.scene.collection.objects.link(cam)
cam.location = (16, -24, 3)   # sun behind spray: camera at +X... sun at +X so camera must look toward +X
cam.location = (-16, -14, 3.0)
cam.rotation_euler = (Vector((8, -12, 3.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.camera = cam
W.setup_render((480, 480), 16, exposure=-1.6)
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
