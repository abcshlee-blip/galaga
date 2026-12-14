/* 겔러그 (GALAGA) PWA · 서비스 워커
   - install : 앱 껍데기(index.html / manifest / 아이콘)를 캐시에 미리 저장
   - activate: 이전 버전 캐시 삭제 + 바로 제어권 획득
   - fetch   : 화면 이동은 네트워크 우선(실패 시 캐시), 그 밖의 자원은 캐시 우선
   덕분에 비행기 모드나 신호가 약한 곳에서도 게임 화면이 그대로 뜬다.
*/
const CACHE_VERSION = "galaga-pwa-v1";
const SHELL_CACHE = CACHE_VERSION + "-shell";
const SHELL = [
  "./",
  "./index.html",
  "./manifest.json",
  "./icon-192.png",
  "./icon-512.png",
  "./icon-maskable-512.png",
  "./apple-touch-icon.png"
];

// cache.add 는 하나라도 실패하면 전부 취소되므로 직접 받아서 넣는다
async function putAll(cacheName, urls) {
  const cache = await caches.open(cacheName);
  await Promise.all(urls.map(async (url) => {
    try {
      const res = await fetch(url, { cache: "reload" });
      if (res && res.status === 200) await cache.put(url, res.clone());
    } catch (e) {
      /* 하나 실패해도 나머지는 계속 */
    }
  }));
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    putAll(SHELL_CACHE, SHELL).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys
          .filter((key) => key !== SHELL_CACHE)
          .map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  let url;
  try {
    url = new URL(req.url);
  } catch (e) {
    return;
  }
  if (url.protocol !== "http:" && url.protocol !== "https:") return;
  if (url.origin !== self.location.origin) return;

  // 1) 화면 이동: 네트워크 우선 → 실패하면 캐시된 index.html
  if (req.mode === "navigate") {
    event.respondWith((async () => {
      try {
        const fresh = await fetch(req);
        if (fresh && fresh.status === 200) {
          const cache = await caches.open(SHELL_CACHE);
          cache.put("./index.html", fresh.clone());
        }
        return fresh;
      } catch (err) {
        return (await caches.match("./index.html", { ignoreSearch: true }))
          || (await caches.match("./"))
          || Response.error();
      }
    })());
    return;
  }

  // 2) 같은 사이트 자원(아이콘·manifest 등): 캐시 먼저, 없으면 네트워크
  event.respondWith((async () => {
    const cached = await caches.match(req, { ignoreSearch: true });
    if (cached) {
      // 뒤에서 조용히 최신본으로 갱신
      fetch(req).then((res) => {
        if (res && res.status === 200) {
          caches.open(SHELL_CACHE).then((cache) => cache.put(req, res.clone()));
        }
      }).catch(() => {});
      return cached;
    }
    try {
      const fresh = await fetch(req);
      if (fresh && fresh.status === 200) {
        const cache = await caches.open(SHELL_CACHE);
        cache.put(req, fresh.clone());
      }
      return fresh;
    } catch (err) {
      return Response.error();
    }
  })());
});
