#!/usr/bin/env python3
"""Theme ntp background shows through on non-Gust skins."""
import os, sys, tempfile
from playwright.sync_api import sync_playwright
GUST = "file:///home/lane/GUST/index.html"
PROFILE = os.path.join(tempfile.gettempdir(), "gust-theme-test")

SEED = """async () => {
  const db = await new Promise((res, rej) => {
    const r = indexedDB.open('gust_extensions', 1);
    r.onupgradeneeded = () => { r.result.createObjectStore('extensions', { keyPath: 'id' }); r.result.createObjectStore('files'); r.result.createObjectStore('storage'); };
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
  await new Promise((res, rej) => {
    const tx = db.transaction('extensions', 'readwrite');
    tx.objectStore('extensions').put({ id: 'bgtheme', enabled: true, installedAt: 1,
      manifest: { name: 'BgTheme', version: '1', theme: { colors: { frame: [1,2,3], ntp_background: [200, 30, 60] } } } });
    tx.oncomplete = res; tx.onerror = () => rej(tx.error);
  });
  db.close(); return 'ok';
}"""

CHECK = """(skin) => {
  const st = document.getElementById('gustThemeStyles');
  const out = { hasStyle: !!st, hasClear: !!st && st.textContent.includes('.cntp, .fntp, .gntp, .bntp{background:transparent') };
  const ntbg = document.querySelector('#newtab .nt-bg');
  out.ntBgColor = ntbg ? getComputedStyle(ntbg).backgroundColor : null;
  const cntp = document.querySelector('.cntp');
  out.cntpBg = cntp ? getComputedStyle(cntp).backgroundColor : 'no-.cntp';
  return out;
}"""

with sync_playwright() as pw:
    ctx = pw.chromium.launch_persistent_context(PROFILE, headless=True, args=["--no-sandbox"])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(GUST); page.wait_for_timeout(1500)
    page.evaluate(SEED)
    # persist chrome skin choice for next boot (raw key: skin module uses ls wrapper — set via instance prefix)
    page.evaluate("""() => {
        const inst = window._sessionInstId || sessionStorage.getItem('__gust_inst__');
        localStorage.setItem(inst + ':gust:skin:v1', 'chrome');
    }""")
    page.reload(); page.wait_for_timeout(3000)
    res = page.evaluate(CHECK, "chrome")
    print(res)
    skin = page.evaluate("() => document.documentElement.dataset.skin || document.body.dataset.skin || '(none)'")
    print("active skin:", skin)
    ctx.close()
    checks = {
        "themeStyleInjected": res["hasStyle"],
        "clearRulePresent": res["hasClear"],
        "ntBgHasThemeColor": res["ntBgColor"] == "rgb(200, 30, 60)",
        "cntpTransparent": res["cntpBg"] in ("rgba(0, 0, 0, 0)", "transparent"),
    }
    for k, v in checks.items(): print(("PASS " if v else "FAIL ") + k)
    sys.exit(0 if all(checks.values()) else 1)
