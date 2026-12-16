# Hair and fur. Locks are swept, tapered and flattened ribbons on a scalp that follows the block head.
# Every lock is a Catmull-Rom path with its own width, bend and length, layered nape -> sides -> crown -> fringe,
# textured with strands, darker roots, a shine band and frayed (alpha-cut) tips.
HEAD_C=V(0,.62,0)
def scalp(s,t,d=0):
 'Point on the head surface (same superellipse as street head) pushed out by d. s around (0 = front), t top->bottom.'
 r=max(1e-4,1-abs(2*t-1)**6)**.28
 return V((.732+d)*r*sin(2*pi*s),.62+(.665+d)*(1-2*t),(.67+d)*r*cos(2*pi*s))
def catmull(pts,k=5):
 pts=[V(*p) for p in pts];out=[]
 for j in range(len(pts)-1):
  a=pts[max(j-1,0)];b=pts[j];c=pts[j+1];d=pts[min(j+2,len(pts)-1)]
  for i in range(k):
   t=i/k;out.append(b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*b-3*c+d-a))))
 out.append(pts[-1]);return out
def hair_textures(col,seed,shine=1.):
 'RGBA strand texture: u across the lock, v root (0) to tip (1).'
 rng=np.random.default_rng(seed);W,Hh=256,1024
 u=np.linspace(0,1,W)[None,:];v=np.linspace(0,1,Hh)[:,None]
 col=np.array(col,float)
 strands=np.zeros(W)
 for f,a in [(3,.35),(9,.25),(31,.22),(97,.18)]:
  strands+=a*np.interp(np.linspace(0,f,W),np.arange(f+2),rng.uniform(-1,1,f+2))
 st=strands[None,:]+.06*np.sin(v*40+u*9)
 edge=np.minimum(u,1-u)
 l=.78+.32*st-.5*np.exp(-edge*9)*(.4+.6*v)  # clump edges darker
 l*=.62+.38*np.clip(v*3,0,1)                 # dark roots
 l+= .18*v**2                                 # lighter tips
 band=.32+.015*np.sin(u*4+seed)+.012*strands[None,:]
 spec=np.exp(-((v-band)/.05)**2)*np.clip(.35+.9*st,0,1)
 l+=shine*.6*spec+shine*.18*np.exp(-((v-band-.15)/.08)**2)
 rgb=np.clip(l[...,None]*col[None,None,:]+shine*spec[...,None]*np.array([48,50,55])*(1 if col.sum()<200 else .5),0,255)
 # frayed tips: each strand column ends at its own length
 cut=.80+.2*np.clip(.5+.9*strands+rng.normal(0,.12,W),0,1)
 a=(v<cut[None,:])&(edge>.02+ .05*np.clip(v-.55,0,1))
 alpha=np.where(a,255,0).astype('uint8')
 img=Image.fromarray(np.dstack([rgb.astype('uint8'),alpha]),'RGBA')
 # tangent space normal: grooves across u
 g=np.gradient(strands)
 nx=np.clip(-g*14,-1,1)[None,:]*np.ones_like(v)
 nrm=np.dstack([(nx*.5+.5)*255,np.full(nx.shape,128),np.full(nx.shape,235)]).astype('uint8')
 return img,Image.fromarray(nrm)
def hair_mat(name,col,seed,shine=1.,rough=.42,soft=0):
 img,nrm=hair_textures(col,seed,shine)
 if soft:
  from PIL import ImageFilter
  r,g,b,a=img.split();rgb=Image.merge('RGB',(r,g,b)).filter(ImageFilter.GaussianBlur(soft))
  img=Image.merge('RGBA',(*rgb.split(),a));nrm=nrm.filter(ImageFilter.GaussianBlur(soft))
 m=mat(name,img,0,rough,normal=nrm)
 materials[m]['alphaMode']='MASK';materials[m]['alphaCutoff']=.5
 return m
