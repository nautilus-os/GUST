#!/usr/bin/env python3
"""Render film.html frame-by-frame via __seek(t) and screenshot each frame."""
import os, sys, time
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(BASE, "frames")
os.makedirs(FRAMES, exist_ok=True)
FPS = 30

t_start = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0     # resume support
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True,
                          args=["--no-sandbox", "--force-device-scale-factor=1",
                                "--hide-scrollbars", "--disable-lcd-text"])
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto("file://" + os.path.join(BASE, "film.html"))
    pg.wait_for_function("typeof window.__seek === 'function'")
    pg.evaluate("document.fonts.ready.then(()=>{})")
    pg.wait_for_timeout(600)
    dur = pg.evaluate("window.__DUR")
    total = int(dur * FPS)
    t0 = time.time()
    for i in range(int(t_start * FPS), total):
        pg.evaluate("t => window.__seek(t)", i / FPS)
        pg.screenshot(path=os.path.join(FRAMES, f"f{i:05d}.jpg"),
                      type="jpeg", quality=92)
        if i % 150 == 0:
            el = time.time() - t0
            print(f"frame {i}/{total}  ({el:.0f}s elapsed)", flush=True)
    b.close()
print(f"done: {total} frames @ {FPS}fps")
