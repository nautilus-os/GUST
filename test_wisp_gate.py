#!/usr/bin/env python3
"""gx-control multi-WISP card + boot gate + default-on (observable state only)."""
import os, sys, tempfile, time
from playwright.sync_api import sync_playwright
GUST = "file:///home/lane/GUST/index.html"
PROFILE = os.path.join(tempfile.gettempdir(), "gust-wisp-test")

def lsget(page, suffix):
    return page.evaluate("""(sfx) => { for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i); if(k&&k.endsWith(sfx)) return localStorage.getItem(k);} return null; }""", suffix)

with sync_playwright() as pw:
    ctx = pw.chromium.launch_persistent_context(PROFILE, headless=True, args=["--no-sandbox"])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(GUST)
    splash_seen = False; t0 = time.time()
    while time.time() - t0 < 8:
        if page.evaluate("() => !!document.querySelector('.boot-bench')"): splash_seen = True; break
        time.sleep(0.05)
    print("boot splash appeared:", splash_seen)
    logo = splash_seen and page.evaluate("() => !!document.querySelector('.boot-bench .boot-bench-logo i.fa-wind') && !!document.querySelector('.boot-bench .spinner')")
    print("splash logo+spinner:", logo)
    page.wait_for_function("() => !document.querySelector('.boot-bench')", timeout=40000)
    print("gate cleared")
    # default-on: key unset (fresh) => on
    poolKey = lsget(page, 'gust:wisp:poolmode:v1')
    print("poolmode key after fresh boot:", poolKey)

    page.fill('#url','gust://gx-control'); page.press('#url','Enter')
    page.wait_for_timeout(1200)
    card = page.evaluate("""() => {
        const sw = document.querySelector('#gxcWispSw');
        const rows = [...document.querySelectorAll('#gxcWisp .gxc-wisprow')];
        const tested = rows.filter(r => !r.querySelector('.gxc-wisplat') || r.querySelector('.gxc-wisplat').textContent !== 'not tested').length;
        return { hasSwitch: !!sw, switchOn: sw ? sw.classList.contains('on') : null,
                 rowCount: rows.length, tested,
                 hasBench: !!document.querySelector('#gxcWispBench'),
                 live: document.querySelector('#gxcWisp').innerHTML.includes('LIVE') };
    }""")
    print("gx card:", card)
    page.evaluate("() => document.querySelector('#gxcWispSw').click()")
    page.wait_for_timeout(200)
    after = page.evaluate("""() => ({ swOn: document.querySelector('#gxcWispSw').classList.contains('on'),
        settingsMirror: document.querySelector('#settingsPoolModeSwitch') ? document.querySelector('#settingsPoolModeSwitch').classList.contains('on') : 'n/a' })""")
    afterKey = lsget(page, 'gust:wisp:poolmode:v1')
    print("after toggle off:", after, "key:", afterKey)
    ctx.close()
    checks = {
        "bootSplash": splash_seen,
        "splashLogoSpinner": logo is True,
        "poolDefaultOn": poolKey in (None, '1'),
        "cardSwitchOn": card["hasSwitch"] and card["switchOn"] is True,
        "cardRows": card["rowCount"] > 1,
        "benchmarkDone": card["tested"] == card["rowCount"] and card["rowCount"] > 1,
        "liveMarked": card["live"] is True,
        "cardBench": card["hasBench"],
        "toggleOffPersists": afterKey == "0" and after["swOn"] is False,
    }
    for k,v in checks.items(): print(("PASS " if v else "FAIL ")+k)
    sys.exit(0 if all(checks.values()) else 1)