def hlock(parent,m,path,w,thick=.36,root=.55,name='Lock',sides=7,twist=0.,tip=1.):
 'Flattened tapered ribbon along a smoothed path. w = widest half width.'
 pts=catmull(path);n=len(pts);P=[];F=[];UV=[]
 for i,q in enumerate(pts):
  t=i/(n-1)
  T=pts[min(i+1,n-1)]-pts[max(i-1,0)];T/=max(np.linalg.norm(T),1e-8)
  o=q-HEAD_C;o-=T*(o@T);o/=max(np.linalg.norm(o),1e-8)
  B=np.cross(T,o);B/=max(np.linalg.norm(B),1e-8)
  c,s_=cos(twist*t),sin(twist*t);B,o=B*c+o*s_,o*c-B*s_
  ww=w*(root+(1-root)*min(1,t*4))*(max(0,1-t**2.2)**.7 if tip>=1 else max(0,1-t)**(1.1-tip))+.003
  for k in range(sides):
   a=2*pi*k/sides
   P.append(q+B*ww*cos(a)+o*ww*thick*sin(a));UV.append((.5+.5*cos(a),t))
   if i:
    h=len(P)-1;l=i*sides+(k+1)%sides;F.extend([[h-sides,h,l],[h-sides,l,l-sides]])
 mesh(parent,name,m,P,F,UV)
def cap(parent,m,d,hairline,name='Hair cap',u=48,v=16):
 'Scalp shell above a hairline: hairline(s) gives the lowest t at angle s. Strands run crown -> hairline.'
 P=[];F=[];UV=[]
 for j in range(v+1):
  for i in range(u+1):
   s=i/u;t=j/v;P.append(scalp(s,hairline(s)*t,d));UV.append((.3+.4*((s*3)%1 if i<u else 1.),.5+.25*t))
   if i*j:a=len(P)-1;F.extend([[a-u-2,a-1,a],[a-u-2,a,a-u-1]])
 mesh(parent,name,m,P,F,UV)
def frontline(front,side,back):
 'hairline t by angle: forehead (s=0), temples/ears (s=.25,.75), nape (s=.5)'
 def f(s):
  a=abs(((s+.5)%1)-.5)*2
  sm=lambda x:x*x*(3-2*x)
  return front+(side-front)*sm(a/.5) if a<.5 else side+(back-side)*sm((a-.5)/.5)
 return f
def flow(s0,t0,d,ds,dt,steps,fall,out=.0,flip=0.,curl=0.,jit=0.,free=3,step=.17):
 'Path that hugs the scalp for `steps` and then falls with gravity `fall` per step. Returns control points.'
 pts=[scalp(s0,t0,d-.05)];s,t=s0,t0
 for i in range(steps):
  s+=ds*(1+random.uniform(-jit,jit));t+=dt*(1+random.uniform(-jit,jit));t=min(t,.98)
  pts.append(scalp(s,t,d+out*i/steps))
 p=pts[-1];T=p-pts[-2];T/=max(np.linalg.norm(T),1e-8)
 for i in range(free):
  o=p-HEAD_C;o[1]=0;o/=max(np.linalg.norm(o),1e-8)
  T=T+V(0,-fall,0)+o*(out+flip*i);T/=np.linalg.norm(T)
  p=p+T*step*(1+curl*i);pts.append(p.copy())
 return pts
def spike(base,dirv,length,bend,side=V(0,0,0)):
 'Upward or sideways clump: base point, unit direction, length, bend vector.'
 d=V(*dirv);d/=np.linalg.norm(d);b=V(*bend)
 return [base-d*.12,base+d*length*.33+b*.25+side*.04,base+d*length*.7+b*.65+side*.08,base+d*length+b]

def scalp_n(s,t):
 e=1e-3;a=scalp(s+e,t)-scalp(s-e,t);b=scalp(s,t+e)-scalp(s,t-e);n=np.cross(b,a)
 if np.linalg.norm(n)<1e-9:return V(0,1,0)
 n/=np.linalg.norm(n);return n if n@(scalp(s,t)-HEAD_C)>0 else -n
