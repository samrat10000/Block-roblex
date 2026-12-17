"""Veil, the chain bearer. Uses the same rigid sockets as the rest of Studio 2."""
from pathlib import Path
exec(Path('cast.py').read_text().split('for idx,name,col in')[0])
indexed_meshes=True
random.seed(62)
nodes=[];materials=[];views=[];meshes=[];images=[];access=[];data=bytearray()
idx=9;white=False
def weave(kind,col,seed,rough=.78):
 rng=np.random.default_rng(seed)
 y,x=np.mgrid[0:640,0:512];u=x/512;v=y/640
 L=1+rng.normal(0,.062,x.shape)+.066*np.sin((x+y)*1.48)
 for k,a in [(9,.064),(37,.084),(94,.075)]:
  L+=np.array(Image.fromarray(rng.normal(0,a,(k,k)).astype('f')).resize((512,640),Image.Resampling.BICUBIC))
 L-=.33*np.exp(-np.minimum(u,1-u)*14)
 if kind=='knit':L+=.16*np.cos(1.2*y+.65*np.sin(x*.48))+.075*np.sin(x*.46)
 if kind=='hood':L+=.12*np.cos(28*u+4*v)+.065*np.sin(77*u+7*v)
 if kind=='sleeve':
  for i in range(7):
   r=(u-.13*i-.12*v-.07*np.sin(3*v+i*.6)+.13*v**4)/.046
   L+=(.3*np.exp(-(r+.88)**2)-.4*np.exp(-r*r))*np.sin(pi*v)**.6
 if kind=='denim':
  for a in [0,1]:
   for i in range(5):
    r=(v-.94+.074*i+abs(u-a)*(.08+.074*i)+.022*np.sin(7*u+i))/.018
    L+=(.61*np.exp(-(r+.99)**2)-.68*np.exp(-r*r))*np.exp(-abs(u-a)*3)
 if kind in ['sleeve','denim','tunic']:
  for i in range(30):
   a=rng.choice([0.,1.]);b=rng.uniform(.68,.98) if i<19 else rng.uniform(.04,.98)
   r=(v-b+(u-a)*rng.uniform(-.55,.55)+.024*np.sin(u*7+i))/rng.uniform(.007,.032)
   L+=(.44*np.exp(-(r+.97)**2)-.52*np.exp(-r*r))*np.exp(-abs(u-a)*5)
 img=Image.fromarray(np.clip(L[:,:,None]*col,0,255).astype('uint8'))
 d=ImageDraw.Draw(img)
 def sew(P):
  d.line(P,fill='#171821',width=9)
  d.line([(a+2,b+3) for a,b in P],fill='#727582',width=2)
  for (a,b),(c,e) in zip(P,P[1:]):
   N=max(1,int(np.hypot(a-c,b-e)/10))
   for i in range(N):
    X=a+(c-a)*i/N;Y=b+(e-b)*i/N
    d.line((X+6,Y+6,X+6+(c-a)*.45/N,Y+6+(e-b)*.45/N),fill='#9a9ca3',width=1)
 if kind=='denim':
  sew([(18,4),(20,626)]);sew([(488,0),(492,630)])
  for j in [8,86,598,612]:sew([(0,j),(512,j+3)])
  sew([(173,87),(148,141),(88,177),(15,188)] if seed==56 else [(339,87),(364,141),(424,177),(497,188)])
  for i in range(5):
   X=i*114+15
   d.rounded_rectangle((X,8,X+27,93),5,fill='#282932',outline='#626471',width=3)
   for j in range(12,90,8):d.line((X+8,j,X+8,j+3),fill='#b4b4b2',width=2)
  for i in range(230):
   X=rng.integers(0,500);Y=rng.choice([rng.integers(15,90),rng.integers(548,614)])
   d.line((X,Y,X+rng.integers(1,30),Y-2),fill='#777980',width=1)
 if kind=='tunic':
  for a in [20,474]:sew([(a,0),(a+8,616)])
  sew([(0,600),(512,618)])
 if kind=='sleeve':
  sew([(16,2),(35,600)]);sew([(467,0),(490,630)])
 return mat(kind,img,0,rough)

ink=mat('Ink','15151e');edge=mat('Piping','30323e');nickel=mat('Tarnished silver','abaebb',.52,.27)
silver=mat('Polished silver','e4e6ed',.38,.21);thread=mat('Pale thread','989baa')
hood=weave('hood',[67,74,95],12);wool=weave('knit',[79,80,91],13)
coat=weave('tunic',[59,60,71],9);sidecloth=weave('plain',[44,45,55],26)
sleeve=weave('sleeve',[54,55,65],28,.52)
root=node('Root');torso=node('Torso',root,(0,3,0));h=node('Head',torso,(0,1,0))
box(torso,coat,(0,0,0),(2,2,1),'Tunic',.054,sidecloth)
def cable(parent,m,fn,r,name='Cord',N=36):
 tube(parent,m,[fn(t) for t in np.linspace(0,1,N)],r,name,7)
