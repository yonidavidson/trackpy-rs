"use strict";
(() => {
  const byId = id => document.getElementById(id);
  const cinema = byId("cinema"), video = cinema.querySelector("video");
  const motion = byId("motion"), canvas = byId("orbit"), ctx = canvas.getContext("2d");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  let still = reduce.matches, visible = true, elapsed = 0, last = 0, raf;
  function render(now) {
    if (last) elapsed += Math.min(now - last, 80);
    last = now;
    ctx.clearRect(0,0,1800,1500);
    PATHS.forEach((path, j) => {
      const period = path.length - 1;
      const b = j===0 ? 45 + 65*(.5-.5*Math.cos(elapsed/5600+1.45))
                       : (elapsed/114+j*21)%period;
      const end = Math.floor(b);
      ctx.globalAlpha = j===0 ? 1 : Math.min(.88,b/17,(period-b)/10);
      const start = Math.max(0,end-(j===0?46:16));
      const [x,y] = path[end].map((v,i)=>v+(path[end+1][i]-v)*(b-end));
      const color = j%7===0 ? "#ffba56" : "#c4acff";
      if (end>start) {
        const pen=ctx.createLinearGradient(...path[start],x,y);
        pen.addColorStop(0,color+"00");
        pen.addColorStop(1,color);
        ctx.strokeStyle=pen;
        ctx.lineWidth=j===0?6:2;
        ctx.beginPath();
        ctx.moveTo(...path[start]);
        for(let k=start+1;k<=end;k++)ctx.lineTo(...path[k]);
        ctx.lineTo(x,y);
        ctx.stroke();
      }
      ctx.shadowBlur=j===0?32:14;
      ctx.shadowColor=color;
      ctx.beginPath();
      ctx.arc(x,y,j===0?13:4,0,2*Math.PI);
      ctx.fillStyle=color;
      ctx.fill();
      if(j===0){
        ctx.strokeStyle=color;
        ctx.lineWidth=3;
        ctx.beginPath();
        ctx.arc(x,y,35,0,2*Math.PI);
        ctx.stroke();
        ctx.fillStyle="#fffbd7";
        ctx.beginPath();
        ctx.arc(x,y,7,0,2*Math.PI);
        ctx.fill();
      }
      ctx.shadowBlur=0;
    });
    if(!still && visible && !cinema.open) raf=requestAnimationFrame(render);
  }
  function sync(){
    cancelAnimationFrame(raf);
    last=0;
    motion.classList.toggle("paused",still);
    motion.setAttribute("aria-label",still?"Play particle animation":"Pause particle animation");
    render(performance.now());
  }
  motion.hidden=false;
  motion.onclick=()=>{still=!still;sync();};
  reduce.addEventListener("change",()=>{still=reduce.matches;sync();});
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;sync();}).observe(canvas);
  sync();
  byId("watch").onclick=e=>{
    if(!cinema.showModal)return;
    e.preventDefault();
    cinema.showModal();
    sync();
    video.play().catch(()=>{ /* The native controls remain available. */ });
  };
  byId("close").onclick=()=>cinema.close();
  cinema.onclick=e=>{if(e.target===cinema)cinema.close();};
  cinema.addEventListener("close",()=>{video.pause();sync();byId("watch").focus({preventScroll:true});});
  const cases=[[2,90007,980.192503000012,36.49396600002319],[3,89940,1009.7094019999986,62.83726200001638]];
  const buttons=document.querySelectorAll("[data-dim]");
  buttons.forEach(b=>b.onclick=()=>{
    buttons.forEach(x=>x.setAttribute("aria-pressed",String(x===b)));
    const [,count,old,fast]=cases.find(row=>row[0]===Number(b.dataset.dim));
    byId("speed").textContent=(old/fast).toFixed(1)+"×";
    byId("sample").textContent="faster on "+count.toLocaleString("en-US")+" detections";
    const format=x=>x.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2})+" ms";
    byId("old").textContent=format(old);
    byId("new").textContent=format(fast);
    byId("fast").style.width=100*fast/old+"%";
  });
  document.querySelectorAll(".copy").forEach(button=>button.onclick=async()=>{
    const code=button.nextElementSibling;
    try{
      await navigator.clipboard.writeText(code.textContent);
      button.textContent="Copied";
    }catch{
      const range=document.createRange();
      range.selectNodeContents(code);
      const selection=getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      button.textContent="Selected";
    }
    setTimeout(()=>{button.textContent="Copy";},2000);
  });
})();
