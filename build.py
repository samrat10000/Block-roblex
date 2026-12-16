"""Studio 2. Rigid part builder. Units follow a 2 x 2 x 1 torso. Facing +Z."""
from pathlib import Path
from math import sin,cos,pi
from io import BytesIO
import numpy as np, json,struct,random
from PIL import Image,ImageDraw,ImageFont
D=Path('dist')
V=lambda *a:np.array(a,float)
def node(name,parent=None,pos=(0,0,0),rot=0):
 n=dict(name=name,translation=list(pos),rotation=[0,0,sin(rot/2),cos(rot/2)])
 i=len(nodes);nodes.append(n)
 if parent is not None:nodes[parent].setdefault('children',[]).append(i)
 return i
def blob(b):
 data.extend(b'\0'*(-len(data)%4));views.append(dict(buffer=0,byteOffset=len(data),byteLength=len(b)));data.extend(b);return len(views)-1
def acc(v):
 a=np.array(v,'<f4');access.append(dict(bufferView=blob(a.tobytes()),count=len(a),componentType=5126,type='VEC'+str(a.shape[1]),min=a.min(0).tolist(),max=a.max(0).tolist()));return len(access)-1
def image(img,png=False):
 b=BytesIO()
 if img.mode=='RGBA' or png:img.save(b,'PNG',optimize=True);mime='image/png'
 else:img.save(b,'JPEG',quality=90);mime='image/jpeg'
 images.append(dict(bufferView=blob(b.getvalue()),mimeType=mime));return dict(index=len(images)-1)
def normal_map(h,strength=3):
 gy,gx=np.gradient(np.asarray(h,float))
 n=np.dstack([-gx*strength,gy*strength,np.ones_like(gx)]);n/=np.linalg.norm(n,axis=2,keepdims=True)
 return Image.fromarray(((n*.5+.5)*255).astype('uint8'))
ROUGH={'Denim':.9,'Wool':.96,'Marl':.96,'Shell':.6,'Jacket':.62,'Sleeve':.62,'Twill':.86,'Graphite':.5,'Chalk':.82,'Trim':.62,'Skin':.52,'Bone':.58,'Pile':.95}
def mat(name,c,metal=0,rough=.75,normal=None,orm=None,nscale=1.):
 if rough==.75:rough=ROUGH.get(name,rough)
 if normal is None and getattr(c,'normal',None) is not None:normal=c.normal
 m=dict(metallicFactor=metal,roughnessFactor=rough)
 if isinstance(c,Image.Image):m['baseColorTexture']=image(c)
 else:m['baseColorFactor']=[(k/255)**2.2 for k in bytes.fromhex(c)]+[1]
 if orm is not None:m['metallicRoughnessTexture']=image(orm);m['roughnessFactor']=1;m['metallicFactor']=1 if metal else 0
 out=dict(name=name,doubleSided=True,pbrMetallicRoughness=m)
 if normal is not None:out['normalTexture']=dict(image(normal),scale=nscale)
 materials.append(out);return len(materials)-1
def mesh(parent,name,m,p,faces,uv=None,smooth=True):
 p=np.array(p,float);f=np.array(faces);a,b,c=p[f].transpose(1,0,2);n=np.cross(b-a,c-a)
 if smooth:
  # indexed: one vertex per point, normals summed from the faces around it
  normal=np.zeros_like(p,dtype=float)
  for k in range(3):np.add.at(normal,f[:,k],n)
  normal/=np.maximum(1e-10,np.linalg.norm(normal,axis=1)[:,None])
  at=dict(POSITION=acc(p),NORMAL=acc(normal))
  if uv is not None:at.update(TEXCOORD_0=acc(np.array(uv,float)))
  big=len(p)>65535;ix=f.flatten().astype('<u4' if big else '<u2')
  access.append(dict(bufferView=blob(ix.tobytes()),count=len(ix),componentType=5125 if big else 5123,type='SCALAR'));prim=dict(attributes=at,indices=len(access)-1,material=m)
 else:
  n=n.repeat(3,axis=0);n/=np.maximum(1e-10,np.linalg.norm(n,axis=1)[:,None])
  at=dict(POSITION=acc(p[f.flatten()]),NORMAL=acc(n))
  if uv is not None:at.update(TEXCOORD_0=acc(np.array(uv)[f.flatten()]))
  prim=dict(attributes=at,material=m)
 nodes[node(name,parent)]['mesh']=len(meshes);meshes.append(dict(name=name,primitives=[prim]))
def surface(parent,name,m,fn,u=28,v=12):
 p=[];f=[];uv=[]
 for j in range(v+1):
  for i in range(u+1):
   s=i/u;t=j/v;p.append(fn(s,t));uv.append((s,t))
   if i*j:
    a=len(p)-1;f.extend([[a-u-2,a-1,a],[a-u-2,a,a-u-1]])
 mesh(parent,name,m,p,f,uv)
