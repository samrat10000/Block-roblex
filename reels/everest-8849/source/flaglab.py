import sys, math, bpy
from mathutils import Vector
import world as W, fx3
bpy.ops.wm.read_factory_settings(use_empty=True)
t = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
W.sky(sun_elev=19.0, sun_rot=90.0)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
g = bpy.context.active_object; g.data.materials.append(fx3.plain_mat('Snowg', (0.9, 0.92, 0.97), 0.6))
fx3.cairn('c', Vector((0, 0, 0)), h=1.3, r=1.0)
for k, (dx, dy, dz) in enumerate(((9, -6, -0.5), (8, 6, 0.2), (-7, 7, -0.8))):
    fx3.prayer_string(f's{k}', (0, 0, 1.6), (dx, dy, dz + 0.3), t, phase=k, start=k)
fx3.gate('g', Vector((-3, -4, 0)), t, 'red', side=Vector((1, 0.2, 0)))
fx3.gate('g2', Vector((-6, 2, 0)), t, 'blue', side=Vector((1, 0.2, 0)), phase=1)
fx3.dome_tent('tent', Vector((4, 9, 0)), 0.5, t=t)
fx3.dome_tent('tent2', Vector((9, 11, 0)), 1.2, rgb=(0.62, 0.42, 0.01), t=t)
c = bpy.data.cameras.new('c'); c.lens = 28; co = bpy.data.objects.new('c', c); bpy.context.scene.collection.objects.link(co)
import os
co.location = tuple(map(float, os.environ.get("CAMLOC", "-9,-12,3").split(",")))
d = Vector(tuple(map(float, os.environ.get("CAMTGT", "2,2,0.8").split(",")))) - co.location
co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.camera = co
W.setup_render((540, 960), 24, exposure=-1.6)
bpy.context.scene.render.filepath = sys.argv[2]
bpy.ops.render.render(write_still=True)
