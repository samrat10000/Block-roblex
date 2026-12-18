"""Close-up join check: build a shot, then render each rider from three sides at short range."""
import sys, bpy
from mathutils import Vector
import shots, world as W
name = sys.argv[1]
shots.SHOTS[name]()
W.setup_render((360, 480), 16, exposure=-1.6)
sc = bpy.context.scene
bpy.context.view_layer.update()
roots = [o for o in bpy.data.objects if o.name.startswith('ROOT_')]
for o in roots:
    M = o.matrix_world
    c = M @ Vector((0, 0, 1.9))
    ax = [(M.to_3x3() @ Vector(v)).normalized() for v in ((0, 1, 0.25), (1, 0, 0.25), (0, -1, 0.25))]
    for i, d in enumerate(ax):
        shots.cam(c + d * 10.0, c, lens=30)
        sc.render.filepath = f'/home/user/ev/out/cu_{name}_{o.name[5:]}_{i}.png'
        bpy.ops.render.render(write_still=True)
