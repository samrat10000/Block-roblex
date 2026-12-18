import * as T from 'three'
import {expand} from './actions.js'
export const moves=[]
// Seconds, forward travel, lift, twist, lean, shoulder pitches, hip pitches,
// heading, bank and arm spread. Positive pitch takes the fist backwards.
const guard=[0,0,0,.24,.06,-.95,-.69,-.16,.16,0,0,.1]
function move(name,duration,hits,...keys){
 const frames=[guard,...keys,[duration,...guard.slice(1)]]
 for(const row of frames){row[9]??=0;row[10]??=0;row[11]??=.1;row[12]??=0}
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
 [.94,.32,1.23,-.23,-.31,-3.03,-3.03,.16,.65],
 [1.21,.78,0,.04,1.08,-1.19,-1.19,1.21,1.39,0,0,.12],
 [1.42,.78,0,.08,.93,-1.03,-1.03,1.07,1.29,0,0,.15],
 [1.71,.42,0,.18,.42,-.27,-.27,.16,.54,0,0,.18])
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
moves.forEach((m,i)=>m.group=i<10?'Originals':'Sequences')
expand(moves,move,sequence)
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
 // Monotone cubic curves retain velocity through consecutive keys.
 function sample(keys,t){
  let i=1
  while(i<keys.length-1&&keys[i][0]<t)i++
  const a=keys[i-1],b=keys[i],span=b[0]-a[0]
  const u=T.MathUtils.clamp((t-a[0])/span,0,1)
  function slope(j,k){
   if(j===0||j===keys.length-1)return 0
   const x=keys[j-1],y=keys[j],z=keys[j+1]
   const l=(y[k]-x[k])/(y[0]-x[0]),r=(z[k]-y[k])/(z[0]-y[0])
   return l*r<=0?0:2*l*r/(l+r)
  }
  return a.map((x,k)=>x+(b[k]-x)*u*u*(3-2*u)+span*u*(1-u)*((1-u)*slope(i-1,k)-u*slope(i,k)))
 }
 const scarf=get('Scarf')
 const bend=new T.Vector3()
 function apply(keys,t){
  const [,z,y,twist,pitch,l,r,lk,rk,yaw,roll,spread,x]=sample(keys,t)
  const prev=sample(keys,t-.068)
  const drive=twist-prev[3],lean=pitch-prev[4]
  // Plant alternating supports through short strikes. Release the plant in flight.
  const lock=(1-T.MathUtils.smoothstep(y,0,.15))*(1-T.MathUtils.smoothstep(Math.max(Math.abs(lk),Math.abs(rk)),.36,.76))
  const travel=T.MathUtils.clamp(z,-.47,.47)
  const left=T.MathUtils.lerp(lk,Math.asin((travel-.33)/2),lock)
  const right=T.MathUtils.lerp(rk,Math.asin((travel+.33)/2),lock)
  const stride=.14+.07*Math.min(1,Math.abs(pitch))
  limbs[2].rotation.set(left,0,-stride);limbs[3].rotation.set(right,0,stride)
  const foot=a=>2-2*Math.cos(a)*Math.cos(stride)-.5*(Math.abs(Math.sin(a))+Math.abs(Math.cos(a)*Math.sin(stride)))
  const offset=Math.min(foot(left),foot(right))
  root.position.set(x,y-offset*(1-T.MathUtils.smoothstep(y,0,.32)),z)
  root.rotation.y=yaw
  body.rotation.set(pitch,twist,roll,'YXZ')
  // The torso's local bottom remains seated between the leg pivots.
  bend.set(0,1,0).applyQuaternion(body.quaternion)
  body.position.copy(bend);body.position.y+=1.965
  head.rotation.set(-pitch*.6-.1*lean,-twist*.73+.13*drive,-roll*.64)
  limbs[0].rotation.set(l,0,-spread,'ZXY');limbs[1].rotation.set(r,0,spread,'ZXY')
  if(scarf){
   scarf.rotation.y=T.MathUtils.clamp(-drive*.19,-.22,.22)
   scarf.rotation.x=T.MathUtils.clamp(-lean*.35-.09*Math.abs(drive),-.27,.035)
  }
 }
 const fragments=new T.InstancedMesh(new T.OctahedronGeometry(1),new T.MeshStandardMaterial({color:0x555361,roughness:.83}),48)
 const mote=new T.Object3D()
 fragments.frustumCulled=false;layer.add(fragments)
 function rubble(move,t){
  const hit=move.hits.find(([time,id])=>id===4&&t>=time&&t<time+.83)
  fragments.visible=!!hit
  if(!hit)return
  const dt=t-hit[0]
  for(let i=0;i<48;i++){
   const a=i*2.39996,s=.5+.5*Math.sin(i*53.52)
   const r=.46+(.74+s*2.76)*(1-Math.exp(-dt*4))
   const vy=1.2+4.8*(.5+.5*Math.cos(18.19*i))
   const bounce=dt-2*vy/19.6
   const h=bounce<0?vy*dt-9.8*dt*dt:Math.max(0,.27*vy*bounce-9.8*bounce*bounce)
   const size=(.023+.107*s)*(1-T.MathUtils.smoothstep(dt,.47,.83))
   mote.position.set(r*Math.cos(a),size+h,2.37+r*Math.sin(a))
   mote.rotation.set(i+dt*8,a+dt*11,dt*i)
   mote.scale.set(size*1.45,size*.62,size);mote.updateMatrix()
   fragments.setMatrixAt(i,mote.matrix)
  }
  fragments.instanceMatrix.needsUpdate=true
 }
 const tip=id=>limbs[id].localToWorld(new T.Vector3(0,-2,.12))
 function draw(move,t,color){
  rubble(move,t)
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
   const center=ground?new T.Vector3(0,.04,2.37):tip(id)
   const u=dt/.29
   light.position.copy(center);light.color.set(color);light.intensity=12*(1-u)**3
   ring.visible=star.visible=true
   m.color.set(color).lerp(new T.Color(0xffffff),.77*(1-u));m.opacity=(1-u)**1.65*(ground?.54:.86)
   ring.position.copy(center);star.position.copy(center)
   if(ground)ring.rotation.set(-Math.PI/2,0,0)
   else ring.quaternion.copy(camera.quaternion)
   // Use the leading limb's approach as the axis of a spray in world space.
   // Keep the pressure wave on the floor for slams.
   ring.visible=ground
   ring.scale.setScalar(4*Math.sqrt(u+.018))
   const axis=new T.Vector3(0,1,0)
   if(!ground){
    apply(move.frames,time-.067)
    axis.subVectors(center,tip(id)).normalize()
   }
   const side=new T.Vector3().crossVectors(axis,Math.abs(axis.y)>.9?new T.Vector3(1,0,0):new T.Vector3(0,1,0)).normalize()
   const up=new T.Vector3().crossVectors(axis,side)
   const radial=new T.Vector3(),v=new T.Vector3(),point=new T.Vector3()
   for(let j=0;j<24;j++){
    const angle=j*2.4,s=.5+.5*Math.sin(j*13.21)
    radial.copy(side).multiplyScalar(Math.cos(angle)).addScaledVector(up,Math.sin(angle))
    v.copy(radial).multiplyScalar(ground?2+2*s:.36+1.28*s)
     .addScaledVector(axis,ground?.4+.7*Math.cos(j)**2:.22+1.7*Math.cos(j)**2)
    const d=1-Math.exp(-3.4*u),width=.012+.022*s
    for(let n=0;n<3;n++){
     const dist=n===1?d+.22*(1-u):d*.92
     point.copy(v).multiplyScalar(dist).addScaledVector(side,(n-1)*width*Math.sin(angle))
      .addScaledVector(up,-(n-1)*width*Math.cos(angle))
     point.y-=.52*u*u
     pos.setXYZ(j*3+n,point.x,point.y,point.z)
    }
   }
   pos.needsUpdate=true
  })
  apply(move.frames,t)
 }
 function dispose(){
  layer.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});scene.remove(layer)
  root.position.set(0,0,0);root.rotation.y=0
  fragments.dispose()
  if(scarf)scarf.rotation.set(0,0,0)
  head.rotation.set(0,0,0)
  body.position.set(0,3,0)
  body.rotation.set(0,0,0,'XYZ')
  limbs.forEach(o=>o.rotation.set(0,0,0,'XYZ'))
 }
 return {draw,dispose}
}
