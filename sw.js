// Bewaart de app zodat hij ook zonder bereik werkt. Eerst het net (max 4 s), anders de bewaarde versie.
const C='pisteplanner-1',BASIS=['./','manifest.webmanifest','icon-192.png','status.json'];
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll(BASIS)))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('pisteplanner-')&&x!==C).map(x=>caches.delete(x)))).then(()=>clients.claim())));
self.addEventListener('fetch',e=>{const q=e.request,u=new URL(q.url);if(q.method!=='GET'||!(u.origin===location.origin||/^(raw\.githubusercontent|fonts\.(googleapis|gstatic))\.com$/.test(u.hostname)))return;
 const key=q.mode==='navigate'?'./':u.origin+u.pathname+u.search,font=u.hostname.startsWith('fonts.');
 e.respondWith((async()=>{const c=await caches.open(C),oud=await c.match(key);if(font&&oud)return oud;
  const net=fetch(q).then(r=>{if(r.ok||r.type==='opaque')e.waitUntil(c.put(key,r.clone()));return r});if(!oud)return net;
  net.catch(()=>{});return Promise.race([net.then(r=>r.ok?r:oud).catch(()=>oud),new Promise(k=>setTimeout(()=>k(oud),4000))])})())});
