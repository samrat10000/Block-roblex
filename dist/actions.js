// See ACTIONS.md. Add a pose here or choreograph new beats below.
export function expand(moves,move,sequence){
 const poses={
 // forward, lift, twist, lean, arms L/R, legs L/R, heading, bank, spread, lateral
 coil:[-.23,0,-.56,.25,.36,-1.23,-.14,.23,0,-.14,.29],
 tuck:[-.14,0,.34,.38,-1.35,-1.29,-.22,.24,0,.03,.05],
 cover:[-.19,0,-.08,.11,-2.15,-2.09,-.2,.18,0,0,.04],
 catch:[-.28,0,.32,-.13,-2.42,-.89,-.12,.26,0,-.25,.31],
 slip:[-.14,0,.48,.23,-.96,-1.17,-.21,.23,0,-.42,.09,-.24],
 lean:[-.38,0,-.23,-.41,-1.16,-.71,-.1,.27,0,.17,.21],
 load:[-.32,0,.28,.48,.72,.67,.28,-.32,0,0,.43],
 jab:[.19,0,.5,.09,-1.67,-.95,-.2,.25,0,-.06,.06],
 cross:[.45,0,.79,.24,-1.86,.05,-.21,.32,0,-.14,.08],
 hook:[.28,0,.98,.13,-1.43,-1.02,-.18,.28,.47,-.24,.52],
 body:[.4,0,.54,.52,-1.54,-1.11,-.25,.24,0,-.25,.08],
 rise:[.35,.18,.73,-.14,-2.39,-.44,-.46,.39,.15,-.23,.19],
 hammer:[.43,0,.43,.61,-1.66,.38,-.27,.32,0,-.23,.33],
 spear:[1.02,.39,.47,.53,-2.01,.86,-.43,.84,.12,-.19,.22],
 wind:[-.34,0,-.85,.08,.49,-.66,.22,-.28,-.61,.09,.77],
 wing:[.04,.33,-.16,.19,-.17,.24,.45,-.56,1.57,.13,1.29],
 back:[.24,.57,.37,.28,-.71,.37,.49,-.84,3.14,.21,.82],
 turn:[.41,.51,.49,.13,.14,-.21,.42,-1.12,4.71,-.13,.93],
 lash:[.58,.33,.52,-.24,-.85,.26,.27,-1.75,6.05,-.26,.65],
 land:[.41,0,.14,.37,-.31,-1.13,.29,-.26,0,.14,.32],
 chamber:[.05,0,-.38,.11,-1.25,-.62,-.84,.09,0,-.12,.22],
 low:[.28,0,-.54,.12,.16,-1.14,-1.07,.1,-.48,-.22,.6],
 push:[.31,0,-.21,-.19,-.38,-1.21,-1.51,.03,0,-.04,.28],
 high:[.34,0,-.37,-.42,.34,-.82,-2.14,.08,-.18,-.26,.51],
 arc:[.53,.31,-.61,-.27,.34,-1.2,-1.71,.39,-.89,-.47,.79],
 heel:[.54,.4,.17,.34,-.87,.32,1.69,-.13,3.13,.2,.67],
 hop:[.12,.63,.28,.18,-1.33,.26,-.83,.74,0,.07,.52],
 apex:[.34,1.21,-.23,-.18,-2.81,-2.65,-.69,.71,0,.09,.42],
 dive:[.82,.71,.39,.78,-2.39,.78,.31,.88,0,-.29,.43],
 split:[.57,.96,.23,-.42,-.44,.54,-1.84,1.31,-.28,-.38,.81],
 double:[.71,.89,0,-.62,.46,.46,-1.65,-1.65,0,0,.72],
 retreat:[-.82,.27,.19,-.13,-1.21,-.54,.69,-.58,0,0,.19],
 dash:[.18,.26,.47,.45,.46,-1.26,.75,-.63,0,-.28,.49,-.92],
 skid:[.39,0,-.44,.23,-1.2,.46,-.34,.28,0,.35,.58,-1.14],
 flinch:[-.23,0,-.58,-.3,-.21,-.93,-.24,.33,0,.35,.53],
 reel:[-.68,.34,.32,-.47,-.27,-.43,-.64,.39,0,-.38,1.01],
 fold:[-.29,0,.25,.74,-.57,-.37,-.34,.33,0,.26,.14],
 calm:[0,0,0,-.06,.04,.04,-.13,.13,0,0,.18],
 summon:[-.08,0,-.27,-.16,-2.97,-.32,-.19,.18,0,.12,.19],
 float:[0,.84,.04,-.14,-.07,-.18,.25,-.28,0,0,1.28],
 charge:[-.35,0,0,.35,-.37,-.37,-.26,.27,0,0,.67],
 nova:[.04,.51,0,-.38,.36,.36,.29,.34,0,0,1.03],
 blast:[.4,0,0,.25,-1.84,-1.84,-.19,.23,0,0,.03],
 slam:[.78,0,.04,1.08,-1.19,-1.19,1.21,1.39,0,0,.12],
 brace:[.69,0,.07,.89,-1.01,-1.04,1.01,1.13,0,0,.15]
 }
 const channels='zytplrabqwsx'
 function clip(group,name,score){
  let time=0,heading=0
  const hits=[],keys=[]
  const beats=score.trim().split(/\s+/)
  if(!/^\d+:end$/.test(beats.at(-1)))throw Error(name+' needs a timed end')
  for(const [index,beat] of beats.entries()){
   if(!/^[1-9]\d*:[-]?[a-zA-Z]+(!([0-4]|01|23))?(:[a-z]-?(\d+\.?\d*|\.\d+))*$/.test(beat))throw Error(name+' invalid beat '+beat)
   const [step,token,...mods]=beat.split(':')
   time=Math.round((time+Number(step)/100)*1000)/1000
   if(token==='end'){if(index!==beats.length-1)throw Error(name);break}
   const [label,hit]=token.split('!')
   const mirror=label.startsWith('-')
   const p=[...poses[mirror?label.slice(1):label]]
   p[11]??=0
   if(mirror){
    ;[p[4],p[5]]=[p[5],p[4]]
    ;[p[6],p[7]]=[p[7],p[6]]
    for(const i of [2,8,9,11])p[i]*=-1
   }
   for(const mod of mods){
    const i=channels.indexOf(mod[0])
    if(i<0||!Number.isFinite(+mod.slice(1)))throw Error(beat)
    p[i]=+mod.slice(1)
   }
   p[8]+=heading
   if(Math.abs(p[8]-heading)>5.8)heading+=Math.sign(p[8]-heading)*2*Math.PI
   keys.push([time,...p])
   for(const id of hit||'')hits.push([time,+id])
  }
  move(name,time,hits,...keys)
  const m=moves.at(-1)
  m.group=group;m.frames.at(-1)[9]=heading
 }
 let group
 const add=(name,score)=>clip(group,name,score)
 group='Boxing'
 add('Flicker jab','12:coil:t-.21 8:jab!0 16:catch 26:end')
 add('Liver shot','23:slip 12:body!0 19:tuck 32:end')
 add('Check hook','17:lean 15:hook!0:z-.05 24:-skid:x.45 35:end')
 add('Overhand crush','26:-coil 17:-summon:p.27 14:-hammer!1 27:fold 38:end')
 add('Gazelle punch','24:load 13:hop 12:hook!0:y.53:z.73 29:land 35:end')
 add('Corkscrew cross','26:wind 16:cross!0:q.42 18:-slip 34:end')
 add('Shovel hook','19:-slip 13:-body!1 22:-rise!1 26:-land 26:end')
 add('Double tap','12:jab!0 14:coil:l-.68 11:jab!0:z.44 23:cover 23:end')
 add('Pendulum rush','20:retreat 18:coil 12:jab!0 21:-cross!1 22:hook!0 37:end')
 add('Dempsey weave','23:slip 19:fold 18:-slip 13:-hook!1 23:slip 12:hook!0 36:end')
 group='Kicks'
 add('Low reaper','21:chamber 13:low!2 23:land 32:end')
 add('Stop kick','15:lean 13:-push!3:z-.15 22:-chamber 26:end')
 add('Temple snap','25:-chamber 12:-high!3 19:-chamber 31:end')
 add('Crescent cut','21:coil 16:high:q.49 14:arc!2 19:low:q-1.1 39:end')
 add('Double piston','18:chamber 11:push!2 19:chamber 11:high!2 25:land 29:end')
 add('Switch kick','19:chamber 15:hop 14:-arc!3 25:-land 34:end')
 add('Reverse heel','24:wind 19:wing 16:heel!2 21:turn 20:land:q6.25 31:end')
 add('Scissor kick','22:load 22:hop 15:split!2 23:-split!3:y.67 28:-land 35:end')
 add('Sweep to sky','25:-chamber 13:-low!3 23:coil 21:high!2 35:land 29:end')
 add('Whip roundhouse','27:-wind 13:chamber:q.53 16:arc!2:w-.66 25:skid:x-.4 31:end')
 group='Aerial'
 add('Comet fist','31:load 23:hop 19:apex 18:dive!0 22:land:z.91 41:end')
 add('Dropkick','28:retreat 19:load 24:hop 15:double!23 27:chamber 38:end')
 add('Sky splitter','29:chamber 23:hop 14:high!2:y1.19 25:split:y.63 27:land 32:end')
 add('Tornado heel','27:wind 22:wing 15:back 16:turn 13:lash!3 29:land 34:end')
 add('Orbit breaker','25:-wind 18:-wing 17:-heel!3 19:-turn 14:-lash!2 29:-land 33:end')
 add('Flying hammer','27:load 31:apex 16:apex:y1.3 17:hammer!0:y.42 19:land 38:end')
 add('Falcon dive','27:coil 21:hop 26:float:y1.3 13:-dive!1 21:-land 39:end')
 add('Skywalk','23:load 22:hop 17:-hop:y1.02:z.47 18:hop:y1.33:z.71 12:spear!0:y.89 23:land 38:end')
 add('Twin comet','23:tuck 19:rise!0:y.55 23:-rise!1:y1.09 18:apex 24:blast!01:y.52 27:land 38:end')
 add('Hurricane drop','32:wind 21:wing 17:back:y1.1 16:turn:y1.21 16:apex:q6.24 23:slam!4 24:brace 33:land 36:end')
 group='Footwork'
 add('Outside slip','17:slip 16:slip:p.34 25:end')
 add('Shuffle in','14:hop:y.14 15:land:z.69 15:cover:z.53 33:end')
 add('Ghost retreat','12:cover 17:retreat 21:lean:z-.91 22:tuck 24:end')
 add('Sidewinder','18:coil 14:dash 17:skid 27:slip 24:end')
 add('Mirror feint','12:-jab:z-.1 17:slip 11:chamber 18:lean 29:end')
 add('V step','17:dash:z-.42 19:skid:z-.71 21:-dash:z-.27 18:-skid:z.36 37:end')
 add('Pivot escape','16:cover 21:-wing:y.12 18:-back:y.15 19:-turn:y.13 20:-skid:q-6.24 36:end')
 add('Phantom pass','21:load 13:dash:z.63 17:skid:z1.18 28:catch:x-.7 36:end')
 add('Stutter step','13:hop:y.11 12:land 14:-hop:y.13 13:-land 21:retreat 32:end')
 add('Vanishing line','23:calm 13:-dash:x1.31 14:-skid:x1.46 27:retreat 19:dash 23:skid 39:end')
 group='Counters'
 add('Catch and fire','17:catch 14:-cross!1 23:cover 25:end')
 add('Shoulder roll','16:flinch 16:slip 14:rise!0 24:land 27:end')
 add('Duck under','14:cover 18:fold 18:-slip 12:-body!1 34:end')
 add('Pull counter','19:lean 11:coil 12:cross!0 24:catch 23:end')
 add('Intercept','16:-catch 12:push!2 18:chamber 16:-jab!1 29:end')
 add('Guard break','22:cover 12:flinch 25:reel 24:fold 37:tuck 33:end')
 add('Stagger recovery','13:-flinch 21:-reel 22:-skid:z-.54 36:fold 42:cover 31:end')
 add('Reversal','16:flinch 23:fold 14:-coil 11:-rise!1 24:arc!2 27:land 32:end')
 add('Blindside','14:slip 14:dash 15:hook!0:x-1 24:skid 18:-cross!1:x-.49 34:end')
 add('Iron gate','23:cover 12:tuck:z-.42 21:cover 14:blast!01 23:lean 29:end')
 group='Powers'
 add('Gravity well','42:calm 47:summon 46:float 23:charge 14:blast!01 27:lean 39:end')
 add('Rage ignition','38:fold 24:charge 14:tuck 19:nova 47:nova:y.76:s1.28 31:land 41:end')
 add('Solar lance','29:-summon 31:wind 19:hop 13:spear!0 26:land:z.93 39:end')
 add('Thunderclap','34:calm 33:float 19:blast!01:y.63 21:reel 25:land 39:end')
 add('Zero gravity','35:charge 48:float 39:float:y1.31:w.24 31:-summon:y1.15 37:nova 29:land 41:end')
 add('Starfall','29:summon 34:float:y1.17 32:apex 22:slam!4 32:brace 38:land 41:end')
 add('Pulse barrage','25:charge 14:jab!0 19:-jab!1 19:cross!0 22:-cross!1 27:charge 14:blast!01 34:end')
 add('Rift strike','24:calm 17:dash 12:spear!0:x-.83 29:-dash 13:-spear!1:x.87 27:-skid 39:end')
 add('Eclipse spiral','37:charge 31:wing 21:back:y1 19:turn:y1.21 18:nova:q6.24:y1.12 19:blast!01:y.57 29:land 43:end')
 add('World ender','36:fold 26:charge 22:nova 37:float:y1.24 22:apex 19:slam!4 31:brace 29:tuck 15:blast!01 41:end')
 // Name references survive reordering. Retain the original 13 positions.
 function chain(name,...parts){
  const ids=parts.map(part=>moves.findIndex(m=>m.name===part))
  if(ids.includes(-1))throw Error(name)
  sequence(name,ids)
  moves.at(-1).group='Sequences'
 }
 chain('Fast hands','Flicker jab','Double tap','Corkscrew cross')
 chain('Pocket fight','Outside slip','Liver shot','Shovel hook')
 chain('Southpaw trap','Mirror feint','Check hook','Temple snap')
 chain('Body snatcher','Duck under','Liver shot','Gazelle punch')
 chain('Eight count','Guard break','Stagger recovery','Reversal')
 chain('Pressure test','Shuffle in','Pendulum rush','Whip roundhouse')
 chain('Cut the angle','V step','Blindside','Reverse heel')
 chain('No opening','Iron gate','Shoulder roll','Pull counter')
 chain('Steel rhythm','Stutter step','Double piston','Switch kick')
 chain('Undertow','Low reaper','Sweep to sky','Dropkick')
 chain('Crosswind','Sidewinder','Scissor kick','Tornado heel')
 chain('Spin cycle','Reverse heel','Orbit breaker','Hurricane drop')
 chain('Midnight run','Phantom pass','Skywalk','Falcon dive')
 chain('Freefall','Zero gravity','Sky splitter','Starfall')
 chain('Air raid','Gazelle punch','Twin comet','Flying hammer')
 chain('Chain lightning','Rift strike','Pulse barrage','Thunderclap')
 chain('Event horizon','Gravity well','Eclipse spiral','World ender')
 chain('Second wind','Stagger recovery','Rage ignition','Solar lance')
 chain('Perfect read','Catch and fire','Intercept','Pivot escape','Blindside')
 chain('Street king','Dempsey weave','Crescent cut','Overhand crush','Comet fist')
 chain('Nightfall','Vanishing line','Ghost retreat','Rift strike','Starfall')
 chain('Aftershock','Hurricane drop','Rage ignition','Pulse barrage','World ender')
 chain('Break the guard','Double tap','Stop kick','Shovel hook','Temple snap','Flying hammer')
 chain('Storm chaser','Skywalk','Thunderclap','Orbit breaker','Sky splitter','Starfall')
 chain('Last stand','Guard break','Reversal','Iron gate','Rage ignition','Twin comet')
 chain('Supernova','Zero gravity','Solar lance','Gravity well','Eclipse spiral','Thunderclap','World ender')
 chain('Veil unleashed','Ghost retreat','Rage ignition','Rift strike','Skywalk','Orbit breaker','Pulse barrage','Hurricane drop')
}
