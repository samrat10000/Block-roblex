def ring(parent,m,c,w,h,r=.018,plane='xy'):
 def point(t):
  a,b=w*cos(t),h*sin(t)
  return V(*c)+(V(a,b,0) if plane=='xy' else V(a,0,b))
 tube(parent,m,[point(t) for t in np.linspace(0,2*pi,35)],r,'Rim')
def lock(parent,m,start,end,w):
 s=V(*start);d=V(*end)-s
 surface(parent,'Taper',m,lambda a,t:s+d*t+V(w*cos(2*pi*a)*(1-t**2),.053*sin(t*pi),w*.66*sin(2*pi*a)*(1-t**2)+w*.44*sin(t*pi)),8,7)
def chain(parent,x,y,z,w,d):
 for i in range(26):
  t=i/25
  ring(parent,metal,(x+w*t,y-d*sin(t*pi),z),.033,.043 if i%2 else .022,.009)
def printwork(img,kind):
 d=ImageDraw.Draw(img);dark=(22,23,30);chalk=(239,238,230);steel=(149,153,155)
 def seam(pts,c=steel):
  d.line(pts,fill=dark,width=7);d.line([(x+3,y+4) for x,y in pts],fill=c,width=2)
 def word(x,y,s,size,c=chalk):d.text((x,y),s,font=font(size),fill=c)
 if kind=='jeans':
  for i in range(13):
   y=515+random.randrange(150);x=random.randrange(410)
   d.line((x,y,x+random.randrange(16,93),y-5),fill=steel if not white else dark,width=1)
  if idx in [1,3,6,8]:
   for i in range(2):
    seam([(42+i*10,265),(466-i*10,265),(460-i*10,466),(51+i*10,466),(42+i*10,265)])
   d.polygon([(40,264),(463,264),(447,312),(257,341),(49,305)],fill=(54,60,72) if idx!=8 else (76,70,63))
   d.ellipse((240,298,263,321),fill=steel)
  if idx==7:
   for j in [90,347,540]:seam([(0,j),(82,j+22),(430,j+22),(512,j)])
   d.rectangle((348,372,452,410),fill=dark);word(358,374,'VII',28)
  return
 if kind=='arm':
  if idx==7:
   for i in range(3):d.rectangle((10,232+i*59,502,266+i*59),fill=dark)
  elif idx in [1,3,6]:
   d.rounded_rectangle((274,118,425,240),12,outline=chalk,width=5)
   word(293,144,['','R/2','','V/L','','','N°'][idx],52)
  return
 if kind!='body':return
 if idx in [0,2,3,6]:
  for s in [-1,1]:
   x=256+174*s;seam([(x+32*s,433),(x-48*s,633),(x-28*s,650),(x+51*s,449),(x+32*s,433)])
  for i in range(0,512,7):d.line((i,741,i,767),fill=dark,width=2)
  d.rounded_rectangle((237,294,273,372),6,outline=chalk,width=6)
 if idx==2:
  word(26,276,'NOCT',68);word(269,276,'URNE',68)
  d.ellipse((380,90,464,174),outline=chalk,width=6);word(398,108,'17',39)
 if idx==1:
  for s in [-1,1]:
   d.polygon([(256,136),(256+72*s,216),(256+147*s,4),(256+65*s,0)],fill=(228,234,236),outline=steel)
  d.polygon([(176,0),(336,0),(256,143)],fill=(202,141,90))
  d.rectangle((0,709,511,746),fill=(155,40,30));word(70,344,'SUNDAY',87)
  d.arc((345,198,450,317),0,180,fill=dark,width=8);d.line((344,256,455,256),fill=dark,width=6)
 if idx==5:
  for i in range(7):d.ellipse((246,110+i*93,264,128+i*93),outline=steel,width=3)
  for s in [-1,1]:d.polygon([(256,70),(256+61*s,171),(256+128*s,0)],fill=chalk,outline=steel)
  d.polygon([(209,33),(301,33),(280,116),(307,632),(256,709),(205,632),(232,116)],fill=dark)
  seam([(334,261),(463,261),(463,416),(401,452),(334,416),(334,261)])
 if idx==7:
  for y in [118,355,616]:seam([(0,y),(90,y+39),(420,y+39),(512,y)])
  word(63,445,'ORBIT',95,dark)
 if idx==8:
  for i in range(9):seam([(0,127+i*75),(230,188+i*64),(512,99+i*75)],(117,109,91))
