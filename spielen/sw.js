// Offline-Modus: speichert das ganze Spiel auf dem Gerät. VERSION und FILES trägt build.py ein.
const VERSION = '58e17d9088';
const FILES = ["./", "engine.js", "manifest.webmanifest", "fonts/Fredoka-Bold.woff", "fonts/Nunito-Black.woff", "fonts/Nunito-Bold.woff", "icon-180.png", "icon-192.png", "icon-512.png", "sounds/allclear.mp3", "sounds/burst.mp3", "sounds/choir0.mp3", "sounds/choir1.mp3", "sounds/choir2.mp3", "sounds/choir3.mp3", "sounds/choir4.mp3", "sounds/choir5.mp3", "sounds/choir6.mp3", "sounds/choir7.mp3", "sounds/choir8.mp3", "sounds/choir9.mp3", "sounds/clear1.mp3", "sounds/clear2.mp3", "sounds/clear3.mp3", "sounds/clear4.mp3", "sounds/clear5.mp3", "sounds/clear6.mp3", "sounds/ella_aurora.mp3", "sounds/ella_bravo.mp3", "sounds/ella_broken.mp3", "sounds/ella_fantastisch.mp3", "sounds/ella_fever.mp3", "sounds/ella_fever2.mp3", "sounds/ella_gridolu.mp3", "sounds/ella_klasse.mp3", "sounds/ella_ladder3.mp3", "sounds/ella_ladder4.mp3", "sounds/ella_ladder5.mp3", "sounds/ella_ladder6.mp3", "sounds/ella_lava.mp3", "sounds/ella_ocean.mp3", "sounds/ella_space.mp3", "sounds/gameover.mp3", "sounds/invalid.mp3", "sounds/pickup.mp3", "sounds/place.mp3"];
const CACHE = 'gridolu-spielen-' + VERSION;
self.addEventListener('install', e => e.waitUntil(
  caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('gridolu-spielen-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || !url.href.startsWith(self.registration.scope)) return;
  e.respondWith(caches.open(CACHE).then(c => c.match(e.request, { ignoreSearch: true })
    .then(hit => hit || (e.request.mode === 'navigate' ? c.match('./') : null)).then(hit => hit || fetch(e.request))));
});
