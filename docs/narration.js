"use strict";
// Optional on-device alternative to the embedded voice. Never play both at once.
(() => {
  const speech=window.speechSynthesis, video=document.querySelector("video");
  if(!speech || !window.SpeechSynthesisUtterance)return;
  const button=document.getElementById("narrate");
  const sentences=[
  "How freely can a particle move inside a gel? One way to find out is to watch a tiny bead.",
  "Researchers used Track pie to follow beads through a gel. They compared how far each bead moved over equal intervals.",
  "Another team tracked proteins on a membrane. They found that mobility depended on how many molecules had joined together.",
  "Engineers tracked tiny magnetic robots. The slope of position against time told them how fast the robots swam.",
  "All three studies used the original Track pie. Our Rust port handles one step. Watch these sixty simulated beads.",
  "A detector gives us positions in each frame. Linking gives each bead an identity we can follow through time.",
  "Watch bead forty-eight. We see it in frame seventy-six. For the next three frames, the detector misses it.",
  "At frame eighty, a dot returns. With no memory, the linker starts a new track. We lose a measurement.",
  "Keep the first track open for three missing frames, and the returning dot can keep its original number.",
  "Now we can measure the displacement across four frame intervals. We still don't know the path in between.",
  "Distance matters too. Widen the search too far, and a different bead can look like the right match.",
  "Python passes the positions to Rust. When two tracks compete for one dot, Rust weighs the possible assignments together.",
  "Here are detections from two microscope images of particles in water. A two-pixel radius gives us four hundred forty-two pairs.",
  "Double the radius. Just five extra pairs raise the mean squared displacement by twenty-five percent.",
  "Why such a jump? Squaring gives long steps extra weight. Check those five matches against the original images.",
  "Checking settings means linking the same movie repeatedly. Here, Rust found the same paths about twenty-seven times faster.",
  "Try it yourself. Change the memory, then the search radius. Can you recover the missing measurement without switching beads?"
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
