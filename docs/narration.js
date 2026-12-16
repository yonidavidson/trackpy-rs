"use strict";
// Optional on-device alternative to the embedded voice. Never play both at once.
(() => {
  const speech=window.speechSynthesis, video=document.querySelector("video");
  if(!speech || !window.SpeechSynthesisUtterance)return;
  const button=document.getElementById("narrate");
  const sentences=[
  "If a particle vanishes for a moment, how do you know it's the same one when it comes back?",
  "Imagine a microscope recording these sixty moving beads. Each frame gives us positions, in no particular order.",
  "To measure how far a bead travels, we need to connect those dots across time. That's particle linking.",
  "Watch number forty-eight. We see it in frame seventy-six. Then, for three frames, there's no detection.",
  "At frame eighty, a dot appears nearby. With no memory, the linker gives it a new number. Sixty.",
  "Now keep the last position for three missing frames. The dot is close enough, and forty-eight keeps its number.",
  "Memory buys time. The search radius sets the distance. Make it too wide, and a different bead could take that number.",
  "Python hands the positions to Rust. Rust finds nearby candidates, then solves competing matches together.",
  "On ninety thousand simulated detections, Track pie took almost a second. Our Rust port took thirty-six milliseconds.",
  "Both found the same paths. Now try the three gaps yourself. How much memory keeps all sixty tracks together?"
];
  let voice, active, previousMute, enabled=false, last=-1;
  function refresh(){
    voice=speech.getVoices().find(v=>v.localService && /^en[-_]/i.test(v.lang));
    if(!voice)disable();
    button.hidden=!voice;
  }
  function cancel(){
    if(active){
      active.onend=active.onerror=null;
      speech.cancel();
      active=null;
    }
  }
  function disable(){
    if(!enabled)return;
    enabled=false;
    cancel();
    video.muted=previousMute;
    button.textContent="Use device voice";
  }
  function speak(){
    if(!enabled || video.paused || video.seeking)return;
    const i=Math.floor(video.currentTime/8);
    if(i===last || i>=sentences.length)return;
    last=i;
    cancel();
    if(video.currentTime%8>1.4)return;
    active=new SpeechSynthesisUtterance(sentences[i]);
    active.voice=voice;
    active.rate=Math.min(2,1.06*video.playbackRate);
    active.onend=()=>{active=null;};
    active.onerror=disable;
    speech.speak(active);
  }
  button.onclick=()=>{
    if(enabled)return disable();
    previousMute=video.muted;
    enabled=true;
    video.muted=true;
    button.textContent="Use film audio";
    video.currentTime=0;
    last=-1;
    video.play().catch(disable);
  };
  video.addEventListener("volumechange",()=>{if(!video.muted)disable();});
  video.addEventListener("timeupdate",speak);
  video.addEventListener("seeking",()=>{cancel();last=-1;});
  video.addEventListener("pause",()=>{if(active)speech.pause();});
  video.addEventListener("playing",()=>{if(active)speech.resume();speak();});
  video.addEventListener("ended",disable);
  document.getElementById("cinema").addEventListener("close",disable);
  speech.addEventListener("voiceschanged",refresh);
  refresh();
})();
