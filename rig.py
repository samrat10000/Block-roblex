'''Roblox R6 rig: python rig.py NAME  ->  rig/NAME.fbx
Needs Blender's bpy module. Every mesh is bound rigidly (weight 1) to the R6 bone of the body part it hangs from,
so the model animates with the standard R6 joints: RootJoint, Neck, Left/Right Shoulder, Left/Right Hip.'''
import bpy,sys,mathutils
from pathlib import Path
name=sys.argv[-1];here=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(here/'dist'/(name+'.glb')))
obs={o.name:o for o in bpy.data.objects}
part={'Torso':'Torso','Head':'Head','Arm_L':'Left Arm','Arm_R':'Right Arm','Leg_L':'Left Leg','Leg_R':'Right Leg'}
def owner(o):
 p=o
 while p:
  base=p.name.split('.')[0]
  if base in part:return part[base]
  if base=='Snowboard':return 'Snowboard'
  p=p.parent
 return 'HumanoidRootPart'
W=lambda n:obs[n].matrix_world.translation.copy()
# joints (glTF +Y up becomes Blender +Z up)
torso=W('Torso');neck=W('Head');sh={s:W('Arm_'+s) for s in 'LR'};hip={s:W('Leg_'+s) for s in 'LR'}
arm=bpy.data.armatures.new('R6');rig=bpy.data.objects.new('R6',arm);bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
def bone(n,head,tail,parent=None):
 b=arm.edit_bones.new(n);b.head=head;b.tail=tail
 if parent:b.parent=arm.edit_bones[parent]
 return b
Z=mathutils.Vector((0,0,1))
root=bone('HumanoidRootPart',torso-Z*1.0,torso-Z*.4)
bone('Torso',torso-Z*1.0,torso+Z*1.0,'HumanoidRootPart')
bone('Head',neck,neck+Z*1.2,'Torso')
for s,lr in [('L','Left'),('R','Right')]:
 bone(lr+' Arm',sh[s],sh[s]-Z*2.0,'Torso')
 bone(lr+' Leg',hip[s],hip[s]-Z*2.0,'Torso')
if 'Snowboard' in obs:
 b=W('Snowboard');bone('Snowboard',b,b+Z*.6,'Right Arm' if name.endswith('White') else 'Torso')
bpy.ops.object.mode_set(mode='OBJECT')
meshes=[o for o in bpy.data.objects if o.type=='MESH']
for o in meshes:
 g=owner(o)
 mw=o.matrix_world.copy();o.parent=None;o.matrix_world=mw
 vg=o.vertex_groups.new(name=g);vg.add(range(len(o.data.vertices)),1.0,'REPLACE')
 m=o.modifiers.new('R6','ARMATURE');m.object=rig;o.parent=rig
for o in list(bpy.data.objects):
 if o.type=='EMPTY':bpy.data.objects.remove(o)
# one mesh per body part keeps the FBX light and the import tidy
groups={}
for o in meshes:groups.setdefault(o.vertex_groups[0].name,[]).append(o)
for g,group in groups.items():
 bpy.ops.object.select_all(action='DESELECT')
 for o in group:o.select_set(True)
 bpy.context.view_layer.objects.active=group[0]
 if len(group)>1:bpy.ops.object.join()
 bpy.context.view_layer.objects.active.name=g
out=here/'rig';out.mkdir(exist_ok=True)
bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=False,object_types={'ARMATURE','MESH'},add_leaf_bones=False,
 path_mode='COPY',embed_textures=True,bake_anim=False,axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL')
print('rigged',name,len(meshes),'meshes')