def spiky(h,mats,hairline,count,length,width,back=.6,up=.4,seed=0,lift=.06,front_up=.6,sweep=0.,stand0=1.15,fringe=None,tmin=0.,stand_fn=None,bend_up=0.,front_skip=False):
 'Spikes rooted over the scalp: stand up on the crown, lie back and down at the sides and nape, flick up at the front.'
 rng=random.Random(seed);g=(1+5**.5)/2
 roots=[]
 for i in range(count*4):
  s=(i/g)%1;t=((i+.5)/(count*4))**.8*.95
  if t>hairline(s)-.03 or t<tmin:continue
  if front_skip and cos(2*pi*s)>.55:continue
  roots.append((s,t))
 rng.shuffle(roots);roots=sorted(roots[:count],key=lambda r:-r[1])
 for s,t in roots:
  n=scalp_n(s,t);q=scalp(s,t,lift*.5)
  front=cos(2*pi*s)
  fl=V(sin(2*pi*s)*.3+sweep,up,-back)
  stand=stand0-1.9*t if stand_fn is None else stand_fn(t)
  if front>.6 and t<.32:
   if fringe is None:fl=V(sin(2*pi*s)*.6,front_up,.45);stand=.5
   else:fl=V(sin(2*pi*s)*.4+fringe[0],fringe[1],fringe[2]);stand=fringe[3]
  fl=fl-n*(fl@n);fl/=max(np.linalg.norm(fl),1e-8)
  d=fl+n*max(stand,.12);d/=np.linalg.norm(d)
  L=length*(1.2-1.1*t)*rng.uniform(.75,1.2)
  bend=V(0,-.1+bend_up,0)*L*(1+t)+V(rng.uniform(-.08,.08),rng.uniform(-.04,.08),rng.uniform(-.08,.08))
  m=mats[0] if rng.random()<.72 else mats[1]
  hlock(h,m,spike(q-n*.05,d,L,bend),width*rng.uniform(.75,1.25)*(1.1-.4*t),.48,.7,twist=rng.uniform(-.7,.7),tip=.25)