def links(parent,fn,N,r):
 for i in range(N):
  t=(i+.5)/N;A=fn(t);d=fn(t+.001)-fn(t-.001);d/=np.linalg.norm(d)
  B=np.cross(d,V(0,0,1));B/=np.linalg.norm(B)
  C=B*cos(.23+i%2*1.14)+np.cross(d,B)*sin(.23+i%2*1.14)
  cable(parent,silver if i%3 else nickel,lambda a:A+r*(d*cos(2*pi*a)+.64*C*sin(2*pi*a)),r*.193,'Forged link',13)
def shard(parent,c,r,m):
 q=V(*c);a,b,d=r
 mesh(parent,'Cut crystal',m,[q+V(a*cos(i*pi/3),0,d*sin(i*pi/3)) for i in range(6)]+[q+V(0,b*.58,0),q-V(0,b,0)],[(i,(i+1)%6,j) for i in range(6) for j in (6,7)],smooth=False)
for s,tag in [(-1,'L'),(1,'R')]:
 arm=node('Arm_'+tag,torso,(s*1.522,.924,0))
 box(arm,sleeve,(0,-.8,0),(.994,1.744,1.02),'Gathered silk',.055)
 box(arm,edge,(0,-1.84,0),(1.003,.398,1.029),'Cuff',.033)
 for j in [-1,1]:
  box(arm,ink,(0,-1.84+.174*j,0),(1.01,.027,1.037),'Leather binding',.011)
 for i in range(4):
  y=-1.71-i*.086
  ell(arm,ink,(-s*.21,y,.522),(.069,.044,.019))
  ell(arm,silver,(-s*.21,y,.54),(.049,.029,.021),'Pearl stud')
 box(arm,sidecloth,(s*.218,-1.84,.519),(.42,.25,.023),'Tab')
 if s<0:
  for j in [-1,1]:
   links(arm,lambda t:V(1.08*t-.54,-1.306+j*.355*(t-.5)-.053*sin(t*pi),.542+.054*sin(t*pi)),18,.042)
   for a in [-1,1]:
    cable(arm,nickel,lambda t:V(.513*a,-1.306+j*.175*a,.53-1.04*t),.014)
  ring(arm,silver,(-.52,-1.57,.534),.061,.074)
  shard(arm,(-.53,-1.809,.544),(.063,.29,.038),nickel)
 leg=node('Leg_'+tag,root,(s*.511,2,0))
 denim=weave('denim',[38,39,47],57+s)
 box(leg,denim,(0,-1,0),(.998,2,1),'Faded denim',.041,sidecloth)
 box(leg,ink,(0,-1.964,0),(1.003,.078,1.011),'Boot sole',.025)
 for x in [-.39,.36]:ell(leg,nickel,(x,-.164,.509),(.028,.026,.017))
 for j in [0,.045]:
  cable(leg,edge,lambda a:V(a*.96-.48,-.197+j,-.507),.012)
  cable(leg,edge,lambda a:V(a*.96-.48,-1.854+j,-.507),.011)
 cable(leg,edge,lambda a:V(.616*a-.308,-.277,-.511),.012)
 for j in [0,.023]:
  for k in [-1,1]:
   cable(leg,edge,lambda a:V(k*(.308-j),-.277-.465*a,-.511),.009)
  cable(leg,thread,lambda a:V(.616*a-.308,-.742+.061*abs(2*a-1)+j,-.511),.005)
 if s==1:
  links(leg,lambda t:V(-.22+t*.705,-.242-.305*sin(pi*t)-.073*t,.54+.085*sin(pi*t)),21,.032)
  ell(leg,silver,(-.431,-.134,.527),(.049,.039,.019))
# Sculpted double hood, open from the front
ell(h,hood,(0,.634,-.09),(.81,.821,.716),'Lining')
def arch(s,t):
 a=(s-.5)*pi
 k=cos(a)**.68
 x=.928*sin(a)*(.99-.09*t)+.11*k-.024*sin(17*a+4*t)
 y=.025+1.625*k-.14*abs(sin(a))-.143*sin(a)+.043*cos(7*a+5*t)
 z=.635-.27*abs(sin(a))+.08*cos(5*a)
 return V(x*(1-.98*t**3.7),y*(1-.6*t**3)+.222*sin(t*pi),z-1.53*t)
