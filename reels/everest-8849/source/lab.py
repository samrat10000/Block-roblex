import sys; sys.path.insert(0, '/home/user/ev')
import bpy, math
from mathutils import Vector
import riders as Rd, world as W, poses as PS
bpy.ops.wm.read_factory_settings(use_empty=True)
W.sky(sun_elev=30, sun_rot=140)
W.setup_render((360, 480), 12, exposure=-1.6)
which = sys.argv[1]
bpy.ops.mesh.primitive_plane_add(size=300)
r = Rd.Rider(sys.argv[2] if len(sys.argv) > 2 else 'Frost-Black', flip_board=True)
ROLL = float(sys.argv[3]) if len(sys.argv) > 3 else 50
loc = Vector((0, 0, 0.0)); tr = Vector((1, 0, 0)); up = Vector((0, 0, 1))
kw = {}
if which == 'toe': kw = dict(roll=ROLL)
if which == 'heel': kw = dict(roll=-ROLL)
if which in ('method', 'indy', 'layout'): loc = Vector((0, 0, 3))
pl = lambda: r.place(loc, tr, up, **kw)
if which == 'toe': print(PS.ride(r, pl, 'toe', drag=lambda sh: Vector((sh.x - 0.4, sh.y - 0.6, 0.05)), drag_side='Left'))
elif which == 'heel': print(PS.ride(r, pl, 'heel', drag=lambda sh: Vector((sh.x - 0.4, sh.y + 0.6, 0.05)), drag_side='Left'))
elif which == 'flat': print(PS.ride(r, pl, 'toe'))
elif which == 'stand': PS.stand(r, pl)
elif which == 'method': print(PS.method(r, pl))
elif which == 'indy': print(PS.indy(r, pl))
elif which == 'layout': PS.layout(r, pl)
def cam(loc, tg, lens=32):
    c = bpy.data.cameras.new('c'); c.lens = lens
    o = bpy.data.objects.new('c', c); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
sc = bpy.context.scene
c = loc + Vector((0, 0, 2.0))
for k, d in enumerate(((0.2, -1, 0.12), (1, 0.15, 0.12), (-0.2, 1, 0.12))):
    sc.camera = cam(c + Vector(d).normalized() * 11, c)
    sc.render.filepath = f'/home/user/ev/out/lab_{which}_{k}.png'; bpy.ops.render.render(write_still=True)
