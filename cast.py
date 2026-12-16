from pathlib import Path
exec(Path('build.py').read_text())
exec(Path('hair.py').read_text())
def tufts(parent,c,w,h,m,count,fur=False):
 pts=[];faces=[]
 for i in range(count):
  u=random.uniform(-1,1);v=random.uniform(-1,1)
  x=w*u;y=h*v;z=.14*(1-u*u)+random.random()*.07
  q=V(*c)+V(x,y,z);r=random.uniform(.035,.09) if fur else .145
  tip=q+V(.1*u+random.uniform(-.07,.07),random.uniform(.07,.23) if fur else random.uniform(-.47,-.21),.075)
  a=len(pts);pts.extend([q+V(-r,0,0),q+V(r,0,0),q+V(0,0,r),tip]);faces.extend([(a,a+2,a+3),(a+2,a+1,a+3),(a,a+1,a+3)])
 mesh(parent,'Tufts',m,pts,faces,smooth=False)
def goggles(h):
 lens=mat('Mercury',textile('lens',[170,181,193],8),.26,.17)
 def outline(s,t):
  x=s*2-1
  return V(.757*x,.777+.317*(1-2*t)*(1-.17*abs(x)**5)+.186*t*np.exp(-(x/.205)**2)-.05*x*x,.752-.26*x*x+.046*sin(t*pi))
 surface(h,'Visor',lens,outline,44,12)
 for i in [0,1]:
  for curve in [[outline(s,i) for s in np.linspace(0,1,50)],[outline(i,s) for s in np.linspace(0,1,16)]]:
   tube(h,rubber,curve,.062);tube(h,metal,[p+V(0,0,.06) for p in curve],.013)
def rider(h):
 ell(h,knit,(0,.58,0),(.798,.81,.709),'Mask')
 ell(h,knit,(0,.355,.48),(.62,.35,.249),'Face wrap')
 if white:
  ell(h,fabric,(0,.69,-.171),(.985,.938,.871),'Hood')
  for j in range(2):
   tube(h,knit if j else fabric,[V((.87-.044*j)*sin(t),.697+.836*cos(t),.355+.105*cos(t)+.104*j) for t in np.linspace(-2.57,2.57,68)],.115-.058*j)
 else:
  ell(h,knit,(0,1.01,-.05),(.95,.748,.814),'Trapper')
  for s in [-1,1]:
   ell(h,knit,(s*.827,.64,.0),(.203,.71,.582),'Ear flap')
   tube(h,edge,[V(.907*s,.63+.62*cos(t),.542*sin(t)) for t in np.linspace(0,2*pi,44)],.022)
  ell(h,edge,(0,1.307,.585),(.905,.357,.296),'Fur band')
  tufts(h,(0,1.264,.701),.83,.24,edge,130,True)
 goggles(h)
def street(h):
 def face(s,t):
  r=.732*max(.0001,1-abs(2*t-1)**6)**.28
  return V(r*sin(2*pi*s),1.285-1.33*t,r*.916*cos(2*pi*s))
 surface(h,'Head',skin,face,36,22)
 for s in [-1,1]:
  box(h,rubber,(s*.317,.65,.67),(.568,.252,.11),'Shades')
  ell(h,metal,(s*.726,.421,.09),(.052,.066,.055))
 tube(h,rubber,[(-.11,.69,.68),(.11,.69,.71)],.042)
 tube(h,rubber,[(-.15,.296,.68),(0,.27,.69),(.134,.324,.682)],.021)
 style={1:'rio',3:'vale',4:'rune',5:'nico',6:'jett'}.get(idx)
 if style:groom(h,style)
 if idx==1:
  ell(h,accent,(0,1.347,-.04),(.866,.50,.802),'Cap')
  ell(h,accent,(0,1.257,.577),(.82,.061,.611),'Bill')
  box(h,snow,(0,1.485,.729),(.279,.13,.052))
 if idx==2:
  ell(h,fabric,(0,.798,-.363),(.998,1.036,.788),'Hood')
  tube(h,edge,[V(.842*sin(t),.75+.916*cos(t),.363) for t in np.linspace(-2.53,2.53,43)],.106)
 if idx==3:
  ell(h,accent,(0,1.281,-.072),(.86,.606,.824),'Beanie')
  for s in [-1,1]:
   tube(h,metal,[(.54*s,1.48,.2),(.81*s,1.952,.143),(.90*s,2.203,.18),(.848*s,2.54,.23)],[.09,.063,.043,.006])
   tube(h,metal,[(.81*s,1.952,.143),(1.126*s,2.10,.111),(1.31*s,2.36,.133)],[.072,.047,.005])
 if idx==4:
  ell(h,rubber,(0,1.27,0),(1.32,.089,1.06),'Brim')
  box(h,edge,(0,1.55,.0),(1.347,.575,1.119),'Crown',.25)
  box(h,metal,(0,1.438,.584),(.222,.152,.064))
