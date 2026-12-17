import {awaken} from './veil-fx.js'
let fx
import * as T from 'three'
import {OrbitControls} from './OrbitControls.js'
import {GLTFLoader} from './GLTFLoader.js'
const $=s=>document.querySelector(s),canvas=$('canvas')
const scene=new T.Scene(),cam=new T.OrthographicCamera(-4,4,4,-4,.01,80)
const gl=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
gl.setPixelRatio(Math.min(devicePixelRatio,2))
const controls=new OrbitControls(cam,canvas)
controls.enablePan=false;controls.minZoom=.66;controls.maxZoom=4
scene.add(new T.HemisphereLight(0xfffdff,0xbcbed0,1.49))
function light(x,y,z,c,p){let l=new T.DirectionalLight(c,p);l.position.set(x,y,z);scene.add(l)}
light(-4,6,5,0xfff8ed,2.25);light(3,4,-5,0xe3efff,3.3)
const shadowCanvas=document.createElement('canvas');shadowCanvas.width=shadowCanvas.height=256
const ctx=shadowCanvas.getContext('2d'),gradient=ctx.createRadialGradient(128,128,0,128,128,128)
gradient.addColorStop(0,'#1014218a');gradient.addColorStop(.44,'#151d2b34');gradient.addColorStop(1,'#1f324500')
ctx.fillStyle=gradient;ctx.fillRect(0,0,256,256)
const shadow=new T.Mesh(new T.PlaneGeometry(7,4),new T.MeshBasicMaterial({map:new T.CanvasTexture(shadowCanvas),transparent:true,depthWrite:false}))
shadow.rotation.x=-Math.PI/2;shadow.position.y=-.03;scene.add(shadow)
const names=['Frost','Rio','Ash','Vale','Rune','Nico','Jett','Orbit','Hollow','Veil'],desc=['Snowboarder','Faded denim','Crimson puffer','Antler knit','Dusk mantle','Night shift','Shearling','Rose circuit','Antler mask','Chain bearer']
let index=9,white=false,walking=false,hidden=false,solo=false,model,board,view=0,serial=0,dirty=true
function active(selector,i){document.querySelectorAll(selector+' button').forEach((b,k)=>{b.classList.toggle('active',i===k);b.setAttribute('aria-pressed',i===k)})}
function resize(){
 const w=canvas.clientWidth,h=canvas.clientHeight,a=w/h
 gl.setSize(w,h,false)
 const size=Math.max(fx?9.14:index===8?8.48:index===3?7.94:7.33,(fx?8.38:5.96)/a)*(innerWidth>620&&innerWidth<=980?1.21:1)
 cam.top=size/2;cam.bottom=-cam.top;cam.right=size*a/2;cam.left=-cam.right;cam.updateProjectionMatrix();dirty=true
}
new ResizeObserver(resize).observe(canvas)
function frame(i){
 view=i;controls.autoRotate=i===4;active('.rotate',i)
 let angle=[index===9?.36:-.37,0,Math.PI,-.27,-.37][i]
 const center=solo?new T.Vector3(0,2.9,0):new T.Vector3(index||!white?0:.18,i===3?4.59:fx?3.47:index===8?3.37:3.01,0)
 controls.target.copy(center);cam.position.copy(center).add(new T.Vector3(14*Math.sin(angle),i===3?.78:2.24,14*Math.cos(angle)))
 cam.zoom=i===3?2.13:solo?1.4:1;cam.updateProjectionMatrix();controls.update();dirty=true
}
function gear(){
 if(!model)return
 shadow.visible=!solo
 for(const child of model.getObjectByName('Root').children)child.visible=child===board?!hidden:!solo
 if(board){
  if(solo){board.position.set(0,2.9,0);board.rotation.set(0,0,0)}
  else pose(0)
 }
 $('#board').textContent=hidden?'Show board':'Hide board'
 $('#focus').textContent=solo?'View rider':'View deck'
 $('#walk').disabled=$('.tools select').disabled=solo
 dirty=true
}
function pose(t){
 if(!model)return
 const mode=walking?1:$('.tools select').selectedIndex
 const cycle=walking?Math.sin(t*4.7):.77
 const torso=model.getObjectByName('Torso')
 torso.position.y=3+(walking?.067*Math.abs(cycle):0)
 torso.rotation.y=mode===1?.11*cycle:0
 model.getObjectByName('Head').rotation.set(mode===0?.05:0,mode===0?(index===9?-.09:.22):mode===1?-.1*cycle:0,mode===2?-.06:0)
 for(let side of [-1,1]){
  let tag=side<0?'L':'R'
  model.getObjectByName('Arm_'+tag).rotation.set(mode===1?(board&&white&&!hidden&&side>0?-.095*cycle:.49*cycle*side):mode===2&&side<0?-2.36:0,0,mode===3?0:side*(mode===2&&side<0?.32:fx?.29:.067))
  model.getObjectByName('Leg_'+tag).rotation.set(mode===1?-.42*cycle*side:0,0,mode===0?.062*side:0)
 }
 if(board&&!solo){
  if(white){
   const hand=model.getObjectByName('Arm_R')
   board.position.copy(hand.localToWorld(new T.Vector3(.205,-1.65,.57)))
   board.position.y=Math.max(2.26,board.position.y)
   board.rotation.set(0,torso.rotation.y,-.145,'YXZ')
  }else{
   board.position.copy(torso.localToWorld(new T.Vector3(-.26,.89,-.88)))
   board.rotation.set(0,Math.PI+torso.rotation.y,-.69,'YXZ')
  }
 }
 dirty=true
}
function stop(){walking=false;$('#walk').textContent='Play walk';pose(0)}
async function load(){
 fx?.dispose();fx=null;scene.background=null;$('#power').selectedIndex=0;$('#replay').hidden=$('#power').hidden=true;document.body.classList.remove('awake')
 const rev=++serial,name=names[index],file=name+(index?'':white?'-White':'-Black')+'.glb'
 $('#status').hidden=false;$('#download').href=file;$('#download').download=file
 $('h1').textContent=name;$('#id').textContent='B'+String(index+1).padStart(2,'0')+'   /   '+desc[index]
 $('aside p').textContent=index?['','Varsity cap · Washed jeans','Hooded down · Chrome links','Knit cuff · Twin antlers','Brass plume · Draped cloak','Black tie · Gold watch','Fleece collar · Satchel','Ceramic halo · Powered cuffs','Bone mask · Woven wraps','Pearl fringe / Silver chains'][index]:white?'Ivory hood · Ink deck':'Trapper hat · Carbon deck'
 active('nav',index);active('.modes',+white)
 $('.modes').hidden=$('#board').hidden=$('#focus').hidden=!!index
 try{
 let next=(await new GLTFLoader().loadAsync(file)).scene
 if(rev!==serial)return
 if(model){scene.remove(model);model.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.map?.dispose();o.material.dispose()}})}
 $('#power').selectedIndex=0;$('#power').hidden=index!==9;model=next;scene.add(model);board=model.getObjectByName('Snowboard')
 model.traverse(o=>{
  if(o.material?.map)o.material.map.anisotropy=4
  if(o.material?.name==='Mercury')o.material.onBeforeCompile=shader=>{
   shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
    float band=reflect(vec3(0.,0.,-1.),normal).x;
    float streak=exp(-pow(abs(band-.52)*8.,2.))+.32*exp(-pow(abs(band+.38)*19.,2.));
    outgoingLight+=vec3(.57,.63,.68)*streak;
    #include <opaque_fragment>`)
  }
 })
 hidden=solo=false;resize();gear();pose(0);frame(0);$('#status').hidden=true
 }catch(e){$('#status').textContent='Model unavailable. Reload to retry.';console.error(e)}
}
names.forEach((n,i)=>{const b=document.createElement('button');b.textContent=n;b.onclick=()=>{index=i;load()};$('nav').append(b)})
document.querySelectorAll('.modes button').forEach((b,i)=>b.onclick=()=>{white=!!i;load()})
document.querySelectorAll('.rotate button').forEach((b,i)=>b.onclick=()=>frame(i))
$('#board').onclick=()=>{if(solo){solo=false;frame(0)}hidden=!hidden;gear()}
$('#focus').onclick=()=>{solo=!solo;hidden=false;stop();gear();frame(0)}
$('.tools select').onchange=stop
$('#walk').onclick=()=>{if(walking)stop();else{walking=true;$('#walk').textContent='Stop walk'}}
$('#notes').onclick=()=>$('dialog').showModal();$('#close').onclick=()=>$('dialog').close()
controls.addEventListener('change',()=>dirty=true)
controls.addEventListener('start',()=>{controls.autoRotate=false;active('.rotate',-1)})
resize();frame(0);load()
gl.setAnimationLoop(t=>{if(walking)pose(t/1000);if(fx){fx.update(t/1000,!walking&&!$(".tools select").selectedIndex);dirty=true}if(controls.autoRotate)controls.update();if(dirty){gl.render(scene,cam);dirty=false}})


