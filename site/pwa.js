// Home screen app: offline copy, install hint, Back button, refresh when reopened.
{
const el=i=>document.getElementById(i), standalone=matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').then(()=>navigator.serviceWorker.ready).then(r=>setTimeout(()=>r.active.postMessage('save-all'),3000)).catch(console.error);

// install hint
const bar=el('install');let ask,no=0;try{no=+localStorage.installNo||0}catch{}
const quiet=standalone||Date.now()-no<30*864e5;
const ios=/iphone|ipad|ipod/i.test(navigator.userAgent)||(/mac/i.test(navigator.platform)&&navigator.maxTouchPoints>1);
el('install-x').onclick=()=>{bar.hidden=true;try{localStorage.installNo=Date.now()}catch{}};
addEventListener('beforeinstallprompt',e=>{e.preventDefault();ask=e;if(quiet)return;el('install-t').textContent='Put the match centre on your home screen.';el('install-b').hidden=false;bar.hidden=false});
el('install-b').onclick=async()=>{if(!ask)return;ask.prompt();await ask.userChoice;ask=null;bar.hidden=true};
addEventListener('appinstalled',()=>bar.hidden=true);
if(ios&&!quiet){el('install-t').textContent='To add this to your home screen, tap Share, then Add to Home Screen.';bar.hidden=false}

// an installed app has no browser Back button
const tabs=['','home','matches','players','seasons','records'],back=()=>{el('back').hidden=!standalone||tabs.includes(location.hash.slice(1))};
el('back-b').onclick=()=>history.length>1?history.back():location.hash='home';
addEventListener('hashchange',back);back();

// phones keep the app open in the background for days: look for newer data on return
let last=Date.now();
document.addEventListener('visibilitychange',async()=>{
  if(document.hidden||Date.now()-last<10*6e4)return;last=Date.now();
  try{const m=await(await fetch('data/meta.json')).json();const shown=el('upd').dataset.at;if(!shown||m.at!=shown)location.reload()}catch{}
});
}
