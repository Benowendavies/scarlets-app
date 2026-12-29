// Offline support. Data and code: newest first, saved copy if there is no signal. Badges, fonts and the archive: saved copy first.
const C='scarlets-v1';
const SHELL=['./','app.js','pwa.js','fonts.css','manifest.webmanifest',...'matches players seasons predict news meta old-matches old-players comps'.split(' ').map(x=>`data/${x}.json`)];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(SHELL.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil((async()=>{
  for(const k of await caches.keys())if(k.startsWith('scarlets-')&&k!=C)await caches.delete(k);
  await self.clients.claim();
})()));
// after the first page is up, save everything else a few files at a time
self.addEventListener('message',e=>{if(e.data=='save-all')e.waitUntil((async()=>{
  const c=await caches.open(C),l=await(await fetch('files.json',{cache:'no-cache'})).json(),todo=[];
  for(const u of l)if(!await c.match(u))todo.push(u);
  await Promise.all([1,2,3,4].map(async()=>{let u;while(u=todo.pop())try{const r=await fetch(u);if(r.ok)await c.put(u,r)}catch{}}));
})())});
const save=async(q,r)=>{if(r.ok)await(await caches.open(C)).put(q,r.clone());return r};
const slow=/\/(img|fonts|icons)\//, archive=/\/data\/(old-|comps)/;
self.addEventListener('fetch',e=>{
  const q=e.request,u=new URL(q.url);if(q.method!='GET'||u.origin!=location.origin)return;
  const hit=()=>caches.match(q,{ignoreSearch:true}), net=()=>fetch(q.mode=='navigate'?q.url:q,{cache:'no-cache'}).then(r=>save(q,r));
  if(slow.test(u.pathname))return e.respondWith(hit().then(h=>h||net()));
  if(archive.test(u.pathname)){const n=net();e.waitUntil(n.catch(()=>{}));return e.respondWith(hit().then(h=>h||n))}
  e.respondWith((async()=>{
    const n=net();e.waitUntil(n.catch(()=>{}));
    const quick=await Promise.race([n.catch(()=>null),new Promise(f=>setTimeout(f,4000))]);
    if(quick?.ok)return quick;
    return await hit()||quick||n;
  })());
});