surface(h,'Storm hood',hood,arch,92,40)
for i in [0,.042,.15,.49]:
 cable(h,edge if i!=.042 else thread,lambda s:arch(s,i)+V(0,.006,.002),.029 if not i else .009,'French seam',94)
for a in np.linspace(.12,.88,59):
 cable(h,thread,lambda u:arch(a+.007*u,.078)+V(0,.012,.008),.006,'Topstitch',3)
for s in [-1,1]:
 surface(h,'Hood gusset',hood,lambda u,v:V(s*(.86+.027*sin(v*9)-.16*u-.1*v),-.14+.86*u,.43-v*1.06),16,24)
 cable(h,edge,lambda t:V(.88*s-.114*s*t,t-.08,.45),.03)
 for i in range(3):
  a=.5+s*(.154+.045*i);q=arch(a,.055)
  cable(h,thread,lambda t:q+V(.039*cos(2*pi*t),.049*sin(2*pi*t),.029),.009,'Embroidery',12)
# Pearl fringe, laid in three different lengths
hair=[mat('Pearl','d3d1c7'),mat('Frosted ends','f2eee4'),mat('Shadow root','a5a6a6'),mat('Moonlight','e2e0db')]
ell(h,hair[0],(0,.677,.228),(.647,.681,.412),'Underlayer')
surface(h,'Rear pleat',hood,lambda s,t:V((s-.5)*(.24+.18*t),1.215*(1-t),-.812-.096*sin(pi*t)+.034*cos(s*2*pi)+.19*(1-t)**6),24,24)
cable(h,edge,lambda t:V(0,1.216*(1-t),-.854-.096*sin(pi*t)+.19*(1-t)**6),.012)
for layer in range(3):
 for i in range(21):
  x=(i-10)*.064
  r=random.uniform(.058,.121);lean=random.uniform(.066,.301)
  y=.157+.149*layer+random.uniform(-.112,.131)+.103*sin(6*x+layer)
  def lockpoint(u,t):
   a=2*pi*u;w=r*(1-t**2.36)**1.32
   X=x*(.78+.22*t)+.056-lean*t*(.68 if layer==0 else 1)+.085*sin(5*x)*t-.055*sin(t*pi)+w*cos(a)
   Y=1.566-.61*abs(x)+(y-1.566+.61*abs(x))*t+.042*sin(a)*w
   Z=.625+.039*layer-.43*x*x+.071*sin(pi*t)-.33*(1-t)**3+.5*w*sin(a)
   return V(X,Y,Z)
  surface(h,'Pearl lock',hair[random.choice([[2,0],[0,3],[1,3]][layer])],lockpoint,9,16)
  if layer==2:cable(h,hair[1],lambda t:lockpoint(.22,t),.005,'Filament',15)
# Asymmetric shawl
sc=node('Scarf',torso,(0,.91,0))
for i in range(3):
 def fold(s,t):
  a=s*2*pi;b=t*2*pi
  return V((1.088+.139*cos(b)-.047*i)*sin(a),.082*i+.14*sin(b)-.425*max(0,cos(a))**3+.113*sin(a+i*.86),(.783+.132*cos(b)+.035*i)*cos(a))
 surface(sc,'Bias wrap',wool,fold,80,18)
 cable(sc,edge,lambda s:fold(s,.86),.013,'Welt',82)
def tail(s,t):
 return V(.605+.728*(s-.5)+.067*sin(4*t),.092-1.776*t+.159*(s-.5)-.074*cos(5*s)*t,.743+.05*sin(11*s+3*t)+.028*cos(26*s)+.045*sin(5*t))
surface(sc,'Long drape',wool,tail,46,38)
for a in [.015,.985]:cable(sc,edge,lambda t:tail(a,t),.017)
for i in range(24):
 q=tail((i+.5)/24,1);d=random.uniform(.114,.326)
 cable(sc,edge if i%3 else wool,lambda t:q+V(.023*sin(t*6+i)*t,-d*t,.019*t),.009,'Tassel',9)
links(torso,lambda t:V(.85*t-.425,.722-.4*sin(pi*t),.589),24,.031)
shard(torso,(0,.237,.659),(.078,.194,.041),silver)
for p,n,c in [(torso,'Heart',(0,.237,.695)),(h,'Brow',(0,.721,.76))]+[(next(i for i,n in enumerate(nodes) if n['name']=='Arm_'+tag),'Palm_'+tag,(0,-2,.21)) for tag in ['L','R']]:
 node(n,p,c)
save('Veil')
