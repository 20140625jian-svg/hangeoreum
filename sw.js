// 병원한걸음 서비스 워커: 인터넷이 약하거나 끊겨도 기본 화면은 열리게 함.
// 앱 파일은 "인터넷 먼저 → 안 되면 저장본" 방식이라 새 버전이 나오면 바로 받아요.
const CACHE = "hangeoreum-v2";
const SHELL = [
  "./", "./index.html", "./style.css", "./app.js", "./route.js", "./config.js", "./subway.json", "./family.html",
  "./manifest.webmanifest", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/apple-touch-icon.png",
  "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css", "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
];
self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then(c => Promise.allSettled(SHELL.map(u => c.add(u)))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const isShell = url.origin === location.origin ? !url.pathname.includes("/api/") : url.hostname === "unpkg.com";
  if (!isShell) return;                    // 지도 타일·버스·병원 정보는 항상 인터넷에서
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    try {
      const res = await fetch(req);
      if (res.ok) cache.put(req, res.clone());
      return res;
    } catch {
      return (await cache.match(req, { ignoreSearch: true })) || (req.mode === "navigate" ? cache.match("./index.html") : Response.error());
    }
  })());
});