# ---------- styles (Head node space, +Z forward) ----------
def groom(h,style):
 random.seed({'jett':6,'vale':3,'rio':1,'nico':5,'rune':4}[style]*101)
 if style=='jett':
  base=hair_mat('Hair',(24,23,27),61,.85,.4);under=hair_mat('Hair under',(20,20,23),62,.5,.5)
  line=frontline(.27,.52,.76)
  cap(h,hair_mat('Hair cap',(22,22,25),64,.4,.45,soft=5),.04,line)
  spiky(h,[base,under],line,130,.36,.15,back=.55,up=.35,seed=6,sweep=.35,stand0=.85,fringe=(.55,-.35,.75,.18))
  # short side and nape layer lying flat, so the shell never reads as a helmet
  r=random.Random(66)
  for k in range(90):
   s0=r.uniform(.1,.9)
   if cos(2*pi*s0)>.35:continue
   t0=r.uniform(.22,line(s0)-.18);steps=max(2,int((line(s0)-t0)/.045))
   hlock(h,under if r.random()<.5 else base,flow(s0,t0,.075,r.uniform(-.012,.012)+.006*sin(2*pi*s0),.045,steps,.5,.01,0,0,.2,free=1,step=.05),r.uniform(.07,.11),.45,.7,twist=r.uniform(-.4,.4),tip=.4)
  # fringe layer: clumps from the crown sweeping forward and to one side over the brow
  for k in range(34):
   s0=r.uniform(-.2,.2)%1;t0=r.uniform(.02,.16);steps=max(2,int((line(s0)-t0)/.05))
   hlock(h,base if r.random()<.75 else under,flow(s0,t0,.1,.012+r.uniform(-.01,.01),.05,steps,.6,.03,.04,0,.25,free=2,step=.07),r.uniform(.08,.13),.45,.7,twist=r.uniform(-.5,.5),tip=.35)
  # loose pieces falling over the forehead, swept to one side
  for x,l in [(-.38,.28),(-.1,.36),(.2,.3)]:
   hlock(h,base,[V(x,1.3,.5),V(x+.06,1.24,.7),V(x+.16,1.1,.79),V(x+.26,1.1-l*.5,.8)],.06,.5,tip=.2)
 if style=='vale':
  base=hair_mat('Hair',(52,50,52),31,.7,.5);under=hair_mat('Hair under',(30,29,31),32,.35,.55)
  cap(h,under,.03,frontline(.26,.6,.78))
  # long back curtain: over the collar and down the back of the jacket
  r=random.Random(33)
  for i in range(30):
   s0=.2+.6*i/29+r.uniform(-.008,.008)
   p=flow(s0,.25,.08+.01*(i%2),0,.055,7,.2,.03,0,0,.1,free=0)
   x=p[-1][0]*1.05;L=r.uniform(.55,.95)
   p+= [V(x,.08,-.6),V(x*1.02,-.25,-.63),V(x*1.04+r.uniform(-.04,.04),-.25-L,-.62)]
   hlock(h,base if i%3 else under,p,r.uniform(.12,.17),.4,twist=r.uniform(-.3,.3),tip=.5)
  # side curtains: frame the face, then fall over the collar onto the chest
  for side in [-1,1]:
   for i in range(8):
    s0=(.1+.03*i)*side%1
    p=flow(s0,.22,.085+.006*i,0,.06,6,.3,.04,0,0,.1,free=0)
    x=p[-1][0]*1.04+side*.02;L=r.uniform(.5,.9)-.05*i
    z=.64 if i<5 else -.62
    p+=[V(x,.1,z*.98),V(x+side*.02,-.25,z),V(x+side*.04+r.uniform(-.03,.03),-.25-L,z)]
    hlock(h,base if i%2 else under,p,r.uniform(.07,.11),.4,twist=r.uniform(-.4,.4),tip=.4)
  # full fringe to the eyes, uneven, with a few separated pieces
  for i in range(13):
   x=-.66+1.32*i/12+random.uniform(-.02,.02)
   y=.70+.05*abs(x)+random.uniform(-.06,.03)-.06*(i%3==1)
   hlock(h,base,[V(x*.55,1.26,.1),V(x*.7,1.22,.55),V(x*.82,1.08,.74),V(x*.86,(1.08+y)/2,.76),V(x*.88+random.uniform(-.03,.03),y,.75)],.085+random.uniform(0,.03),.45,twist=random.uniform(-.3,.3))
 if style=='rio':
  base=hair_mat('Hair',(232,214,172),11,.8,.5);under=hair_mat('Hair under',(170,146,100),12,.35,.55)
  line=frontline(.3,.55,.7)
  cap(h,hair_mat('Hair cap',(190,168,120),13,.3,.5,soft=5),.04,line)
  # short paper-light clumps flaring out from under the cap and flicking up at the ends
  spiky(h,[base,under],line,230,.46,.17,back=.1,up=-.45,seed=1,tmin=.22,stand_fn=lambda t:.45,bend_up=.32,
        fringe=(0,-.25,.9,.3))
  r=random.Random(11)
  for k in range(16):
   x=r.uniform(-.62,.62)
   hlock(h,base if k%3 else under,[V(x*.7,1.12,.5),V(x*.82,1.0,.76),V(x*.92+r.uniform(-.05,.05),.9,.84),V(x+r.uniform(-.12,.12),.93+r.uniform(0,.12),.95)],r.uniform(.08,.12),.4,twist=r.uniform(-1,1),tip=.3)
 if style=='nico':
  base=hair_mat('Hair',(30,30,33),51,.6,.5);under=hair_mat('Hair under',(18,18,20),52,.3,.55)
  cap(h,hair_mat('Hair cap',(20,20,23),53,.3,.5,soft=5),.03,frontline(.3,.55,.68))
  for i in range(24):
   s=.18+.64*i/23
   hlock(h,base if i%3 else under,flow(s,.38,.07,0,.05,3,.3,.05,.1,0,.2),.15,.38,twist=random.uniform(-.6,.6))
  for side in [-1,1]:
   for i in range(5):
    s=(.12+.03*i)*side%1
    hlock(h,base,flow(s,.33,.08,0,.05,4,.45,.03,0,0,.2),.13,.38)
  # messy fringe under the cap bill, hanging over the shades
  for i in range(22):
   x=-.64+1.28*i/21+random.uniform(-.02,.02)
   y=.64+random.uniform(-.05,.09)
   hlock(h,base if i%3 else under,[V(x*.6,1.2,.35),V(x*.75,1.12,.68),V(x*.85+random.uniform(-.04,.04),.9,.78),V(x*.88+random.uniform(-.07,.07),y,.80)],random.uniform(.05,.08),.5,twist=random.uniform(-.8,.8),tip=.3)
 if style=='rune':
  base=hair_mat('Hair',(28,28,31),41,.6,.5);under=hair_mat('Hair under',(16,16,18),42,.3,.55)
  line=frontline(.24,.6,.8)
  cap(h,hair_mat('Hair cap',(18,18,20),43,.3,.5,soft=5),.03,line)
  for i in range(30):
   s0=.16+.68*i/29+random.uniform(-.01,.01)
   p=flow(s0,.3,.08,random.uniform(-.01,.01),.05,6,.3,.05,0,0,.2,free=2,step=.08)
   hlock(h,base if i%3 else under,p,random.uniform(.1,.15),.4,twist=random.uniform(-.5,.5),tip=.35)
  # a few side-swept pieces at the temples, clear of the eyes
  for side in [-1,1]:
   for i in range(4):
    s0=(.08+.025*i)*side%1
    hlock(h,base,flow(s0,.2,.09,side*.004,.05,4,.4,.03,0,0,.2,free=1,step=.07),.07,.45,tip=.3)

