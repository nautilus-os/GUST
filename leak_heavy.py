#!/usr/bin/env python3
"""Validate: many heavy tabs stay bounded (LRU cap frees warm blobs); close frees."""
import time
from playwright.sync_api import sync_playwright
GUST = "file:///home/lane/GUST/index.html"
HEAVY = "https://en.wikipedia.org/wiki/Main_Page"

INSTR = """() => { if (window.__li) return; window.__li={c:0,r:0,live:new Set()};
  const oc=URL.createObjectURL.bind(URL), orv=URL.revokeObjectURL.bind(URL);
  URL.createObjectURL=b=>{const u=oc(b);window.__li.c++;window.__li.live.add(u);return u;};
  URL.revokeObjectURL=u=>{window.__li.r++;window.__li.live.delete(u);return orv(u);}; }"""
STATS = """() => { const li=window.__li||{c:0,r:0,live:new Set()};
  const m=performance.memory?performance.memory.usedJSHeapSize:0;
  return {c:li.c,r:li.r,live:li.live.size,heapMB:+(m/1048576).toFixed(1),
          tabEls:document.querySelectorAll('.tab-strip .tab').length}; }"""

def wait_loaded(page, to=30):
    t0=time.time()
    while time.time()-t0<to:
        for f in page.frames:
            if f==page.main_frame: continue
            try:
                if f.evaluate("()=>!!window.__P && document.body && document.body.innerText.length>800"): return True
            except: pass
        time.sleep(0.4)
    return False

with sync_playwright() as pw:
    b=pw.chromium.launch(headless=True,args=["--no-sandbox","--js-flags=--expose-gc"])
    page=b.new_context().new_page()
    page.goto(GUST); page.wait_for_timeout(1200); page.evaluate(INSTR)
    try: page.wait_for_function("()=>!document.querySelector('.boot-bench')",timeout=40000)
    except: pass
    try: page.click("#v4Close",timeout=3000)
    except: pass
    page.fill("#url",HEAVY); page.press("#url","Enter"); wait_loaded(page)
    print("after 1st heavy load:", page.evaluate(STATS))
    # open 12 heavy tabs (> MAX_WARM_TABS=8) — warm blobs must stay capped
    for i in range(12):
        page.click("#newTab"); page.wait_for_timeout(200)
        page.fill("#url",HEAVY); page.press("#url","Enter"); wait_loaded(page); page.wait_for_timeout(120)
    s=page.evaluate(STATS)
    warm=page.evaluate("()=>({live:window.__li.live.size})")
    print("after opening 12 heavy tabs:", s)
    # live blobs should be capped around MAX_WARM_TABS(8)+active+overhead, NOT ~13
    print("live blobs (expect <= ~10, capped):", s['live'])
    # close all extra tabs
    while len(page.query_selector_all(".tab-strip .tab"))>1:
        cs=page.query_selector_all(".tab-strip .tab .tab-close")
        if not cs: break
        cs[-1].click(); page.wait_for_timeout(180)
    page.wait_for_timeout(1500)
    s2=page.evaluate(STATS)
    print("after closing all extra tabs:", s2)
    b.close()
    ok_cap = s['live'] <= 11
    ok_close = s2['live'] <= 4 and s2['tabEls']==1
    print("PASS lru-cap" if ok_cap else "FAIL lru-cap (live=%d)"%s['live'])
    print("PASS close-frees" if ok_close else "FAIL close-frees (live=%d tabs=%d)"%(s2['live'],s2['tabEls']))
    import sys; sys.exit(0 if (ok_cap and ok_close) else 1)
