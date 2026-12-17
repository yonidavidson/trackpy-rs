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
  const chapter=byId("chapter");
  const filmURL=video.src;
  let localFilm;
  chapter.onchange=async()=>{
    const target=Number(chapter.value);
    try{
      // Simple preview servers may not support byte ranges. Only fetch a
      // complete, seekable copy if a viewer requests an unavailable chapter.
      if(target && (!video.seekable.length || video.seekable.end(0)<target)){
        chapter.disabled=true;
        if(!localFilm){
          const response=await fetch(filmURL,{cache:"no-store"});
          if(!response.ok)throw new Error("Film unavailable");
          localFilm=URL.createObjectURL(await response.blob());
        }
        if(!cinema.open)return;
        if(video.src!==localFilm){
          await new Promise((resolve,reject)=>{
            video.onloadedmetadata=resolve;
            video.onerror=reject;
            video.src=localFilm;
          });
        }
      }
      if(!cinema.open)return;
      video.currentTime=target;
      await video.play();
    }catch{
      // A browser may require playback to resume via the native controls.
      if(video.error)video.src=filmURL;
      chapter.value="0";
    }finally{
      video.onloadedmetadata=video.onerror=null;
      chapter.disabled=false;
    }
  };
  video.addEventListener("timeupdate",()=>{
    if(chapter.disabled || document.activeElement===chapter)return;
    let active="0";
    for(const option of chapter.options){
      if(Number(option.value)<=video.currentTime)active=option.value;
    }
    if(chapter.value!==active)chapter.value=active;
  });
  byId("close").onclick=()=>cinema.close();
  cinema.onclick=e=>{if(e.target===cinema)cinema.close();};
  cinema.addEventListener("close",()=>{video.pause();sync();byId("watch").focus({preventScroll:true});});
  const radii=document.querySelectorAll("[data-pixels]");
  const histogram=byId("histogram");
  function showSteps(run){
    const wide=run.radius===4;
    radii.forEach(b=>b.setAttribute("aria-pressed",String(Number(b.dataset.pixels)===run.radius)));
    byId("msd").textContent=run.msd.toFixed(3)+" px²";
    byId("median").textContent=run.median.toFixed(3)+" px";
    byId("pairs").textContent=run.count;
    byId("interpret").textContent=wide?
      "Five longer steps appear in gold. They raise the average squared displacement by 25%.":
      "At 2 pixels the linker excludes longer steps. Try 4 pixels to include five more pairs.";
    histogram.setAttribute("aria-label",run.count+" linked pairs. Most move less than one pixel. "+
      (wide?"Five move between two and four pixels.":"All move less than two pixels."));
    histogram.replaceChildren();
    function draw(tag,attrs,label){
      const n=document.createElementNS("http://www.w3.org/2000/svg",tag);
      for(const key in attrs)n.setAttribute(key,attrs[key]);
      if(label!==undefined)n.textContent=label;
      histogram.append(n);
    }
    for(const n of [0,20,40,60]){
      const y=236-n*3.5;
      draw("line",{x1:46,x2:574,y1:y,y2:y,stroke:"#343148"});
      draw("text",{x:33,y:y+6,"text-anchor":"end"},n);
    }
    for(let k=0;k<=4;k++)draw("text",{x:46+k*132,y:270,"text-anchor":"middle"},k);
    run.bins.forEach((n,i)=>{
      if(!n)return;
      const x=46+(i+.5)*13.2;
      draw("rect",{x:x-4.9,y:236-n*3.5,width:9.8,height:n*3.5,fill:i>=20?"var(--gold)":"var(--lilac)"});
      if(i>=20){
        draw("line",{x1:x,x2:x,y1:223,y2:184,stroke:"var(--gold)"});
        draw("circle",{cx:x,cy:182,r:4,fill:"var(--gold)"});
      }
    });
    if(wide)draw("text",{x:442,y:143,"text-anchor":"middle",class:"five"},"5 longer steps");
  }
  if(typeof WATER!=="undefined"){
    radii.forEach((b,i)=>b.onclick=()=>showSteps(WATER[i]));
    showSteps(WATER[0]);
  }
  // Counts from validation/annotated.json. No true IDs enter the linker.
  const scores={16:[909,5197,27],32:[4391,5459,1],48:[5219,5459,1]};
  const sizes=document.querySelectorAll("[data-rbc]");
  sizes.forEach(button=>button.onclick=()=>{
    sizes.forEach(el=>el.setAttribute("aria-pressed",String(el===button)));
    const radius=Number(button.dataset.rbc);
    const [plain,drift,wrong]=scores[radius];
    for(const [name,n] of [["plain",plain],["drift",drift]]){
      byId(name+"-n").textContent=n.toLocaleString("en-US");
      byId(name+"-bar").style.width=(100*n/5460)+"%";
    }
    byId("rbc-recall").textContent=(100*drift/5460).toFixed(radius===16?1:2)+"%";
    byId("rbc-wrong").textContent=wrong;
    byId("rbc-missed").textContent=5460-drift;
    byId("rbc-tip").textContent=radius===16
      ?"The cells often travel farther than 16 pixels per frame. Starting the search 20 pixels downstream brings most of them back within reach."
      :radius===32?"Prediction recovers all but one labelled pair. The same radius around the last position misses 1,069 pairs."
      :"Increasing the radius from 32 to 48 pixels adds no correct links with prediction. The plain search still misses 241 pairs.";
  });
  const cases=[[2,90007,706.7658199999869,48.77764600007595],[3,89940,689.4676529999515,83.7383809999892]];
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