# ---------- fur ----------
def fur_textures(col,seed,curly=False):
 rng=np.random.default_rng(seed);W,Hh=256,256
 img=np.zeros((Hh,W,4),'uint8');col=np.array(col,float)
 y,x=np.mgrid[0:Hh,0:W]
 lum=np.zeros((Hh,W));alpha=np.zeros((Hh,W))
 for i in range(260):
  x0=rng.uniform(0,W);ln=rng.uniform(.45,1)*Hh;bend=rng.uniform(-40,40)*(2 if curly else 1);wd=rng.uniform(1.2,3.2)
  yy=np.arange(int(ln));xx=x0+bend*(yy/Hh)**2+(6*np.sin(yy/9+i) if curly else 0)
  for k,(px,py) in enumerate(zip(xx,Hh-1-yy)):
   px=int(px)%W;w=max(1,int(wd*(1-k/ln)))
   lum[int(py),max(0,px-w):px+w]=np.maximum(lum[int(py),max(0,px-w):px+w],.55+.45*k/ln+rng.uniform(-.1,.1))
   alpha[int(py),max(0,px-w):px+w]=1
 rgb=np.clip(lum[...,None]*col,0,255)
 img=np.dstack([rgb,alpha*255]).astype('uint8')
 return Image.fromarray(img,'RGBA')
def fur(parent,m,points,normals,length,width,count,seed,name='Fur',lean=V(0,0,0)):
 'Crossed curved cards. points/normals: arrays of root positions and outward directions to sample from.'
 rng=np.random.default_rng(seed);P=[];F=[];UV=[]
 for i in range(count):
  j=rng.integers(len(points));q=points[j];n=normals[j]/np.linalg.norm(normals[j])
  d=n+lean+rng.normal(0,.35,3);d/=np.linalg.norm(d)
  L=length*rng.uniform(.55,1.25);w=width*rng.uniform(.6,1.3)
  side=np.cross(d,rng.normal(0,1,3));side/=np.linalg.norm(side)
  sag=V(0,-1,0)*rng.uniform(0,.25)
  for card in range(2):
   s=side if card==0 else np.cross(d,side)
   a=len(P);u0=rng.uniform(0,.5)
   for k in range(4):
    t=k/3;c=q+d*L*t+sag*L*t*t
    P.extend([c-s*w*(1-.5*t),c+s*w*(1-.5*t)]);UV.extend([(u0,1-t),(u0+.5,1-t)])
    if k:F.extend([[a+2*k-2,a+2*k-1,a+2*k+1],[a+2*k-2,a+2*k+1,a+2*k]])
 mesh(parent,name,m,P,F,UV)
def fur_mat(name,col,seed,curly=False,rough=.8):
 m=mat(name,fur_textures(col,seed,curly),0,rough)
 materials[m]['alphaMode']='MASK';materials[m]['alphaCutoff']=.4
 return m
