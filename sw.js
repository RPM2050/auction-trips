// Keeps a copy of the app so it still opens with no signal. Always tries the network first, so updates come through.
const C='auction-trips-6',CORE=['./','index.html','app.js','everyday.js','miles.js','art.js','fuel.js','overpass.woff2','icon-192.png','manifest.webmanifest',...['places','chehalis','washougal','thedalles','homedale','jerome','lakepoint','belgrade','billings'].map(k=>'trips/'+k+'.js')];
// The first visit saves everything, so one visit with signal is enough.
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(CORE.map(u=>new Request(u,{cache:'no-cache'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('auction-trips-')&&n!==C).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
e.respondWith(fetch(e.request.mode==='navigate'?new Request(e.request.url,{cache:'no-cache',credentials:'same-origin'}):e.request).then(r=>{if(r.ok){const c=r.clone();e.waitUntil(caches.open(C).then(a=>a.put(e.request,c)))}return r}).catch(()=>caches.match(e.request).then(r=>r||caches.match(e.request,{ignoreSearch:true})).then(r=>r||Response.error())))});
