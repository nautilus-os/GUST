#!/usr/bin/env python3
"""GUST test driver.

Launches vanilla Chromium (--no-sandbox ONLY -- --disable-web-security makes the
child frame file:// instead of opaque and gives false passes on the whole proxy
layer, see gust-testing-needs-vanilla-chrome), opens index.html from file://,
optionally navigates, screenshots, and reports every http(s) request the BROWSER
made.  Anything Chromium fetches itself is by definition not through WISP, so the
leak count is the primary number this project is judged on.

  ./run.sh                          boot only
  ./run.sh https://example.com      boot + navigate
  ./run.sh --mask zen               boot, switch skin, screenshot
  ./run.sh --all                    the whole compatibility list
"""
import argparse, json, os, pathlib, re, sys, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
APP = (ROOT / "index.html").as_uri()
SHOTS = ROOT / "shots"

SITES = [
    ("example",    "https://example.com"),
    ("wikipedia",  "https://www.wikipedia.org"),
    ("hn",         "https://news.ycombinator.com"),
    ("github",     "https://github.com/torvalds/linux"),
    ("ddg",        "https://duckduckgo.com"),
    ("google",     "https://www.google.com/search?q=gust+browser"),
    ("reddit",     "https://www.reddit.com"),
    ("youtube",    "https://www.youtube.com"),
    ("discord",    "https://discord.com"),
    ("nextjs",     "https://nextjs.org"),
    ("vite",       "https://vite.dev"),
]
MASKS = ["gust", "chrome", "firefox", "brave", "operagx", "zen", "plus"]


class Run:
    def __init__(self, headed=False, slow=0):
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(headless=not headed, args=["--no-sandbox"], slow_mo=slow)
        self.ctx = self.browser.new_context(viewport={"width": 1440, "height": 900})
        self.leaks = []
        self.ctx.on("request", self._req)
        self.page = None

    def _req(self, r):
        if r.url.startswith("http://") or r.url.startswith("https://"):
            self.leaks.append((r.url, r.resource_type, (r.frame.url if r.frame else "?")[:60]))

    def boot(self, wait=12000):
        # new_page(), not reload(): a fresh tab is the only way the storage-identity
        # bug reproduces (test_bootloop.py missed it for exactly this reason).
        self.page = self.ctx.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)[:200]))
        t0 = time.time()
        self.page.goto(APP)
        try:
            self.page.wait_for_function("window.__gustBooted === true", timeout=wait)
        except Exception:
            pass
        # The v4 announce modal covers the UI on a fresh profile; dismiss it so
        # screenshots show the app.
        for sel in ("#v4Close", "#v4Overlay .v4-close", "[id*=announce] .close"):
            try:
                if self.page.is_visible(sel, timeout=300):
                    self.page.click(sel)
                    break
            except Exception:
                pass
        self.page.wait_for_timeout(400)
        return time.time() - t0

    def nav(self, url, wait=45000):
        self.page.evaluate("u => window.__gustGo(u)", url)
        t0 = time.time()
        try:
            self.page.wait_for_function(
                "() => { const s = document.getElementById('titlebarStatusLabel');"
                " return s && !/pending|Loading/i.test(s.textContent); }", timeout=wait)
        except Exception:
            pass
        self.page.wait_for_timeout(2500)
        return time.time() - t0

    def content_frame(self):
        for f in self.page.frames:
            if f is not self.page.main_frame and (f.url.startswith("blob:") or f.url.startswith("data:")):
                return f
        return None

    def frame_text(self, n=400):
        f = self.content_frame()
        if not f:
            return "<no content frame>"
        try:
            return f.evaluate("() => (document.body && document.body.innerText || '').replace(/\\s+/g,' ').slice(0, %d)" % n)
        except Exception as e:
            return "<unreadable: %s>" % str(e)[:60]

    def shot(self, name):
        SHOTS.mkdir(exist_ok=True)
        p = SHOTS / (name + ".png")
        self.page.screenshot(path=str(p))
        return p

    def close(self):
        self.browser.close()
        self.pw.stop()


def report_leaks(leaks):
    print(f"\nLEAKS: {len(leaks)}")
    for url, kind, frame in leaks:
        print(f"  [{kind}] {url[:110]}")
        print(f"        from {frame}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url", nargs="?")
    ap.add_argument("--mask")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--masks", action="store_true")
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--shot", default="boot")
    ap.add_argument("--text", action="store_true", help="dump frame innerText")
    a = ap.parse_args()

    r = Run(headed=a.headed)
    rc = 0
    try:
        t = r.boot()
        print(f"boot: {t:.1f}s  errors={len(r.errors)}")
        for e in r.errors[:5]:
            print("  ! " + e)
        if a.masks:
            for m in MASKS:
                r.page.evaluate("m => window.__gustSkin(m)", m)
                r.page.wait_for_timeout(900)
                print("mask", m, "->", r.shot("mask-" + m))
        elif a.all:
            for name, url in SITES:
                before = len(r.leaks)
                try:
                    d = r.nav(url)
                    txt = r.frame_text(120)
                    r.shot("site-" + name)
                except Exception as e:
                    print(f"{name:10s} CRASHED: {str(e)[:70]}")
                    r.page.close()
                    r.boot()
                    continue
                print(f"{name:10s} {d:5.1f}s  leaks+{len(r.leaks)-before:3d}  {txt!r:.130}")
        elif a.url:
            if a.mask:
                r.page.evaluate("m => window.__gustSkin(m)", a.mask)
                r.page.wait_for_timeout(600)
            d = r.nav(a.url)
            print(f"nav: {d:.1f}s")
            if a.text:
                print(r.frame_text(1200))
            print("shot:", r.shot(a.shot))
        elif a.mask:
            r.page.evaluate("m => window.__gustSkin(m)", a.mask)
            r.page.wait_for_timeout(900)
            print("shot:", r.shot("mask-" + a.mask))
        else:
            print("shot:", r.shot(a.shot))

        report_leaks(r.leaks)
        rc = 1 if r.leaks else 0
    finally:
        r.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
