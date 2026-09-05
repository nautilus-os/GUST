#!/usr/bin/env python3
"""Repro: navigate tab1 to a heavy page, open a new tab mid-load; when tab1's load
finishes it must NOT hijack the new tab."""
import time, sys
from playwright.sync_api import sync_playwright
GUST="file:///home/lane/GUST/index.html"
HEAVY="https://en.wikipedia.org/wiki/Computer"
def any_frame_has(page, needle):
    for f in page.frames:
        if f==page.main_frame: continue
        try:
            if needle in (f.evaluate("()=>document.body?document.body.innerText.slice(0,400):''") or ''): return True
        except: pass
    return False
with sync_playwright() as pw:
    b=pw.chromium.launch(headless=True,args=["--no-sandbox"])
    page=b.new_context().new_page()
    page.goto(GUST); page.wait_for_timeout(1200)
    try: page.wait_for_function("()=>!document.querySelector('.boot-bench')",timeout=45000)
    except: pass
    try: page.click("#v4Close",timeout=3000)
    except: pass
    # start heavy nav on tab 1
    page.fill("#url",HEAVY); page.press("#url","Enter")
    # wait until it's genuinely mid-load (overlay/status active), then open new tab
    t0=time.time(); opened=False
    while time.time()-t0<12:
        loading = page.evaluate("""()=>{const o=document.getElementById('overlay'); return o && !o.classList.contains('hidden');}""")
        if loading:
            page.wait_for_timeout(250)  # let the main doc fetch resolve, image-warm phase
            page.click("#newTab"); opened=True; break
        page.wait_for_timeout(150)
    if not opened:
        # fallback: open anyway
        page.click("#newTab")
    newtab_url_right_after = page.eval_on_selector("#url","e=>e.value")
    # let tab1 finish loading in the background
    page.wait_for_timeout(9000)
    state = page.evaluate("""()=>({
        url: document.getElementById('url').value,
        tabCount: document.querySelectorAll('.tab-strip .tab').length,
        newtabActive: !!(document.getElementById('newtab') && document.getElementById('newtab').classList.contains('active')),
        frameShown: (()=>{const f=document.getElementById('frame'); return f && getComputedStyle(f).display!=='none';})(),
    })""")
    frame_shows_wiki = any_frame_has(page, "Computer")
    print("url right after new tab:", newtab_url_right_after)
    print("final state:", state)
    print("a frame shows wiki content:", frame_shows_wiki)
    b.close()
    # PASS: the new (active) tab did NOT get hijacked to wikipedia
    url_ok = "wikipedia.org" not in (state["url"] or "")
    view_ok = state["newtabActive"] or not state["frameShown"]
    print("PASS no-url-hijack" if url_ok else "FAIL url hijacked to wiki")
    print("PASS newtab-view-intact" if view_ok else "FAIL new tab shows a page frame")
    sys.exit(0 if (url_ok and view_ok) else 1)
