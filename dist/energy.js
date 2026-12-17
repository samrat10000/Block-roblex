import * as T from 'three'
const V=(...p)=>new T.Vector3(...p)
const smooth=(x,a,b)=>T.MathUtils.smoothstep(x,a,b)
const noiseGLSL=`
float hash(vec2 p){
 vec3 c=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
 c+=dot(c,c.yzx+33.33);return fract((c.x+c.y)*c.z);
}
float noise(vec2 p){
 vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float fb(vec2 p){return .55*noise(p)+.28*noise(p*2.13)+.17*noise(p*4.25);}
`
function energyMaterial(color,fragment,vertex=''){
 return new T.ShaderMaterial({
  uniforms:{time:{value:0},force:{value:0},tint:{value:color},age:{value:0}},
  transparent:true,blending:T.CustomBlending,blendSrc:T.SrcAlphaFactor,blendDst:T.OneFactor,blendSrcAlpha:T.ZeroFactor,blendDstAlpha:T.OneFactor,depthWrite:false,side:T.DoubleSide,
  vertexShader:`varying vec2 v; uniform float time,force,age;
   void main(){v=uv;vec3 p=position;${vertex}
    gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
  fragmentShader:`varying vec2 v; uniform float time,force,age;uniform vec3 tint;
  ${noiseGLSL}
  void main(){${fragment}}`
 })
}
// A ribbon always faces the camera along the local tangent of a world-space curve.
function ribbon(parent,count,color){
 const geo=new T.BufferGeometry(),p=new T.BufferAttribute(new Float32Array(count*6),3)
 const uv=[],indices=[]
 for(let i=0;i<count;i++){
  uv.push(0,i/(count-1),1,i/(count-1))
  let k=2*i
  if(i)indices.push(k-2,k-1,k,k,k-1,k+1)
 }
 geo.setIndex(indices);geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setAttribute('position',p)
 const m=energyMaterial(color,`
  float d=abs(2.*v.x-1.);
  vec3 light=tint*(.28*exp(-d*d*4.)+.72*exp(-d*d*38.))+vec3(1.)*exp(-d*d*440.);
  gl_FragColor=vec4(light,force*(1.-smoothstep(.88,1.,v.y)));`)
 const mesh=new T.Mesh(geo,m);mesh.visible=false;mesh.frustumCulled=false;parent.add(mesh)
 const dir=V(),right=V()
 return (points,width,power,view)=>{
  mesh.visible=points.length===count&&power>.012
  if(!mesh.visible)return
  m.uniforms.force.value=power
  for(let i=0;i<count;i++){
   dir.subVectors(points[Math.min(count-1,i+1)],points[Math.max(0,i-1)])
   right.crossVectors(dir,view).normalize().multiplyScalar(width*(1-.7*i/count))
   const a=points[i]
   p.setXYZ(2*i,a.x-right.x,a.y-right.y,a.z-right.z)
   p.setXYZ(2*i+1,a.x+right.x,a.y+right.y,a.z+right.z)
  }
  p.needsUpdate=true
 }
}
function fracture(a,b,steps,amplitude){
 let pts=[a,b]
 for(let j=0;j<steps;j++){
  const next=[a]
  for(let i=1;i<pts.length;i++){
   const m=pts[i-1].clone().lerp(pts[i],.5)
   m.addScaledVector(V(Math.random()-.5,Math.random()-.5,Math.random()-.5),amplitude)
   next.push(m,pts[i])
  }
  amplitude*=.55;pts=next
 }
 return pts
}
export function energy(group,model,cam,mode,hue){
 const hot=mode>=5,storm=mode===4||hot
 const color=new T.Color(hue),view=V(),root=model.getObjectByName('Root')
 const torso=model.getObjectByName('Torso'),head=model.getObjectByName('Head')
 const arms=['Arm_L','Arm_R'].map(k=>model.getObjectByName(k))
 const rim=new T.DirectionalLight(hue,0);rim.position.set(-2,3,-4);group.add(rim)
 const pulse=new T.PointLight(hue,0,7);group.add(pulse)
 const shell=energyMaterial(color,`
  vec2 q=vec2(v.x*25.,v.y*3.6-time*1.62);
  float bend=fb(q*.51+vec2(time*.4,0.));
  q.x+=bend*2.9;
  float n=fb(q),s=fb(q*vec2(2.7,1.4)+vec2(2.,-time));
  float plume=n*.72+s*.28-.085*v.y-.24*pow(v.y,4.);
  float fall=smoothstep(.0,.16,v.y)*(1.-smoothstep(.78,1.,v.y));
  float flame=smoothstep(.355,.66,plume);
  float core=smoothstep(.53,.74,plume);
  float back=1.-smoothstep(.26,.4,abs(v.x-.5));
  vec3 radiance=tint*(flame*1.34+.036)+vec3(.9)*core;
  gl_FragColor=vec4(radiance,force*fall*(.045+.72*back));`,`
  float a=v.x*6.2831853;
  float rise=v.y;
  float wave=sin(a*7.-time*4.+rise*6.)*.18+cos(a*13.+rise*12.-time*6.)*.146;
  float r=(1.27+1.53*sin(3.14159*pow(rise,.79))+wave-.83*rise*rise)*(.66+.34*force);
  p=vec3(sin(a)*r,(7.17+.53*sin(11.*a-time*3.))*rise+.14,cos(a)*r*.72);
  p.x+=.15*sin(10.*rise-time*3.)*rise;`)
 const body=new T.Mesh(new T.PlaneGeometry(1,1,108,48),shell)
 body.frustumCulled=false;group.add(body)
 const floor=energyMaterial(color,`
  vec2 p=v-.5;float r=length(p)*2.;
  float edge=r-age*.91;
  float n=noise(vec2(atan(p.y,p.x)*14.,r*4.-time));
  float ring=exp(-abs(edge+.023*n)*65.)*(1.-smoothstep(.32,1.,age));
  float haze=exp(-r*r*9.)*(.31+.21*n);
  gl_FragColor=vec4(tint*(haze+ring)+ring*.45,force);`)
 const wave=new T.Mesh(new T.PlaneGeometry(10,10),floor)
 wave.rotation.x=-Math.PI/2;wave.position.y=.012;group.add(wave)
 const arcs=[]
 // Separate wisps rise through and beyond the envelope, thinning towards their tips.
 const jets=new T.Group();group.add(jets)
 const jetMat=energyMaterial(color,`
  float x=abs(2.*v.x-1.);
  float glow=exp(-x*x*5.)*.55+exp(-x*x*42.);
  gl_FragColor=vec4(tint*glow+vec3(.83)*exp(-x*x*85.),force*sin(v.y*3.14159)*.84);`)
 for(let k=0;k<28;k++){
  const geo=new T.PlaneGeometry(1,1,2,16),a=geo.attributes.position
  const jet=new T.Mesh(geo,jetMat);jet.frustumCulled=false;jets.add(jet)
  const seed=k*12.9898,side=k%2?1:-1
  arcs.push((t,P,power)=>{
   const u=(t*(.57+.13*Math.cos(seed))+k*.38197)%1
   const life=Math.sin(u*Math.PI)
   const radius=.84+.51*Math.sin(seed*2)+u*1.87
   const tall=(.88+.44*Math.sin(seed))*life
   const y=.12+u*(3.9+1.59*Math.cos(seed*.46))
   jet.position.set(radius*side*(.6+.4*power),y,-.32+Math.sin(seed))
   for(let j=0;j<a.count;j++){
    const v=geo.attributes.uv.getY(j)
    const curl=.17*Math.sin(6*v+seed+t*3)*v
    const w=(geo.attributes.uv.getX(j)-.5)*.55*life*(1.-v*v)
    a.setXYZ(j,w+side*(v*(.66+.39*Math.sin(seed))-.28*v*v+curl)*tall,v*1.73*tall,0)
   }
   a.needsUpdate=true
  })
 }
 if(storm)for(let i=0;i<4;i++){
  let born=-10,next=1.29+i*.127,path,twigs
  const bolt=ribbon(group,33,color),branches=[ribbon(group,9,color),ribbon(group,9,color)]
  arcs.push((t,P)=>{
   const s=i%2?1:-1,A=P[i%2]
   if(t>=next){
    born=t;next=t+.19+Math.random()*.46
    const B=V(s*(.65+Math.random()*.65),i<2?3.1+Math.random()*1.3:-A.y+.06,Math.random()-.6)
    path=fracture(V(),B,5,1.31)
    twigs=[8,18].map(j=>fracture(path[j],path[j].clone().add(V(s*(.34+Math.random()*.39),B.y*.24,Math.random()*.47)),3,.46))
   }
   if(!path)return
   const age=t-born,bright=Math.exp(-age*10)+.62*Math.exp(-Math.abs(age-.103)*59)
   const world=a=>a.clone().add(A)
   bolt(bright>.012?path.map(world):[],.155,bright*1.25,view)
   branches.forEach((draw,j)=>draw(bright>.012?twigs[j].map(world):[],.083,bright*.83,view))
   if(bright>pulse.intensity/8){pulse.position.copy(A);pulse.intensity=8*bright}
  })
 }
 // Elastic filaments lag behind hand movement and spring out on release.
 if(hot)for(let i=0;i<4;i++){
  const draw=ribbon(group,65,color),s=i%2?1:-1
  const curve=Array.from({length:65},()=>V())
  arcs.push((t,P,power)=>{
   const spread=smooth(t,1.13,1.86),stretch=1+.27*Math.sin(t*4.3+i)
   curve.forEach((p,j)=>{
    const f=j/64,a=f*5.6-t*2.2+i*1.9,w=Math.sin(f*Math.PI)
    p.copy(P[i%2])
    p.x+=s*(w*(.75+.56*Math.sin(a))*stretch-.95*f*f)*spread
    p.y+=f*(3.1+.88*stretch)*spread+.38*w*Math.cos(a)
    p.z+=w*1.46*Math.cos(a)-.55*f
   })
   draw(curve,.188,.7*power*spread,view)
  })
 }
 let start
 return (clock,locators,allowPose,fighting)=>{
  if(start===undefined)start=clock
  const t=clock-start,charge=smooth(t,0,1.25),release=smooth(t,1.22,1.58)
  const kick=Math.max(0,t-1.22),snap=Math.sin(kick*10)*Math.exp(-kick*3.6)
  const hold=1+.063*Math.sin(t*4.5)+.033*Math.cos(t*9.1)
  const strength=.29*charge+.71*release*hold+.51*snap
  if(!fighting)root.position.y=release*(.37+.083*Math.sin(t*2.7))+.24*snap
  if(allowPose){
   head.rotation.x=.075+.42*charge-.61*release-.25*snap
   torso.rotation.x=.12*(charge-release)-.068*snap
   arms.forEach((arm,i)=>{
    arm.rotation.z=(i?1:-1)*(.08+.045*charge+.223*release+.28*snap+.022*Math.sin(3*t))
    arm.rotation.x=-.43*charge+.28*release+.068*Math.cos(t*3)
   })
  }else if(!fighting)torso.rotation.x=0
  cam.getWorldDirection(view)
  body.rotation.y=Math.atan2(-view.x,-view.z)
  const P=locators.map(o=>o.getWorldPosition(V()))
  for(const m of [shell,floor]){
   m.uniforms.time.value=t;m.uniforms.force.value=strength*(hot?.97:storm?.78:.45)
   m.uniforms.age.value=Math.min(1,kick/.76)
  }
  rim.intensity=strength*3.3;pulse.intensity=0
  jets.rotation.y=body.rotation.y;jetMat.uniforms.force.value=release*(hot?1:storm?.72:.28)
  for(const fn of arcs)fn(t,P,strength)
  return {P,t,power:strength,release}
 }
}
