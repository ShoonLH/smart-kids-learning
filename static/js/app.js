
function speak(text){
  if("speechSynthesis" in window){ speechSynthesis.cancel(); let u=new SpeechSynthesisUtterance(text); u.rate=.85; speechSynthesis.speak(u); }
  else alert("Text-to-Speech is not supported in this browser.");
}
function startSpeech(targetId){
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){alert("Speech Recognition is not supported in this browser.");return;}
  const r=new SR(); r.lang="en-US"; r.interimResults=false;
  r.onresult=e=>{const text=e.results[0][0].transcript; if(targetId) document.getElementById(targetId).value=text; else speak("You said "+text);};
  r.start();
}
function playSound(){
  const C=window.AudioContext||window.webkitAudioContext;
  if(!C)return;
  const c=new C(),o=c.createOscillator(),g=c.createGain();o.frequency.value=700;o.connect(g);g.connect(c.destination);o.start();g.gain.exponentialRampToValueAtTime(.0001,c.currentTime+.25);o.stop(c.currentTime+.25);
}
async function completeLesson(id){
  const r=await fetch("/lesson/"+id+"/complete",{method:"POST"});
  const j=await r.json(); document.getElementById("status").innerText=j.ok?"🎉 Lesson completed! Points added.":"Please login as a student.";
  if(j.ok) setTimeout(()=>location.href="/student",800);
}
async function sendChat(){
  const input=document.getElementById("msg"), box=document.getElementById("chatbox"), msg=input.value.trim(); if(!msg)return;
  box.innerHTML += `<div class="me">${msg}</div>`; input.value="";
  const r=await fetch("/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:msg})});
  const j=await r.json(); box.innerHTML += `<div class="bot">${j.response}</div>`; box.scrollTop=box.scrollHeight; speak(j.response);
}
if("serviceWorker" in navigator){navigator.serviceWorker.register("/static/sw.js").catch(()=>{});}
