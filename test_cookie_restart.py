#!/usr/bin/env python3
"""Cookie persistence across GUST restarts: set in run 1, expect seeded document.cookie in run 2."""
import sys, time, tempfile, os
from playwright.sync_api import sync_playwright

GUST = "file:///home/lane/GUST/index.html"
PROFILE = os.path.join(tempfile.gettempdir(), "gust-cookie-test-profile")

def visit(pw, js):
    ctx = pw.chromium.launch_persistent_context(PROFILE, headless=True, args=["--no-sandbox"])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(GUST)
    page.wait_for_timeout(1000)
    page.fill("#url", "https://example.com")
    page.press("#url", "Enter")
    frame = None
    deadline = time.time() + 90
    while time.time() < deadline:
        for f in page.frames:
            if f == page.main_frame: continue
            try:
                if f.evaluate("() => !!window.__P && !!document.body"):
                    frame = f; break
            except Exception: pass
        if frame: break
        time.sleep(1)
    if not frame:
        print("FAIL: no proxied frame"); ctx.close(); sys.exit(1)
    out = frame.evaluate(js)
    page.wait_for_timeout(800)  # let the debounced jar save flush
    ctx.close()
    return out

with sync_playwright() as pw:
    r1 = visit(pw, "() => { document.cookie = 'restartprobe=xyz9; path=/; max-age=86400'; return document.cookie; }")
    print("run1 set:", r1)
    r2 = visit(pw, "() => document.cookie")
    print("run2 read:", r2)
    ok = "restartprobe=xyz9" in r2
    print("PASS restart-persist" if ok else "FAIL restart-persist")
    sys.exit(0 if ok else 1)
