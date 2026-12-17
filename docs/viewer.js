"use strict";

// Shared by the UI and the Node tests. Only x and y enter the Rust engine.
function createLinker(bytes){
  const api = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
  return (frames,radius,memory)=>{
    const address=api.reset(radius,memory);
    if(!address)throw new Error("Invalid radius");
    return frames.map((row,t)=>{
      if(row.length>256)throw new Error("Frame exceeds the demo buffer");
      // A step can grow linear memory. Reacquire the views on each call.
      const xy=new Float64Array(api.memory.buffer,address,2*row.length);
      row.forEach(([x,y],i)=>{xy[2*i]=x;xy[2*i+1]=y;});
      const ids=api.advance(t+1,row.length);
      if(!ids)throw new Error("Linking failed");
      return Array.from(new Uint32Array(api.memory.buffer,ids,row.length));
    });
  };
}

function startLab(){
  const el=id=>document.getElementById(id);
  const {rows}=FLOW;
  const ctx=el("plot").getContext("2d");
  // One-based labels in the interface. Store the last and next visible frames.
  const gaps=[{bead:43,left:76,right:80},{bead:32,left:115,right:118},{bead:53,left:140,right:146}];
  const palette=["#ab94ff","#acb6ff","#dcb4ff","#9285ff","#8ab9f8"];
  const gold="#ffc170";
  let link, ids, gap=gaps[0], timer=null, frame=85;
  try{
    link=createLinker(Uint8Array.from(atob(LINKER_WASM),c=>c.charCodeAt(0)));
    el("engine").textContent="Rust · WebAssembly";
  }catch{
    // Preserve the original offline presets when WebAssembly is unavailable.
    el("engine").textContent="Saved runs · memory 0, 2 or 5";
    el("radius").disabled=true;
    const select=document.createElement("select");
    [0,2,5].forEach(m=>select.add(new Option(m+" frames",m)));
    select.id="memory";
    el("memory").replaceWith(select);
    link=(frames,radius,m)=>frames.map(row=>row.map(p=>p[3+[0,2,5].indexOf(m)]));
  }
  function circle(x,y,r,c,filled=false){
    ctx.beginPath();
    ctx.arc(x,y,r,0,2*Math.PI);
    if(filled){ctx.fillStyle=c;ctx.fill();}
    else {ctx.strokeStyle=c;ctx.stroke();}
  }
  function draw(){
    ctx.clearRect(0,0,1080,920);
    ctx.lineWidth=1.5;
    for(const r of [100,200,300,400])circle(540,460,r,"#322b4b");
    for(let j=0;j<100;j++){
      const a=2*Math.PI*j/100;
      const tick=j%5===0?16:6;
      ctx.beginPath();
      ctx.moveTo(540+420*Math.cos(a),460+420*Math.sin(a));
      ctx.lineTo(540+(420+tick)*Math.cos(a),460+(420+tick)*Math.sin(a));
      ctx.strokeStyle="#51496a";ctx.stroke();
    }
    ctx.lineCap="round";
    const last=new Map(), dots=[];
    let focus;
    for(let t=Math.max(0,frame-44);t<frame;t++){
      ctx.globalAlpha=Math.pow((45+t-frame)/44,1.5);
      rows[t].forEach(([px,py,truth],i)=>{
        const id=ids[t][i], picked=truth===gap.bead;
        const x=540+880*(px-.5), y=460+880*(py-.5);
        const color=picked?gold:palette[id%palette.length];
        const from=last.get(id);
        if(from){
          if(t-from.t>1)ctx.setLineDash([6,6]);
          ctx.beginPath();ctx.moveTo(from.x,from.y);ctx.lineTo(x,y);
          ctx.lineWidth=picked?6:3.5;ctx.strokeStyle=color;ctx.stroke();
          if(t-from.t>1)ctx.setLineDash([]);
        }
        last.set(id,{x,y,t});
        if(picked)focus={id,x,y,t};
        if(t===frame-1)dots.push({x,y,color,picked});
      });
    }
    ctx.globalAlpha=1;
    for(const {x,y,color,picked} of dots){
      ctx.shadowColor=color;ctx.shadowBlur=picked?22:13;
      circle(x,y,picked?10:6.8,color,true);
      ctx.shadowBlur=0;circle(x,y,picked?5:3,"#fffcff",true);
    }
    ctx.lineWidth=3;
    circle(focus.x,focus.y,24,gold);
    el("focus").textContent=focus.t===frame-1?"ID "+focus.id:"Missing · last seen "+(focus.t+1);
    el("counter").textContent=String(frame).padStart(3,"0")+" / 180";
    el("frame").value=frame;
    Array.from(el("trace").children).forEach((node,i)=>{
      node.classList.toggle("current",gap.left+i===frame);
    });
  }
  function summarize(){
    const index=t=>rows[t-1].findIndex(p=>p[2]===gap.bead);
    const at=t=>ids[t-1][index(t)];
    const a=at(gap.left), b=at(gap.right);
    const p=rows[gap.left-1][index(gap.left)], q=rows[gap.right-1][index(gap.right)];
    const distance=Math.hypot(q[0]-p[0],q[1]-p[1]);
    const n=gap.right-gap.left-1;
    const total=new Set(ids.flat()).size;
    el("before").textContent="F"+gap.left+" · ID "+a;
    el("after").textContent="F"+gap.right+" · ID "+b;
    el("gap-length").textContent=n+" missing";
    el("trace").replaceChildren(...Array.from({length:n+2},()=>document.createElement("i")));
    el("trace").classList.toggle("joined",a===b);
    el("trace").parentElement.classList.toggle("split",a!==b);
    el("total").textContent=total.toLocaleString("en-US");
    el("change").textContent=a+" → "+b;
    el("interval").textContent="Frames "+gap.left+" to "+gap.right;
    el("step").textContent=a===b?(distance*100).toFixed(2)+"% of field width":"No shared ID";
    el("meaning").textContent=a===b?
      "Net displacement over "+(n+1)+" frame intervals. The route in between is unknown.":
      "This pair is missing from the displacement calculation.";
    el("message").textContent=a===b?
      "Same ID. The bead moved "+distance.toFixed(4)+" units across "+n+" missing frames.":
      +el("memory").value<n?"New ID. The gap lasts "+n+" frames, longer than the track stays open.":
      distance>=+el("radius").value/1000?"New ID. The bead moved "+distance.toFixed(4)+" units, outside the radius.":
      "New ID. A competing match changed the assignment.";
    draw();
  }
  function recalculate(){
    const m=Number(el("memory").value), radius=Number(el("radius").value)/1000;
    ids=link(rows,radius,m);
    el("memval").textContent=m+(m===1?" frame":" frames");
    el("radval").textContent=radius.toFixed(3);
    el("units").textContent="Radius as a share of the field width · "+(radius*100).toFixed(1)+"%";
    summarize();
  }
  function pause(){
    clearInterval(timer);timer=null;
    el("play").classList.remove("playing");
    el("play").setAttribute("aria-label","Play simulation");
  }
  function play(end=180,delay=74){
    pause();
    if(frame>=end)frame=1;
    draw();
    el("play").classList.add("playing");
    el("play").setAttribute("aria-label","Pause simulation");
    timer=setInterval(()=>{frame++;draw();if(frame>=end)pause();},delay);
  }
  el("play").onclick=()=>timer===null?play():pause();
  el("replay").onclick=()=>{frame=gap.left-7;play(gap.right+6,205);};
  el("gap").onchange=()=>{
    pause();gap=gaps[Number(el("gap").value)];frame=gap.right+5;summarize();
  };
  el("memory").oninput=el("radius").oninput=recalculate;
  el("frame").oninput=e=>{pause();frame=Number(e.target.value);draw();};
  el("reset").onclick=()=>{
    pause();gap=gaps[0];frame=85;
    el("gap").value=0;el("memory").value=0;el("radius").value=60;
    recalculate();
  };
  el("save").onclick=()=>{
    const lines=["frame,x,y,particle,simulation_id"];
    rows.forEach((row,t)=>row.forEach(([x,y,bead],i)=>lines.push([t+1,x,y,ids[t][i],bead].join(","))));
    const url=URL.createObjectURL(new Blob([lines.join("\n")+"\n"],{type:"text/csv"}));
    const a=document.createElement("a");
    a.download="tracks-m"+el("memory").value+"-r"+el("radius").value+".csv";
    a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);
  };
  document.addEventListener("visibilitychange",()=>{if(document.hidden)pause();});
  el("watch").addEventListener("click",pause);
  recalculate();
}

if(typeof document!=="undefined")startLab();
