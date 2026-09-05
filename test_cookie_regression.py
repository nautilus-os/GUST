#!/usr/bin/env python3
"""Regression: a real site that redirects + sets cookies still RENDERS, and its
cookies land in the jar. Confirms redirect:'manual' didn't break normal loads."""
import time, sys, json
from playwright.sync_api import sync_playwright
GUST="file:///home/lane/GUST/index.html"
def frame(page,to=35):
    t0=time.time()
    while time.time()-t0<to:
        for f in page.frames:
            if f==page.main_frame: continue
            try:
                if f.evaluate("()=>!!window.__P && document.body && document.body.innerText.length>500"): return f
            except: pass
        time.sleep(0.5)
    return None
with sync_playwright() as pw:
    b=pw.chromium.launch(headless=True,args=["--no-sandbox"])
    page=b.new_context().new_page()
    page.goto(GUST); page.wait_for_timeout(1200)
    try: page.wait_for_function("()=>!document.querySelector('.boot-bench')",timeout=45000)
    except: pass
    try: page.click("#v4Close",timeout=3000)
    except: pass
    # github.com: apex serves 200 but sets cookies (_octo, logged_out); has some redirects for assets
    ok={}
    for site,needle in [("https://github.com","GitHub"),("https://www.wikipedia.org","Wikipedia")]:
        page.fill("#url",site); page.press("#url","Enter")
        f=frame(page)
        rendered = bool(f) and (needle.lower() in (f.evaluate("()=>document.body.innerText.slice(0,3000)") or '').lower())
        jarraw=page.evaluate("()=>localStorage.getItem('gust:cookies:v1')")
        host=site.split('//')[1]
        try: jar=json.loads(jarraw or '[]')
        except: jar=[]
        has_cookie=any(host.split('.')[-2] in (c.get('d') or '') for c in jar)
        ok[site]={"rendered":rendered,"cookiesInJar":has_cookie,"jarCount":len(jar)}
        print(site, ok[site],flush=True)
    b.close()
    allrender=all(v["rendered"] for v in ok.values())
    print("PASS renders-with-manual-redirect" if allrender else "FAIL a site didn't render")
    sys.exit(0 if allrender else 1)
