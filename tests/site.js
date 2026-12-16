// Offline controller tests. The speech and canvas adapters do not produce media.
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const ids={},events={},spoken=[];
const buttons=[0,1,2].map(m=>({dataset:{m},setAttribute(){}}));
const canvas={beginPath(){},arc(){},stroke(){},fill(){},moveTo(){},lineTo(){},clearRect(){}};
const video={currentTime:0,paused:false,addEventListener(name,fn){events[name]=fn;},play(){return Promise.resolve();}};
let tick;
const ctx=vm.createContext({
 document:{getElementById(id){return ids[id]??={getContext:()=>canvas};},querySelectorAll:()=>buttons,querySelector:()=>video},
 setInterval(fn){tick=fn;return 1;},clearInterval(){tick=null;},
 window:{speechSynthesis:{getVoices:()=>[{localService:true,lang:'en-US'}],speak(u){spoken.push(u.text)},cancel(){},pause(){},resume(){},addEventListener(){}}},
 SpeechSynthesisUtterance:class {constructor(text){this.text=text}}
});
ctx.window.SpeechSynthesisUtterance=ctx.SpeechSynthesisUtterance;
for(const file of ["flow","viewer","narration"]) vm.runInContext(fs.readFileSync("docs/"+file+".js","utf8"),ctx);
for(const [m,b] of buttons.entries()){
 b.onclick();assert.equal(ids.total.textContent,[63,62,60][m]);
 for(let frame=1;frame<=180;frame++){
   ids.frame.oninput({target:{value:frame}});
   assert.equal(ids.counter.textContent, String(frame).padStart(3,'0')+" / 180");
 }
 ids.gap.onclick();for(let i=0;i<27;i++)tick();
 assert.equal(ids.play.textContent,"Play");
}
assert.equal(ids.narrate.disabled,false);
ids.narrate.onclick();
for(let i=0;i<144;i++){video.currentTime=i/4;events.timeupdate();}
assert.equal(new Set(spoken).size,4);assert.equal(spoken.length,4);
console.log("540 frame states, 3 replays, 4 speech events passed (mock only)");
