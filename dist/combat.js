import * as T from 'three'
export const moves=[]
// Seconds, forward travel, lift, twist, lean, shoulder pitches, hip pitches,
// heading, bank and arm spread. Positive pitch takes the fist backwards.
const guard=[0,0,0,.24,.06,-.95,-.69,-.16,.16,0,0,.1]
function move(name,duration,hits,...keys){
 const frames=[guard,...keys,[duration,...guard.slice(1)]]
 for(const row of frames){row[9]??=0;row[10]??=0;row[11]??=.1}
 for(const [t] of hits){
  const i=frames.findIndex(k=>k[0]===t)
  if(i<0)throw Error(name)
  if(frames[i+1][0]-t>.11)frames.splice(i+1,0,[t+.084,...frames[i].slice(1)])
 }
 moves.push({name,duration,hits,frames})
}
move('Jab · cross',1.32,[[.29,0],[.64,1]],
 [.19,-.13,0,-.28,.09,-.41,-1.13,-.13,.19],
 [.29,.19,0,.57,.17,-1.72,-.85,-.26,.16,0,-.07],
 [.51,.05,0,.67,.08,-.95,-.14,-.24,.13],
 [.64,.46,0,-.68,.21,-.61,-1.84,-.3,.22,0,.09],
 [.97,.21,0,-.21,.08,-1.06,-1.13,-.24,.13])
move('Rising uppercut',1.65,[[.61,1]],
 [.35,-.17,0,.62,.32,-1.13,.36,-.32,.36,0,-.2,.21],
 [.51,.34,.12,-.28,.11,-.74,-1.38,.14,-.24],
 [.61,.62,.47,-.63,-.18,-.14,-2.52,.56,-.35,0,.18],
 [.93,.64,.62,-.76,-.15,.18,-2.88,.54,-.31,0,.14,.2],
 [1.24,.37,0,-.35,.27,-.52,-1.17,.18,-.24])
move('Cyclone kick',1.62,[[.92,3]],
 [.3,-.21,0,-.38,.18,-.56,-1.31,.29,-.32,-.62,.14,.24],
 [.58,.13,.25,.48,.23,-.23,.36,.44,-.69,1.44,.23,.92],
 [.79,.38,.59,.61,.12,.05,.34,.39,-1.51,4.92,-.19,.81],
 [.92,.52,.46,.48,-.31,-.62,.26,.26,-1.68,6.03,-.27,.72],
 [1.25,.43,.08,.17,.12,-.78,-.43,-.1,-.58,6.77,-.21,.39])
moves.at(-1).frames.at(-1)[9]=2*Math.PI
move('Axe drop',1.78,[[1.01,2]],
 [.31,-.13,0,.42,.25,-.27,-.88,.21,-.17,0,.16,.35],
 [.64,.25,.63,.16,-.39,-.19,.67,-2.04,.49,0,.28,.62],
 [.8,.4,.75,.07,-.41,-.56,.32,-2.26,.53,0,.24,.68],
 [1.01,.69,.15,-.24,.19,.43,-1.36,-1.16,.13,0,-.13,.21],
 [1.28,.5,0,-.33,.42,.24,-.55,-.28,.22,0,-.1,.29])
move('Flash step',1.51,[[.53,1]],
 [.28,-.45,0,.74,.42,-1.11,.69,-.36,.39,0,-.12,.21],
 [.41,.28,.14,.26,.61,-.68,.51,-.49,.66],
 [.53,1.17,.1,-.63,.34,.7,-1.96,.55,-.46,0,.11,.16],
 [.87,1.13,0,-.78,.26,.52,-1.23,.23,-.22,0,.06,.24],
 [1.2,.13,.26,-.13,-.18,-1.06,-.9,.24,-.39])
move('Parry · counter',1.32,[[.26,0],[.69,1]],
 [.26,-.19,0,-.45,-.17,-1.96,-.82,.19,-.16,0,-.26],
 [.38,-.32,0,-.52,-.22,-2.06,-.89,.24,-.23,0,-.31,.22],
 [.52,-.22,0,.38,.06,-1.33,.34,-.18,.23,0,.15,.49],
 [.69,.28,0,-.59,.12,-.16,-1.68,.13,-.23,0,.06])