def save(name):
 j=dict(asset=dict(version='2.0',generator='Block 02'),scene=0,scenes=[dict(nodes=[0])],materials=materials,nodes=nodes,meshes=meshes,bufferViews=views,accessors=access,images=images,textures=[dict(source=i) for i in range(len(images))])
 data.extend(b'\0'*(-len(data)%4));j['buffers']=[dict(byteLength=len(data))]
 a=json.dumps(j,separators=(',',':')).encode();a+=b' '*(-len(a)%4)
 (D/(name+'.glb')).write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(data)+len(a),len(a),0x4e4f534a)+a+struct.pack('<II',len(data),0x004e4942)+data)
 print(name,len(data),flush=True)
exec(Path("details.py").read_text())
exec(Path("frost.py").read_text())
for idx,name,col in [(0,'Frost-Black',[42,44,50]),(0,'Frost-White',[218,218,214]),(1,'Rio',[146,183,207]),(2,'Ash',[158,31,42]),(3,'Vale',[65,65,77]),(4,'Rune',[97,91,83]),(5,'Nico',[232,233,232]),(6,'Jett',[56,56,59]),(7,'Orbit',[224,222,232]),(8,'Hollow',[83,76,72])]:
 import sys
 if len(sys.argv)>1 and name not in sys.argv[1:]:continue
 random.seed(29);nodes=[];materials=[];views=[];meshes=[];images=[];access=[];data=bytearray();white=name.endswith('White')
 rubber=mat('Graphite','121317');snow=mat('Chalk','eeeeea');edge=mat('Trim','303139');metal=mat('Nickel','999da4',.5,.28);skin=mat('Skin','f6f1eb' if idx in [3,5] else '261e22' if idx==2 else 'c48a60')
 hair=mat('Hair','ede0bb' if idx==1 else '201f21');accent=mat('Accent','ac2433' if idx==1 else '2d3654')
 fabric=mat('Shell',textile('plain',col,3));body=mat('Jacket',textile('body',col,5));arm=mat('Sleeve',textile('arm',col,7))
 knit=mat('Wool',textile('knit',[166,166,164] if white else [42,43,47],11))
 denim=mat('Denim',textile('jeans',[210,209,205] if white else [219,221,228] if idx==7 else [47,51,60] if idx!=1 else [65,86,110],19))
 if idx==0:
  fabric=mat('Baffles',quilting(col,3),0,.43)
  plainleg=mat('Twill',textile('plain',[193,192,186] if white else [47,51,60],36))
 root=node('Root');torso=node('Torso',root,(0,3,0));box(torso,body,(0,0,0),(2,2,1),'Coat',.05,fabric)
 h=node('Head',torso,(0,1,0))
 if idx==0:rider(h);scarf(node('Scarf',torso,(0,.812,0)));deck(root)
 elif idx not in [7,8]:
  street(h)
  if idx in [1,3,4]:tube(torso,metal,[V(.544*t,.349+.548*abs(t)**1.36,.542) for t in np.linspace(-1,1,32)],.022)
  if idx in [1,3,4]:box(torso,metal,(0,.292,.55),(.12,.154,.047))
  if idx==4:surface(torso,'Mantle',fabric,lambda s,t:V((.77+1.63*t)*sin(2*pi*s),1.096-t*(1.1+.23*sin(17*s)),(.656+.39*t+.115*sin(55*s))*cos(2*pi*s)),70,18)
 for side,tag in [(-1,'L'),(1,'R')]:
  shoulder=node('Arm_'+tag,torso,(side*1.522,.924,0))
  box(shoulder,arm,(0,-.889,0),(.995,1.927,1.017),'Sleeve',.046,fabric if idx==0 else None)
  box(shoulder,rubber if idx in [0,2,4,7,8] else skin,(0,-1.94,0),(.96,.20,.957),'Cuff',.032)
  leg=node('Leg_'+tag,root,(side*.511,2,0));box(leg,denim,(0,-1,0),(.996,2,1),'Trouser',.041,plainleg if idx==0 else None)
 if idx==0 and white:grip(shoulder)
 extras()
 if idx==0:winter_details()
 save(name)