const gallery=$('#gallery')
$('#dismiss').onclick=()=>gallery.close()
$('#refs').onclick=async()=>{
 gallery.showModal()
 const grid=gallery.querySelector('section')
 if(grid.children.length)return
 const entries=await (await fetch('./references.json')).json()
 for(const ref of entries){
  const card=document.createElement('article')
  const link=document.createElement('a')
  link.href=ref.file
  link.target='_blank'
  link.rel='noopener'
  const image=new Image()
  image.alt=ref.model+' original reference'
  image.src=ref.file
  link.append(image)
  const title=document.createElement('h3')
  title.textContent=ref.model.replace('-',' / ')
  const notes=document.createElement('p')
  notes.textContent=ref.shape+'. '+ref.detail+'.'
  const button=document.createElement('button')
  button.textContent='View model'
  button.onclick=()=>{
   index=names.indexOf(ref.model.split('-')[0])
   white=ref.model.endsWith('-White')
   gallery.close()
   stop()
   load()
  }
  card.append(link,title,notes,button)
  grid.append(card)
 }
}

$('#power').onchange=()=>{
 fx?.dispose();fx=null;scene.background=null
 const mode=$('#power').selectedIndex
 if(mode&&index===9&&model&&!$('#power').hidden){scene.background=new T.Color(0x0b0e1c);fx=awaken(scene,model,mode,cam)}
 $('#replay').hidden=!fx
 document.body.classList.toggle('awake',!!fx)
 pose(0);resize();frame(0)
}

$('#replay').onclick=()=>$('#power').onchange()
