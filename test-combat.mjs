// Run with node test-combat.mjs. Uses the studio's bundled Three module.
import * as T from './dist/three.module.min.js'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const source=readFileSync('dist/combat.js','utf8').replace("'three'",JSON.stringify(new URL('./dist/three.module.min.js',import.meta.url).href))
const loaded=source.replace("'./actions.js'",JSON.stringify(new URL('./dist/actions.js',import.meta.url).href))
const {moves,fighter}=await import('data:text/javascript;base64,'+Buffer.from(loaded).toString('base64'))
const scene=new T.Scene(),camera=new T.OrthographicCamera()
assert(moves.length>=100)
assert.equal(new Set(moves.map(m=>m.name)).size,moves.length)
assert.equal(new Set(moves.map(m=>JSON.stringify(m.frames))).size,moves.length)
for(const m of moves){
 assert(m.group && m.duration===m.frames.at(-1)[0],m.name)
 assert(m.frames.every(k=>k.length===13&&k.every(Number.isFinite)),m.name)
 for(const [t,id] of m.hits)assert([0,1,2,3,4].includes(id)&&m.frames.some(k=>k[0]===t),m.name)
 assert(Math.abs(Math.sin(m.frames.at(-1)[9]/2))<1e-6,m.name)
}
let samples=0
for(const file of JSON.parse(readFileSync('dist/references.json','utf8')).map(x=>x.model)){
 const buffer=readFileSync('dist/'+file+'.glb')
 const gltf=JSON.parse(buffer.subarray(20,20+buffer.readUInt32LE(12)))
 const objs=gltf.nodes.map(n=>{const o=new T.Group();o.name=n.name;o.position.fromArray(n.translation);return o})
 const pivots=['Root','Torso','Head','Arm_L','Arm_R','Leg_L','Leg_R']
 gltf.nodes.forEach((n,i)=>n.children?.forEach(j=>{if(pivots.includes(objs[j].name))objs[i].add(objs[j])}))
 const model=objs[0],f=fighter(model,scene,camera)
 for(const m of moves){
  for(let i=1;i<m.frames.length;i++)assert(m.frames[i][0]>m.frames[i-1][0])
  for(let i=0;i<=Math.ceil(60*m.duration);i++){
   f.draw(m,Math.min(i/60,m.duration),0x11aaff)
   model.updateMatrixWorld(true)
   const seam=model.getObjectByName('Torso').localToWorld(new T.Vector3(0,-1,0))
   const hips=model.getObjectByName('Root').localToWorld(new T.Vector3(0,2,0))
   assert(seam.distanceTo(hips)<.05,file+' '+m.name+' waist separated')
   for(const p of pivots)assert(model.getObjectByName(p).matrixWorld.elements.every(Number.isFinite))
   scene.traverse(o=>{if(o.visible&&o.geometry)assert(o.geometry.attributes.position.array.every(Number.isFinite))})
   samples++
  }
 }
 f.dispose()
 assert.equal(model.getObjectByName('Torso').position.y,3)
 assert.equal(scene.children.length,0);assert.equal(model.position.length(),0)
}
console.log(moves.length,'actions,',samples,'samples passed')
