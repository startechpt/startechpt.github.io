/* Star Tech: service worker (app instalável + catálogo com rede fraca).
   - Página e dados (data/*.json): rede primeiro; sem rede usa a última cópia.
   - Imagens (img/, covers/, icons/): cache primeiro (os ficheiros têm ?v=), com limite de entradas.
   - Pedidos a outros domínios (Supabase, Instagram, WhatsApp…) não passam por aqui. */
const V = 'st-v1';
const PAGE = V + '-page', DATA = V + '-data', IMG = V + '-img';
const MAX_IMG = 700;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(PAGE).then(c => c.addAll(['./', 'index.html', 'logo.png', 'manifest.webmanifest'])).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => !k.startsWith(V)).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

async function netFirst(req, name) {
  const c = await caches.open(name);
  try {
    const r = await fetch(req, { cache: 'no-cache' });
    if (r.ok) c.put(req, r.clone());
    return r;
  } catch (err) {
    const hit = await c.match(req, { ignoreSearch: name === PAGE });
    if (hit) return hit;
    if (name === PAGE) { const idx = await c.match('index.html'); if (idx) return idx; }
    throw err;
  }
}
async function trim(c) {
  const ks = await c.keys();
  for (let i = 0; i < ks.length - MAX_IMG; i++) await c.delete(ks[i]);
}
async function cacheFirst(req) {
  const c = await caches.open(IMG);
  const hit = await c.match(req);
  if (hit) return hit;
  const r = await fetch(req);
  if (r.ok) { c.put(req, r.clone()); trim(c); }
  return r;
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const u = new URL(req.url);
  if (u.origin !== location.origin) return;
  if (req.mode === 'navigate') { e.respondWith(netFirst(req, PAGE)); return; }
  if (u.pathname.includes('/data/')) { e.respondWith(netFirst(req, DATA)); return; }
  if (/\/(img|covers|icons|cv|fb|ac)\//.test(u.pathname) || /\.(avif|webp|png|jpg|jpeg|svg)$/.test(u.pathname)) { e.respondWith(cacheFirst(req)); return; }
});
