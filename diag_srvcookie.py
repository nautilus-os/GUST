#!/usr/bin/env python3
"""Server Set-Cookie capture (redirect:'manual' + raw_headers). Loads several
Set-Cookie endpoints, dumps the parent jar + a re-request echo. General, not per-site."""
import time, sys
from playwright.sync_api import sync_playwright
GUST="file:///home/lane/GUST/index.html"
def frame(page,to=30):
    t0=time.time()
    while time.time()-t0<to:
        for f in page.frames:
            if f==page.main_frame: continue
            try:
                if f.evaluate("()=>!!window.__P && !!document.body && !!document.body.firstChild"): return f
            except: pass
        time.sleep(0.5)
    return None
def nav(page,url):
    page.fill("#url",url); page.press("#url","Enter"); return frame(page)
def jar(page):
    j=page.evaluate("()=>localStorage.getItem('gust:cookies:v1')"); return j
with sync_playwright() as pw:
    b=pw.chromium.launch(headless=True,args=["--no-sandbox"])
    page=b.new_context().new_page()
    page.goto(GUST); page.wait_for_timeout(1200)
    try: page.wait_for_function("()=>!document.querySelector('.boot-bench')",timeout=45000)
    except: pass
    try: page.click("#v4Close",timeout=3000)
    except: pass

    # endpoint A: postman-echo (200 + Set-Cookie)
    print(">>> postman-echo set stest=srv123",flush=True)
    f=nav(page,"https://postman-echo.com/cookies/set?stest=srv123")
    page.wait_for_timeout(700)
    print("  frame:",bool(f),"jar:",jar(page),flush=True)
    if f: print("  doc.cookie:", f.evaluate("()=>document.cookie"),flush=True)
    print(">>> postman-echo /cookies echo (jar should attach stest)",flush=True)
    f=nav(page,"https://postman-echo.com/cookies")
    if f: print("  echo body:", f.evaluate("()=>document.body.innerText.slice(0,200)").replace(chr(10),' '),flush=True)

    # endpoint B: httpbin (302 redirect + Set-Cookie) — retry once if 503
    for attempt in range(2):
        print(f">>> httpbin set gtest=9876 (redirect) attempt {attempt+1}",flush=True)
        f=nav(page,"https://httpbin.org/cookies/set/gtest/9876")
        page.wait_for_timeout(700)
        body = f.evaluate("()=>document.body.innerText.slice(0,120)") if f else ""
        print("  jar:",jar(page),flush=True)
        print("  landing:",body.replace(chr(10),' ')[:120],flush=True)
        if '503' not in body: break
        page.wait_for_timeout(1500)
    b.close()