def ell(parent,m,c,r,name='Shell'):
 surface(parent,name,m,lambda s,t:V(*c)+V(*r)*V(sin(2*pi*s)*sin(pi*t),cos(pi*t),cos(2*pi*s)*sin(pi*t)))
def tube(parent,m,pts,r,name='Piping',sides=7):
 p=[];f=[];axis=V(0,0,1);pts=np.array(pts)
 for i,q in enumerate(pts):
  d=pts[min(len(pts)-1,i+1)]-pts[max(i-1,0)];d/=max(np.linalg.norm(d),1e-8)
  if abs(d@axis)>.98:axis=V(0,1,0)
  b=np.cross(d,axis);b/=max(np.linalg.norm(b),1e-8);axis=np.cross(b,d)
  for k in range(sides):
   a=2*pi*k/sides;p.append(q+(r[i] if isinstance(r,list) else r)*(axis*cos(a)+b*sin(a)))
   if i:
    h=len(p)-1;l=i*sides+(k+1)%sides;f.extend([[h-sides,h,l],[h-sides,l,l-sides]])
 mesh(parent,name,m,p,f)
def box(parent,m,c,size,name='Panel',bevel=.035,other=None):
 h=V(*size)/2;b=min(bevel,min(h)*.8)
 for axis in range(3):
  for side in [-1,1]:
   u=(axis+1)%3;v=(axis+2)%3
   if axis==1:u,v=0,2
   if axis==0:u,v=2,1
   def fn(s,t):
    q=V(0,0,0);q[axis]=h[axis]*side;q[u]=(s*2-1)*h[u];q[v]=(1-2*t)*h[v]
    a=np.clip(q,-h+b,h-b);return c+a+b*(q-a)/np.linalg.norm(q-a)
   surface(parent,name,other if other!=None and (axis!=2 or side!=1) else m,fn,8,8)
def textile(kind,col,seed):
 rng=np.random.default_rng(seed)
 y,x=np.mgrid[0:768,0:512];a=x/512;t=y/768
 n=rng.normal(0,1,t.shape)
 l=1+.046*n+.033*np.sin((x+y)*1.6)
 for k in [8,28,95]:
  l+=np.array(Image.fromarray(rng.normal(0,.046,(k,k)).astype('f')).resize((512,768),Image.Resampling.BICUBIC))
 if kind=='knit':l+=.11*np.cos(.52*x+.8*np.sin(.33*y))+.06*np.cos(y*.4)
 if kind in ['arm','body','jeans','plain']:
  l-=.2*np.exp(-np.minimum(a,1-a)*13)
  for i in range(5 if idx in [5,7] else 13 if sum(col)>400 else 22):
   b=rng.uniform(0,1);w=rng.uniform(.009,.044);d=(t-b+rng.uniform(-.19,.19)*(a-.5)+.012*np.sin(a*7+b*13))/w
   l+=(.21*np.exp(-(d+1)**2)-.34*np.exp(-d*d))*np.exp(-((a-rng.random())/.32)**2)
  if kind in ['arm','body'] and idx in [0,2]:
   u=(t+.018*np.sin(a*5))*4
   l+=.1*np.sin(u*pi)**2-.32*np.exp(-((u-np.round(u))/.048)**2)
 if kind=='lens':
  l=.46+.38*a+.53*np.exp(-((a-.77)/.09)**2)+.21*np.exp(-((a-.23)/.18)**2)-.22*t+.007*n
  l+=.27*np.exp(-((a-.705)/.011)**2)+.08*np.sin(5*a)
 if idx==0 and kind in ["body","arm","plain"] and seed in [3,5,7]:l=np.asarray(quilting(col,seed))[:,:,0]/col[0]
 img=Image.fromarray(np.clip(l[:,:,None]*np.array(col),0,255).astype('uint8'));d=ImageDraw.Draw(img)
 ink=(30,34,39);thread=(163,166,168);silver=(203,203,194)
 def seam(p):
  d.line(p,fill=(19,22,27),width=7);d.line([(x+3,y+3) for x,y in p],fill=thread,width=2)
 if kind=='body' and idx in [0,2,3,6]:
  for s in [-1,1]:
   start=256+s*207;seam([(start,462),(256+s*122,654)])
   seam([(256+s*20,0),(256+s*20,768)])
  d.rectangle((246,0,266,768),fill=ink)
  for j in range(0,768,9):d.line((250,j,262,j+3),fill=silver,width=4)
  if idx!=0:d.rounded_rectangle((319,268,456,312),5,fill=ink);d.text((334,273),'BLK / 02',font=font(24),fill='white')
 if kind=='arm' and idx in [0,2,3,6]:
  for j in [194,385,578]:
   for i in range(0,512,11):d.line((i,j,i+5,j),fill=thread,width=2)
  if idx!=0:d.rectangle((0,649,512,718),fill=ink if sum(col)>400 else (220,219,208))
  if idx!=0:d.line((0,729,512,729),fill=ink,width=9)
 if kind=='jeans':
  seam([(23,0),(26,722)]);seam([(487,0),(492,722)]);seam([(24,166),(156,136),(190,32)])
  for j in [665,684,700]:seam([(0,j),(512,j-8)])
  d.rectangle((0,716,512,768),fill=(23,23,25));d.rectangle((0,746,512,758),fill=(129,123,109))
 if kind=='deck':
  if white:
   iceprint(d)
  else:
   for i in range(17):
    d.line([(24,472+8*i),(156,290+9*i),(259,405+5*i),(360,255+8*i),(502,381+9*i)],fill=(171+i*4,181+i*3,199+i*3),width=3)
   d.text((102,503),'FROST',font=font(88),fill='white')
  img=img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 if kind in ["arm","body","jeans"]:printwork(img,kind)
 h=l-np.array(Image.fromarray(l.astype('f')).resize((32,48),Image.Resampling.BILINEAR).resize((512,768),Image.Resampling.BILINEAR))
 weave={'jeans':(.05*np.sin((x*.9+y*.9)*1.3)+.02*np.sin(y*2.1)),'knit':.08*np.abs(np.sin(.52*x+.8*np.sin(.33*y)))+.03*np.cos(y*.8),
  'plain':.02*np.sin(x*1.9)*np.sin(y*1.9),'body':.018*np.sin(x*1.7)*np.sin(y*1.7),'arm':.018*np.sin(x*1.7)*np.sin(y*1.7)}.get(kind,0)
 img.normal=normal_map(h*.6+weave,{'knit':5,'jeans':4}.get(kind,3))
 return img