move('Meteor smash',2.04,[[1.21,4]],
 [.34,-.27,0,.23,.39,.78,.78,.29,-.25,0,0,.32],
 [.76,.08,1.18,-.17,-.28,-2.88,-2.88,-.63,.72,0,0,.14],
 [.94,.32,1.23,-.23,-.31,-3.03,-3.03,-.44,.65],
 [1.21,.78,0,.04,.79,-.94,-.94,-.35,.38,0,0,.14],
 [1.57,.64,0,.18,.44,-.19,-.19,-.27,.31,0,0,.18])
move('Twin palm burst',1.94,[[.99,0],[.99,1]],
 [.49,-.31,0,0,-.21,.32,.32,-.24,.24,0,0,.91],
 [.81,-.43,0,0,-.18,-.38,-.38,-.31,.31,0,0,.48],
 [.99,.39,0,0,.26,-1.81,-1.81,-.24,.24,0,0,.02],
 [1.4,-.18,.08,0,-.09,-1.51,-1.51,-.3,.36,0,0,.21])
move('Shadow evade',1.04,[],
 [.22,-.21,0,.5,.16,-1.24,-.53,-.26,.24,0,.31,.18],
 [.43,-.52,.11,-.37,-.47,-.37,-1.33,.33,-.35,-.34,-.32,.42],
 [.73,-.36,0,-.62,.29,-.47,-.81,.19,-.24,0,-.19,.38])
move('Flying side kick',1.76,[[.84,3]],
 [.33,-.42,0,.44,.29,.49,-1.26,.35,-.39,-.08,0,.15],
 [.65,.14,.87,.19,-.26,-1.31,.46,-.66,.39,-.53,-.17,.43],
 [.84,.87,.79,-.15,-.49,-.61,.51,.47,-1.65,-.46,-.35,.59],
 [1.34,.53,0,-.31,.3,-1.12,-.37,.24,-.28,0,.13,.22])