def extras():
 brass=mat('Brass','ba925d',.42,.4);bone=mat('Bone',textile('plain',[199,186,163],67));pink=mat('Ceramic','e297b5',.24,.38)
 if idx==0:
  for s in [-1,1]:
   tube(torso,rubber if white else edge,[(s*.72,.994,.465),(s*.813,.61,.566),(s*.771,.242,.59)],.027)
   tube(torso,metal,[(s*.771,.242,.59),(s*.771,.159,.59)],.031)
   if not white:
    for i in range(4):ell(h,metal,(s*1.012,.53+i*.087,.135),(.015,.024,.024))
    tube(h,edge,[(s*.862,1.103,0),(s*.63,1.55,.057),(s*.33,1.735,.04),(0,1.77,0)],.019)
  if white:
   strap=node('Webbing',torso,(0,.154,.55),.23)
   box(strap,edge,(0,0,0),(2.05,.17,.035))
   box(strap,metal,(0,0,.03),(.342,.204,.036))
   box(strap,rubber,(0,0,.054),(.25,.124,.026))
  return
 if idx in [1,3,6]:
  chain(torso,.09,-.94,.567,.9,.29)
  for i in range(11):
   box(torso,metal,(-.9+.18*i,-.94,.534),(.086,.074,.041),'Stud')
 if idx==1:
  ring(h,snow,(0,1.491,.77),.15,.155,.019)
 if idx==2:
  for s in [-1,1]:
   tube(torso,rubber,[(s*.56,1.07,.419),(s*.441,.826,.55),(s*.48,.066,.574)],.032)
  ell(h,rubber,(0,1.212,.555),(.836,.093,.633))
  for i in range(4):ring(torso,metal,(.896,-.821-i*.149,.607),.068,.116,.025)
  box(torso,metal,(.896,-1.46,.607),(.205,.182,.09))
 if idx==3:
  surface(h,'Beanie cuff',accent,lambda s,t:V(.891*sin(2*pi*s),1.02+.316*t,.863*cos(2*pi*s)))
  for i in range(35):
   a=i*2*pi/35;tube(h,edge,[(.896*sin(a),1.02,.87*cos(a)),(.896*sin(a),1.318,.87*cos(a))],.011)
  for s in [-1,1]:
   tube(h,metal,[(s*.731,1.846,.17),(s*.59,2.127,.235),(s*.602,2.236,.26)],[.041,.024,.006])
 if idx==5:
  ell(h,snow,(0,1.218,-.092),(.892,.56,.789))
  tube(h,rubber,[V(.069,.998+.794*sin(a),.798*cos(a)-.09) for a in np.linspace(.37,2.77,20)],.058)
  for s in [-1,1]:ell(h,rubber,(s*.791,.69,.029),(.158,.37,.324))
  ell(h,rubber,(0,.29,.677),(.151,.124,.036))
  box(h,snow,(0,.334,.709),(.183,.041,.012))
  box(shoulder,edge,(0,-1.699,0),(1.04,.21,1.068))
  ell(shoulder,brass,(0,-1.702,.566),(.208,.209,.051))
  ell(shoulder,rubber,(0,-1.702,.604),(.158,.158,.034))
  tube(shoulder,snow,[(0,-1.606,.64),(0,-1.7,.645),(.081,-1.752,.64)],.012)
 if idx==6:
  # shearling collar: a dense pile of crossed fur cards over a soft roll, both lapels
  shear=fur_mat('Fur shearling',(252,250,246),71,curly=True,rough=.9)
  pts=[];nrm=[]
  for s in [-1,1]:
   line=[V(s*(.21+.701*t),.607+.481*t,.565-.287*t) for t in np.linspace(0,1,9)]
   tube(torso,snow,line,.075,'Collar roll',9)
   for t in np.linspace(0,1,60):
    q=V(s*(.21+.701*t),.607+.481*t,.565-.287*t)
    for a in np.linspace(-1.2,1.2,5):
     n=V(s*.45*cos(a)+.2*sin(a)*s,.55+.3*sin(a),.75*cos(a));pts.append(q+n*.05);nrm.append(n)
  fur(torso,shear,np.array(pts),np.array(nrm),.16,.08,1300,71,'Shearling',lean=V(0,-.15,0))
  beard=hair_mat('Beard',(26,25,28),63,.3,.6)
  surface(h,'Goatee',beard,lambda s,t:V(.12*t*sin(2*pi*s),.075+.075*t*cos(2*pi*s),.6+.035*(1-t*t)),24,8)
  bag=node('Satchel',torso,(1.414,-1.386,.68),.165)
  box(bag,rubber,(0,0,0),(.964,.916,.495),'Bag',.123)
  box(bag,edge,(0,.146,.26),(.9,.474,.104));box(bag,metal,(0,-.08,.339),(.17,.167,.06))
  tube(bag,edge,[(-.368,.316,0),(-.32,.704,0),(.306,.704,0),(.361,.316,0)],.048)
 if idx==4:
  for i in range(3):ring(h,brass,(-.55,1.48,.618),.181-.049*i,.174-.044*i,.023)
  tube(h,brass,[(-.53,1.36,.582),(-.977,1.822,.202),(-.941,2.187,.088),(-.731,2.44,.039)],[.048,.124,.079,.003])
  for i in range(17):
   a=2*pi*i/16;ell(torso,brass,(.792*sin(a),1.12,.666*cos(a)),(.047,.047,.047))
 if idx==7:
  ell(h,snow,(0,.692,0),(.928,.927,.895))
  ell(h,rubber,(0,.691,.635),(.741,.743,.323))
  ring(h,pink,(0,.69,.818),.699,.699,.077)
  for a in [-.72,.72]:
   sym=node('Loop',h,(0,.68,.991),a)
   ring(sym,snow,(0,0,0),.182,.437,.033)
  ring(h,pink,(0,1.941,0),.722,.722,.077,'xz');ring(h,brass,(0,1.925,0),.614,.614,.023,'xz')
  for s in [-1,1]:
   ell(h,pink,(s*.858,.692,.034),(.165,.399,.37))
   for j in range(3):
    ring(h,snow,(s*.46,.62+j*.075,.92),.014,.014,.01)
   tube(torso,edge,[(s*.875,.887,.538),(s*.527,.439,.567),(s*.222,.443,.576)],.039)
   box(torso,pink,(s*.546,.439,.589),(.181,.162,.08))
   for k in range(3):box(torso,edge,(s*(.739+.077*k),-.649,.536),(.043,.18,.056))
   tube(h,pink,[(s*.853,.676,0),(s*1.241,1.841,0)],[.071,.008])
   a=nodes.index(next(o for o in nodes if o['name']==('Arm_L' if s<0 else 'Arm_R')))
   box(a,edge,(0,-1.4,0),(1.085,.954,1.078))
   ring(a,pink,(0,-1.404,.59),.398,.398,.092)
   ell(a,pink,(0,-1.405,.581),(.257,.257,.104))
   for i in range(4):box(a,pink,(s*.551,-1.04-.23*i,.141),(.186,.188,.553))
 if idx==8:
  ell(h,knit,(0,.777,-.224),(.964,1.006,.814))
  ell(h,bone,(0,.766,.494),(.768,.764,.396))
  ell(h,bone,(0,.369,.832),(.351,.544,.232))
  lock(h,bone,(0,1.28,.746),(0,.076,1.146),.163)
  for side in [-1,1]:
   tube(h,bone,[(side*.14,.894,.966),(side*.369,1.069,.859),(side*.62,1.129,.727),(side*.754,1.04,.57)],[.078,.118,.093,.004])
   tube(h,bone,[(side*.174,.614,.971),(side*.516,.565,.801),(side*.644,.714,.699)],[.059,.089,.061])
   tube(h,edge,[(side*.08,1.395,.613),(side*.205,1.288,.716),(side*.186,1.224,.77),(side*.276,1.155,.806)],.012)
   lock(torso,bone,(side*.795,1.233,.398),(side*.974,-.864,.652),.12)
   for j in range(3 if side==1 else 0):
    tube(torso,knit,[V(.861*sin(t),.863+.099*j-.185*cos(t),.823*cos(t)) for t in np.linspace(0,2*pi,41)],.087)
  belt=node('Sash',torso,(0,-.66,.536),-.17)
  box(belt,bone,(0,0,0),(2.17,.229,.102))
  for yy in [-.087,.087]:tube(belt,edge,[(-1.076,yy,.054),(1.076,yy,.054)],.012)
  box(belt,brass,(-.581,0,.061),(.234,.243,.073))
  for s in [-1,1]:
   socket=node('Socket',h,(s*.369,.788,.812),s*.33)
   ell(socket,rubber,(0,0,0),(.226,.143,.076))
   ell(h,rubber,(s*.127,.122,1.017),(.066,.115,.045))
   tube(h,bone,[(s*.51,1.262,.416),(s*.819,1.761,.267),(s*.879,2.31,.088),(s*.608,2.737,.029),(s*.384,2.856,0)],[.133,.086,.062,.038,.003])
   tube(h,bone,[(s*.795,1.704,.259),(s*1.283,1.947,.145),(s*1.448,2.34,.046)],[.088,.057,.004])
   tube(h,bone,[(s*.874,2.293,.095),(s*1.053,2.31,.11),(s*1.155,2.54,.06)],[.056,.045,.005])
   for i in range(4):
    band=node('Wrap',nodes.index(next(o for o in nodes if o['name']==('Arm_L' if s<0 else 'Arm_R'))),(0,-.374*i-.244,0),.18*(-1)**i)
    box(band,bone,(0,0,0),(1.04,.23,1.039))
   tube(torso,brass,[(s*.63,.878,.55),(s*.216,.4,.587),(0,.259,.591)],.022)
  for i in range(5):
   surface(torso,'Wind scarf',knit,lambda s,t:V(.45+s*(2.55-.205*i),1.047+.208*sin(5*s+i*.2)-.088*i+t*.108,.374+.119*cos(7*s+i)),28,3)
  lock(torso,bone,(0,.266,.611),(0,-.11,.643),.088)

