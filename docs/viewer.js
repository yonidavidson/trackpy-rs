"use strict";
const el = id => document.getElementById(id);
const ctx = el("plot").getContext("2d");
const {rows,colors,counts} = FLOW;
let mode=0, t=85, timer=null;
function circle(x,y,r,color,fill=false){
  ctx.beginPath(); ctx.arc(x,y,r,0,2*Math.PI);
  if(fill){ctx.fillStyle=color;ctx.fill();}
  else{ctx.strokeStyle=color;ctx.stroke();}
}
function draw(){
  const k=3+mode;
  ctx.clearRect(0,0,1100,1100);
  ctx.lineWidth=2;
  for(const r of [140,280,420,510])circle(550,550,r,"#1d3647");
  const last=new Map();
  let focus;
  for(let j=Math.max(0,t-36);j<=t;j++){
    ctx.globalAlpha=(37+j-t)/37;
    for(const p of rows[j]){
      const x=550+(p[0]-.5)*1080,y=550+(p[1]-.5)*1080,id=p[k];
      const color=colors[id%colors.length];
      if(last.has(id)){
        ctx.beginPath();ctx.moveTo(...last.get(id));ctx.lineTo(x,y);
        ctx.lineWidth=4;ctx.strokeStyle=color;ctx.stroke();
      }
      last.set(id,[x,y]);
      if(j===t)circle(x,y,8,color,true);
      if(p[2]===43)focus={x,y,id,j};
    }
  }
  ctx.globalAlpha=1;
  circle(focus.x,focus.y,28,"#ffbb75");
  el("focus").textContent=focus.j===t?"Focus · ID "+focus.id:"Missing · last position";
  el("counter").textContent=String(t+1).padStart(3,"0")+" / 180";
  el("frame").value=t+1;
  el("total").textContent=counts[mode];
  el("breaks").textContent=counts[mode]-60;
  el("message").textContent=["Each gap starts a new track.","Only the two-frame gap is bridged.","All 60 particles keep their IDs in this simulation."][mode];
}
function pause(){clearInterval(timer);timer=null;el("play").textContent="Play";}
function play(stop=179){
  pause();if(t>=stop)t=0;draw();el("play").textContent="Pause";
  timer=setInterval(()=>{t++;draw();if(t>=stop)pause();},75);
}
const buttons=document.querySelectorAll("[data-m]");
buttons.forEach(b=>b.onclick=()=>{
  mode=Number(b.dataset.m);
  buttons.forEach(other=>other.setAttribute("aria-pressed",String(b===other)));draw();
});
el("frame").oninput=e=>{pause();t=Number(e.target.value)-1;draw();};
el("play").onclick=()=>timer===null?play():pause();
el("gap").onclick=()=>{t=65;play(92);};
draw();
