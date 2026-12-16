# Winter collection. All lengths in block units.
def quilting(col,seed):
 y,x=np.mgrid[0:768,0:512];u=x/512;v=y/768
 rng=np.random.default_rng(seed)
 d=np.minimum(u,1-u)
 q=4*v+.035*np.sin(8*u+seed)*np.sin(pi*v)
 f=q%1
 l=.96+.09*np.sin(f*pi)-.15*np.exp(-f*11)-.18*np.exp((f-1)*13)
 l+=.055*np.exp(-((f-.17)/.09)**2)-.11*np.exp(-d*20)
 for i in range(44):
  h=rng.random();a=rng.choice([0,1]);w=rng.uniform(.004,.016)
  r=(v-h+rng.uniform(-.34,.34)*(u-a)+.006*np.sin(u*13+h))/w
  l+=(.14*np.exp(-(r+.95)**2)-.19*np.exp(-r*r))*np.exp(-abs(u-a)*6)
 l+=rng.normal(0,.024,x.shape)+.015*np.sin(2*x+y)
 l[(f<.014)&(x%9<6)]*=.55
 l[(f>.976)&(f<.99)&(x%9<6)]+= .12
 return Image.fromarray(np.clip(l[:,:,None]*col,0,255).astype('uint8'))

def scarf(root):
 yarn=mat('Marl',textile('knit',[176,173,167] if white else [37,38,43],23))
 trim=mat('Selvedge','928f89' if white else '1b1c22')
 for i in range(3):
  def loop(s,t):
   a=s*2*pi;b=t*2*pi
   return V((.982-.048*i+.162*cos(b))*sin(a),.025+.148*i+.164*sin(b)-(.25-.06*i)*cos(a)+(.17 if i==1 else -.15)*sin(a),(.82-.045*i+.164*cos(b))*cos(a)*(1 if white else 1-.21*min(0,cos(a))**2))
  surface(root,'Cowl',yarn if i!=1 else knit,loop,80,20)
  tube(root,trim,[loop(s,.89) for s in np.linspace(0,1,84)],.013,'Rolled edge')
 for side in [-1,1]:
  def panel(s,t):
   return V(side*(.68-.11*t+.09*sin(t*pi))+.49*(s-.5),.155-t*(1.32+.158*side)+side*.13*(s-.5),.815+.116*cos(4*t)+.054*sin(s*12+t*3)+.072*t)
  surface(root,'Scarf',yarn,panel,40,32)
  for a in [.01,.99]:
   tube(root,trim,[panel(a,t) for t in np.linspace(0,1,25)],.016,'Bound hem')
  for j in range(20):
   q=panel((j+.5)/20,1);l=random.uniform(.24,.43) if white else random.uniform(.16,.23)
   tube(root,knit if j%3 else yarn,[q+V(.012*sin(7*t+j)*t+.023*side*t,-t*l,.034*t+.013*sin(t*6)) for t in np.linspace(0,1,10)],.012,'Fringe',5)

def winter_details():
 if white:
  chain(torso,.04,-.945,.571,.89,.37)
  label=Image.new('RGB',(480,80),'#171921')
  ImageDraw.Draw(label).text((22,5),'F R O S T    /    0 2',font=font(43),fill='#ece9de')
  tag=node('Luggage tag',torso,(0,.154,.643),.23)
  surface(tag,'Woven label',mat('Label',label),lambda s,t:V((s-.5)*.71,(.5-t)*.145,0),2,2)
  for i in range(3):
   tube(h,knit,[V(.54*a,.246+.067*i+.092*a*a+.026*sin(a*3+i),.735-.165*a*a) for a in np.linspace(-1,1,33)],.029,'Mask pleat')
 else:
  for i in [-1,1]:
   box(torso,rubber,(-.22+.30*i,.72-.37*i,-.674),(.46,.231,.36),'Deck mount',.04)
  for j in range(3):
   pts=[];faces=[]
   for k in range(145):
    x=random.uniform(-.91,.91);y=random.uniform(-.24,.24);w=random.uniform(.042,.095)
    q=V(x,1.34+y-.055*x*x,.885-.228*x*x-.68*y*y+.022*j)
    a=len(pts)
    pts.extend([q+V(-w,0,0),q+V(w,0,0),q+V(0,.006,.079),q+V(.12*x+random.uniform(-.075,.075),random.uniform(.12,.31),.036)])
    faces.extend([(a,a+2,a+3),(a+2,a+1,a+3),(a,a+1,a+3)])
   mesh(h,'Guard hair',mat('Pile',['1a1c21','25282e','34373e'][j]),pts,faces,smooth=False)
 for s in [-1,1]:
  armnode=next(i for i,n in enumerate(nodes) if n['name']==('Arm_L' if s<0 else 'Arm_R'))
  box(armnode,edge if white else snow,(0,-1.755,0),(1.006,.125,1.029),'Storm cuff',.034)
  tube(torso,metal,[V(s*.47,-.742,.515),V(s*.81,-.26,.515)],.014,'Pocket welt')
  ring(torso,metal,(s*.787,-.323,.54),.027,.052,.009)
 box(torso,rubber,(0,-.45,.524),(.082,.129,.041),'Slider',.01)
 ring(torso,metal,(0,-.562,.566),.041,.079,.013)


def iceprint(d):
 rng=random.Random(215)
 ink=(19,21,25)
 def fissure(x,y,a,w,n):
  for i in range(n):
   a+=rng.uniform(-.68,.68)
   u=x+cos(a)*rng.uniform(14,38);v=y+sin(a)*rng.uniform(9,24)
   d.line((x,y,u,v),fill=ink,width=max(1,int(w)))
   if w>5 and rng.random()<.41:fissure(u,v,a+rng.choice([-1,1]),w*.39,6)
   for _ in range(7):
    X=u+rng.gauss(0,w*2);Y=v+rng.gauss(0,w);r=rng.uniform(.5,w*.31+1)
    d.ellipse((X-r,Y-r,X+r,Y+r),fill=ink)
   w*=.9;x,y=u,v
 for x,y in [(80,157),(402,388),(104,592)]:
  for j in range(9):fissure(x,y,j*.698,rng.uniform(7,25),14)
 d.rectangle((178,352,334,416),fill=ink)
 d.text((191,363),'FROST',font=font(38),fill='white')
