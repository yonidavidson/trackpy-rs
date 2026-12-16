"use strict";
const cues=[
  [0.35,"Sixty simulated particles move in a swirl. Rust links their positions across one hundred and eighty frames."],
  [9.25,"Watch the gold ring. The particle disappears for three frames. Without memory, it gets a new I D."],
  [18.25,"Now replay the same gap with five frames of memory. The particle keeps its original I D."],
  [27.25,"Three gaps created three extra tracks. With memory, all sixty particles keep their identities in this simulation."]
];
const video=document.querySelector("video"), speech=window.speechSynthesis;
const toggle=document.getElementById("narrate"), note=document.getElementById("voice-status");
let voice, enabled=false, active=null, lastCue=-1;
function refresh(){
  if(!speech || !window.SpeechSynthesisUtterance)return;
  voice=speech.getVoices().find(v=>v.localService && /^en[-_]/i.test(v.lang));
  toggle.disabled=!voice;
  if(!enabled)note.textContent=voice?"English voice available on this device.":"No local English voice found. Read the transcript below.";
}
function stopVoice(){
  if(active){ active.onend=active.onerror=null; speech.cancel();active=null; }
}
function speak(){
  if(!enabled||video.paused||video.seeking)return;
  let idx=-1;
  cues.forEach(([start],i)=>{if(video.currentTime>=start)idx=i;});
  if(idx<0||idx===lastCue)return;
  lastCue=idx;stopVoice();
  if(video.currentTime-cues[idx][0]>1.2)return;
  active=new SpeechSynthesisUtterance(cues[idx][1]);
  active.voice=voice;active.lang=voice.lang;active.rate=Math.min(2,1.06*video.playbackRate);
  active.onend=()=>{active=null;};
  active.onerror=()=>{active=null;enabled=false;toggle.textContent="Enable narration";note.textContent="Voice playback failed. Read the transcript below.";};
  speech.speak(active);
}
toggle.onclick=()=>{
  enabled=!enabled;stopVoice();lastCue=-1;
  toggle.textContent=enabled?"Disable narration":"Enable narration";
  note.textContent=enabled?"Device narration on. Play the film at normal speed.":"Device narration off.";
  if(enabled){video.currentTime=0;video.play().catch(()=>{note.textContent="Press play to start.";});}
};
video.addEventListener("timeupdate",speak);
video.addEventListener("seeking",()=>{stopVoice();lastCue=-1;});
video.addEventListener("pause",()=>{if(active)speech.pause();});
video.addEventListener("playing",()=>{if(active)speech.resume();speak();});
video.addEventListener("ended",()=>{stopVoice();lastCue=-1;});
if(speech)speech.addEventListener("voiceschanged",refresh);
refresh();
