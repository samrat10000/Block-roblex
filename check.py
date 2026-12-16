import json,struct
from pathlib import Path
for name in ['Frost-Black','Frost-White','Rio','Ash','Vale','Rune','Nico','Jett','Orbit','Hollow']:
 b=Path('dist',name+'.glb').read_bytes()
 magic,version,total,n=struct.unpack_from('<4sIII',b)
 assert magic==b'glTF' and version==2 and total==len(b)
 j=json.loads(b[20:20+n])
 assert j['buffers'][0]['byteLength']==len(b)-28-n
 for v in j['bufferViews']:assert v['byteOffset']+v['byteLength']<=len(b)-28-n
 nodes={node['name'] for node in j['nodes']}
 assert {'Root','Torso','Head','Arm_L','Arm_R','Leg_L','Leg_R'}<=nodes
 if name.startswith('Frost'):
  assert {'Snowboard','Scarf','Visor'}<=nodes
  assert sum(node['name']=='Binding' for node in j['nodes'])==2
  assert not {'Wheel','Truck','Bearing'} & nodes
 print(name,'OK')