def font(n):
 for file in ['C:/Windows/Fonts/arialbd.ttf','DejaVuSans-Bold.ttf','/System/Library/Fonts/Supplemental/Arial Bold.ttf']:
  try:return ImageFont.truetype(file,n)
  except OSError:pass
 return ImageFont.load_default(size=n)
def grip(arm):
 # glove fingers wrapping the deck's inner edge (deck edge runs through the hand at arm-local x=.0)
 for k,y in enumerate([-1.56,-1.67,-1.78,-1.88]):
  tip=(.2+.02*(k%2),y-.03,.615)
  tube(arm,rubber,[(-.13,y,.47),(-.1,y-.01,.6),(-.02,y-.015,.645),(.12+.03*(k%2),y-.02,.64),tip],.052,'Finger',9)
  ell(arm,rubber,tip,(.052,.052,.052),'Fingertip')
 tube(arm,rubber,[(-.16,-1.5,.44),(-.2,-1.62,.5),(-.18,-1.72,.56)],.06,'Thumb',9);ell(arm,rubber,(-.18,-1.72,.56),(.06,.06,.06),'Thumb tip')
def deck(root):
 b=node('Snowboard',root,(2.04,2.27,.55) if white else (-.26,3.89,-.88),-.145 if white else .69)
 art=mat('Deck print',textile('deck',[215,215,207] if white else [37,41,46],17))
 def shape(s,t):
  y=2*t-1;return V((s-.5)*1.04*(max(.001,1-(max(abs(y)-.77,0)/.23)**2))**.5,2.22*y,+.19*(max(0,abs(y)-.66)/.34)**2)
 if not white:nodes[b]["rotation"]=[-sin(.69/2),cos(.69/2),0,0]
 for m,z in [(art,.04),(art,-.04)]:surface(b,'Laminated deck',m,lambda s,t:shape(s,t)+V(0,0,z),6,60)
 for side in [0,1]:
  tube(b,edge,[shape(side,t) for t in np.linspace(0,1,75)],.042)
  tube(b,edge,[shape(s,side) for s in [0.,1.]],.042)
  tube(b,metal,[shape(side,t)+V(0,0,.038) for t in np.linspace(0,1,75)],.009)

 for sign in [-1,1]:
  anchor=node('Binding',b,(0,sign*.87,.056),.16*sign)
  base=rubber if white else edge
  box(anchor,base,(0,0,.048),(.81,.44,.09),'Footbed',.04)
  box(anchor,rubber,(-.38,0,.204),(.09,.44,.37),'Highback',.04)
  for x in [-.18,.21]:
   path=[V(x,.21*cos(a),.091+.28*sin(a)) for a in np.linspace(0,pi,20)]
   tube(anchor,rubber,path,.073,'Boot strap',10)
   tube(anchor,edge,[q+V(0,0,.056) for q in path],.016,'Trim')
   box(anchor,metal,(x,.18,.266),(.136,.101,.071),'Buckle',.012)
   box(anchor,rubber,(x,.181,.302),(.072,.058,.013),'Clasp',.004)
