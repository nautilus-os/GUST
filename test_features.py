#!/usr/bin/env python3
"""E2E test: SW emulation, Push, Notification, geolocation, cookies, caches in GUST.
Vanilla Chrome flags only (--no-sandbox) — no --disable-web-security (false passes)."""
import json, sys, time
from playwright.sync_api import sync_playwright

GUST = "file:///home/lane/GUST/index.html"

FRAME_TESTS = r"""
async () => {
  const out = {};
  try {
    // ── cookies ──
    document.cookie = 'gusttest=42; path=/';
    out.cookieRead = document.cookie.includes('gusttest=42');

    // ── caches ──
    const c = await caches.open('t1');
    await c.put('https://example.com/x.json', new Response('{"a":1}', {headers:{'Content-Type':'application/json'}}));
    const m = await c.match('https://example.com/x.json');
    out.cacheMatch = !!m && (await m.json()).a === 1;
    out.cacheKeys = (await caches.keys()).includes('t1');

    // ── Notification ──
    out.notifPerm = Notification.permission;
    out.notifReq = await Notification.requestPermission();
    try { new Notification('gust test', {body:'b'}); out.notifNew = true; } catch(e) { out.notifNew = 'ERR:'+e.message; }

    // ── permissions ──
    out.permNotif = (await navigator.permissions.query({name:'notifications'})).state;
    out.permGeo = (await navigator.permissions.query({name:'geolocation'})).state;

    // ── Service Worker ──
    const swSrc = 'self.addEventListener("install",e=>e.waitUntil(caches.open("swc").then(c=>c.put("https://example.com/sw.txt",new Response("hi")))));' +
      'self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));' +
      'self.addEventListener("message",async e=>{const c=await caches.open("swc");const r=await c.match("https://example.com/sw.txt");e.source.postMessage("pong:"+(r?await r.text():"none"))});';
    const reg = await navigator.serviceWorker.register('data:application/javascript,' + encodeURIComponent(swSrc));
    out.regScope = typeof reg.scope === 'string';
    const readyReg = await navigator.serviceWorker.ready;
    out.ready = !!readyReg;
    out.controller = !!navigator.serviceWorker.controller;
    out.ctrlState = navigator.serviceWorker.controller && navigator.serviceWorker.controller.state;
    out.getReg = !!(await navigator.serviceWorker.getRegistration());
    out.swMsg = await new Promise(res => {
      const to = setTimeout(()=>res('TIMEOUT'), 3000);
      navigator.serviceWorker.addEventListener('message', e => { clearTimeout(to); res(e.data); });
      navigator.serviceWorker.controller.postMessage('ping');
    });

    // ── Push ──
    out.pushInWindow = 'PushManager' in window;
    const sub = await readyReg.pushManager.subscribe({userVisibleOnly:true});
    out.pushEndpoint = typeof sub.endpoint === 'string' && sub.endpoint.indexOf('https://') === 0;
    out.p256len = new Uint8Array(sub.getKey('p256dh')).length;
    out.authlen = new Uint8Array(sub.getKey('auth')).length;
    out.pushJSON = !!(sub.toJSON().keys && sub.toJSON().keys.p256dh);
    out.pushPermState = await readyReg.pushManager.permissionState();
    out.getSub = !!(await readyReg.pushManager.getSubscription());

    // ── Geolocation ──
    out.geo = await new Promise(res => {
      const to = setTimeout(()=>res('TIMEOUT'), 10000);
      navigator.geolocation.getCurrentPosition(
        p => { clearTimeout(to); res({lat: p.coords.latitude, lon: p.coords.longitude}); },
        e => { clearTimeout(to); res('ERR:' + e.code + ':' + e.message); }
      );
    });
  } catch (e) { out.FATAL = String(e && e.stack || e); }
  return out;
}
"""

def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(
            geolocation={"latitude": 52.5, "longitude": 13.4},
            permissions=["geolocation"],
        )
        page = ctx.new_page()
        page.on("console", lambda m: None)
        page.goto(GUST)
        page.wait_for_timeout(1000)
        # wait for WISP/libcurl init, then navigate
        page.fill("#url", "https://example.com")
        page.press("#url", "Enter")

        # find the proxied blob frame running the runtime
        frame = None
        deadline = time.time() + 90
        while time.time() < deadline:
            for f in page.frames:
                if f == page.main_frame: continue
                try:
                    if f.evaluate("() => !!window.__P && document.readyState !== 'loading' && !!document.body"):
                        frame = f; break
                except Exception: pass
            if frame: break
            time.sleep(1)
        if not frame:
            print("FAIL: proxied frame never appeared (WISP down?)"); sys.exit(1)

        res = frame.evaluate(FRAME_TESTS)
        print(json.dumps(res, indent=2))

        # parent jar persistence (debounced 300ms)
        page.wait_for_timeout(800)
        jar = page.evaluate("""() => {
            for (let i = 0; i < localStorage.length; i++) {
                const k = localStorage.key(i);
                if (k && k.endsWith('gust:cookies:v1')) return localStorage.getItem(k);
            }
            return null;
        }""")
        jar_ok = bool(jar and 'gusttest' in jar)
        print("parent jar persisted:", jar_ok)

        checks = {
            "cookieRead": res.get("cookieRead") is True,
            "jarPersist": jar_ok,
            "cacheMatch": res.get("cacheMatch") is True,
            "notifGranted": res.get("notifPerm") == "granted" and res.get("notifReq") == "granted",
            "notifNew": res.get("notifNew") is True,
            "permQuery": res.get("permNotif") == "granted" and res.get("permGeo") == "granted",
            "swReady": res.get("ready") is True and res.get("regScope") is True,
            "swController": res.get("controller") is True and res.get("ctrlState") == "activated",
            "swMsgRoundtrip": res.get("swMsg") == "pong:hi",
            "swGetReg": res.get("getReg") is True,
            "push": res.get("pushEndpoint") is True and res.get("p256len") == 65 and res.get("authlen") == 16
                    and res.get("pushJSON") is True and res.get("pushPermState") == "granted" and res.get("getSub") is True,
            "geo": isinstance(res.get("geo"), dict) and abs(res["geo"]["lat"] - 52.5) < 0.01,
        }
        failed = [k for k, v in checks.items() if not v]
        for k, v in checks.items():
            print(("PASS " if v else "FAIL ") + k)
        browser.close()
        if failed:
            print("\nFAILED:", failed); sys.exit(1)
        print("\nALL PASS")

if __name__ == "__main__":
    main()
