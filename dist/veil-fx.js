import * as T from 'three'
const pi=Math.PI, tau=pi*2, V=(...p)=>new T.Vector3(...p)
export function awaken(scene,model,mode){
 const group=new T.Group(), root=model.getObjectByName('Root')
 const sockets=['Palm_L','Palm_R','Heart','Brow'].map(n=>model.getObjectByName(n))
 scene.add(group)
 const hue=[0,0x9862ff,0x6bd6ff,0xffcf75,0xb2ebff,0xff6553][mode]
 const glow=new T.MeshBasicMaterial({color:hue}), core=new T.MeshBasicMaterial({color:0xffffff})
 const steel=new T.MeshStandardMaterial({color:0x444155,metalness:.5,roughness:.27,emissive:hue,emissiveIntensity:.24})
 function add(parent,g,m){const o=new T.Mesh(g,m);parent.add(o);return o}
 function circle(parent,r,w,m){return add(parent,new T.TorusGeometry(r,w,6,96),m)}
 function seal(r){
  const g=new T.Group();group.add(g)
  for(let k of [1,.96,.78])circle(g,k*r,.009,glow)
  for(let j=0;j<48;j++){
   const a=tau*j/48
   const tick=add(g,new T.BoxGeometry(.016,(j%4?.052:.159)*r,.013),j%4?glow:core)
   tick.position.set(-.868*r*Math.sin(a),.868*r*Math.cos(a),0);tick.rotation.z=a
   if(!(j%6)){
    let gem=add(g,new T.OctahedronGeometry(.058*r),steel)
    gem.position.copy(tick.position);gem.scale.y=1.8;gem.rotation.z=a
   }
  }
  for(let j of [0,1]){
   const line=new T.Line(new T.BufferGeometry().setFromPoints(Array.from({length:5},(_,k)=>V(.78*r*Math.cos(k*pi/2),.78*r*Math.sin(k*pi/2),0))),new T.LineBasicMaterial({color:hue,opacity:.65,transparent:true}))
   line.rotation.z=pi/4*j;g.add(line)
  }
  return g
 }
 const point=new T.PointLight(hue,6,6);group.add(point)
 const dust=Array.from({length:95},()=>add(group,new T.OctahedronGeometry(.015),glow))
 const animations=[]
 if(mode===1||mode===5){
  const iris=seal(2.34);iris.position.set(0,3.84,-1.24)
  const disc=add(iris,new T.CircleGeometry(1.646,96),new T.MeshBasicMaterial({color:0x100d20,side:T.DoubleSide}))
  disc.position.z=-.05
  circle(iris,1.63,.025,core)
  animations.push(t=>{iris.rotation.z=t*.17})
 }
 if(mode===2||mode===5){
  for(let j=0;j<7;j++){
   let gem=add(group,new T.OctahedronGeometry(.24),steel);gem.scale.set(.56,2.07,.49)
   gem.add(new T.LineSegments(new T.EdgesGeometry(gem.geometry),new T.LineBasicMaterial({color:hue})))
   animations.push(t=>{const a=t*.65+tau*j/7;gem.position.set(2.59*Math.cos(a),2.38+.66*Math.sin(a*2+t),1.57*Math.sin(a));gem.rotation.set(.16,t,-.25*Math.cos(a))})
  }
 }
 if(mode===3||mode===5){
  for(let j=0;j<2;j++){
   const sigil=seal(.78)
   animations.push((t,P)=>{sigil.position.copy(P[j]);sigil.position.z+=.19;sigil.rotation.z=t*(j?-1:1)})
   let chain=Array.from({length:28},()=>circle(group,.076,.017,steel))
   animations.push((t,P)=>chain.forEach((o,i)=>{
    const f=i/27,s=j?1:-1
    o.position.copy(P[j]).add(V(s*(.98*Math.sin(f*pi)+.15*f),2.87*f,.35*Math.sin(t*2+f*5)*f))
    o.rotation.set(0,i%2?1.2:.2,-s*.91*Math.cos(f*pi));o.scale.y=1.36
   }))
  }
 }
 if(mode===4||mode===5){
  for(let j=0;j<8;j++){
   const line=new T.Line(new T.BufferGeometry().setFromPoints(Array.from({length:40},()=>V())),new T.LineBasicMaterial({color:j%2?hue:0xffffff}))
   line.frustumCulled=false;group.add(line)
   animations.push((t,P)=>{
    const a=line.geometry.attributes.position,p=P[j%2],s=j%2?1:-1
    for(let i=0;i<40;i++){
     let f=i/39,n=Math.floor(7*t)*9+j*7
     a.setXYZ(i,p.x+s*(.87*Math.sin(pi*f)+.073*Math.sin(i*17+n)*f),p.y+f*(3.1+.64*Math.sin(n))+.059*Math.sin(i*47)*f,p.z+.49*Math.sin(n+i*.13)*f)
    }
    a.needsUpdate=true
   })
  }
 }
 const ground=seal(2.12);ground.rotation.x=-pi/2;ground.position.y=.025
 return {
  update(t){
   root.position.y=.29+.1*Math.sin(t*2)
   const P=sockets.map(o=>o.getWorldPosition(V()))
   point.position.copy(P[2]).add(V(.32*Math.sin(t),-.34,1));point.intensity=4+Math.sin(t*4)
   ground.rotation.z=.13*t
   dust.forEach((o,i)=>{let a=i*2.4+t*.28,r=1.68+.92*Math.sin(i*7),y=(i*.62+t*.64)%6;o.position.set(r*Math.sin(a),y,r*Math.cos(a));o.scale.setScalar(.2+Math.sin(pi*y/6)**2*1.5)})
   for(const fn of animations)fn(t,P)
  },
  dispose(){root.position.y=0;scene.remove(group);group.traverse(o=>{o.geometry?.dispose();o.material?.dispose()})}
 }
}