function sequence(name,ids){
 const frames=[guard],hits=[]
 let duration=0,heading=0
 for(const id of ids){
  const m=moves[id]
  for(const row of m.frames.slice(1)){
   const k=row.slice();k[0]+=duration;k[9]+=heading;frames.push(k)
  }
  for(const [s,i] of m.hits)hits.push([s+duration,i])
  duration+=m.duration;heading=frames.at(-1)[9]
 }
 moves.push({name,frames,hits,duration})
}
sequence('Rush combo',[0,1,2])
sequence('Counter combo',[8,5,9])
sequence('Final awakening',[4,0,1,2,3,9,7,6])
export function fighter(model,scene,camera){
 const get=n=>model.getObjectByName(n)
 const root=get('Root'),body=get('Torso'),head=get('Head')
 const limbs=['Arm_L','Arm_R','Leg_L','Leg_R'].map(get)
 const layer=new T.Group();scene.add(layer)
 const light=new T.PointLight(0xffffff,0,5);layer.add(light)
 const sparks=Array.from({length:2},()=>{
  const m=new T.MeshBasicMaterial({transparent:true,depthWrite:false,side:T.DoubleSide})
  const ring=new T.Mesh(new T.RingGeometry(.947,1,56),m)
  layer.add(ring)
  const g=new T.BufferGeometry(),pos=new T.BufferAttribute(new Float32Array(24*9),3)
  g.setAttribute('position',pos)
  const star=new T.Mesh(g,m);star.frustumCulled=false;layer.add(star)
  const strip=new T.BufferGeometry(),p=new T.BufferAttribute(new Float32Array(19*6),3)
  strip.setAttribute('position',p)
  const ix=[]
  for(let i=2;i<38;i+=2)ix.push(i-2,i-1,i,i-1,i+1,i)
  strip.setIndex(ix)
  const trail=new T.Mesh(strip,new T.MeshBasicMaterial({transparent:true,opacity:.42,side:T.DoubleSide,depthWrite:false}))
  trail.frustumCulled=false;layer.add(trail)
  return {ring,m,star,pos,trail,p}
 })
 function apply(keys,t){
  let i=1
  while(i<keys.length-1&&keys[i][0]<t)i++
  const a=keys[i-1],b=keys[i],f=T.MathUtils.smoothstep(t,a[0],b[0])
  const [,z,y,twist,pitch,l,r,lk,rk,yaw,roll,spread]=a.map((x,j)=>x+(b[j]-x)*f)
  root.position.set(0,y,z);root.rotation.y=yaw
  body.position.y=3;body.rotation.set(pitch,twist,roll,'YXZ')
  head.rotation.set(-pitch*.74,-twist*.72,-roll*.64)
  limbs[0].rotation.set(l,0,-spread,'ZXY');limbs[1].rotation.set(r,0,spread,'ZXY')
  limbs[2].rotation.set(lk,0,-.14);limbs[3].rotation.set(rk,0,.14)
  // Keep the lowest supporting boot corner on the ground.
  if(y<.25){
   const foot=a=>2-2*Math.cos(a)*Math.cos(.14)-.5*(Math.abs(Math.sin(a))+Math.abs(Math.cos(a)*Math.sin(.14)))
   root.position.y-=Math.min(foot(lk),foot(rk))*(1-y/.25)
  }
 }
 const tip=id=>limbs[id].localToWorld(new T.Vector3(0,-2,.12))
 function draw(move,t,color){
  light.intensity=0
  const active=move.hits.filter(([time])=>t>=time-.22&&t<time+.29).slice(-2)
  sparks.forEach(({ring,m,star,pos,trail,p},k)=>{
   ring.visible=star.visible=trail.visible=false
   if(!active[k])return
   const [time,id]=active[k],dt=t-time,ground=id===4
   if(!ground&&dt<.18){
    trail.visible=true;trail.material.color.set(color);trail.material.opacity=.5*(1-Math.max(0,dt)/.18)
    for(let j=0;j<=18;j++){
     apply(move.frames,Math.min(time,t)-.17*(1-j/18))
     const a=tip(id),b=limbs[id].localToWorld(new T.Vector3(0,-2+.46*j/18,.12))
     p.setXYZ(j*2,a.x,a.y,a.z);p.setXYZ(j*2+1,b.x,b.y,b.z)
    }
    p.needsUpdate=true
   }
   if(dt<0)return
   apply(move.frames,time)
   const center=ground?new T.Vector3(0,.04,1.5):tip(id)
   const u=dt/.29
   light.position.copy(center);light.color.set(color);light.intensity=12*(1-u)**3
   ring.visible=star.visible=true
   m.color.set(color).lerp(new T.Color(0xffffff),.77*(1-u));m.opacity=(1-u)**1.6
   ring.position.copy(center);star.position.copy(center)
   if(ground)ring.rotation.set(-Math.PI/2,0,0)
   else ring.quaternion.copy(camera.quaternion)
   star.quaternion.copy(ring.quaternion)
   ring.scale.setScalar((ground?4:1.31)*Math.sqrt(u+.018))
   for(let j=0;j<24;j++){
    const angle=j*2.4,r=(.37+.61*Math.abs(Math.sin(j*13.21)))*(ground?3.6:1.45)
    for(let n=0;n<3;n++){
     const d=r*(n===1?.61+.51*u:.04+u),a=angle+(n-1)*.079
     pos.setXYZ(j*3+n,Math.cos(a)*d,Math.sin(a)*d,0)
    }
   }
   pos.needsUpdate=true
  })
  apply(move.frames,t)
 }
 function dispose(){
  layer.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});scene.remove(layer)
  root.position.set(0,0,0);root.rotation.y=0
  body.rotation.set(0,0,0,'XYZ')
  limbs.forEach(o=>o.rotation.set(0,0,0,'XYZ'))
 }
 return {draw,dispose}
}
