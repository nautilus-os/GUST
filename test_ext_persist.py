#!/usr/bin/env python3
"""Extensions survive relaunch: fixed IDB name + orphan migration."""
import os, sys, tempfile
from playwright.sync_api import sync_playwright

GUST = "file:///home/lane/GUST/index.html"
PROFILE = os.path.join(tempfile.gettempdir(), "gust-ext-test")

SEED_ORPHAN = """async () => {
  // simulate a pre-fix install stranded in a per-instance DB
  const db = await new Promise((res, rej) => {
    const r = indexedDB.open('gi_oldinstance123_gust_extensions', 1);
    r.onupgradeneeded = () => {
      r.result.createObjectStore('extensions', { keyPath: 'id' });
      r.result.createObjectStore('files');
      r.result.createObjectStore('storage');
    };
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
  await new Promise((res, rej) => {
    const tx = db.transaction('extensions', 'readwrite');
    tx.objectStore('extensions').put({ id: 'orphanext', enabled: true, installedAt: 1,
      manifest: { name: 'OrphanTheme', version: '1', theme: { colors: { frame: [20, 30, 40] } } } });
    tx.oncomplete = res; tx.onerror = () => rej(tx.error);
  });
  db.close();
  return 'seeded';
}"""

CHECK = """async () => {
  const out = {};
  const db = await new Promise((res, rej) => {
    const r = indexedDB.open('gust_extensions', 1);
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
  out.rows = await new Promise(res => {
    try { const q = db.transaction('extensions').objectStore('extensions').getAll();
      q.onsuccess = () => res(q.result.map(x => x.id)); q.onerror = () => res('ERR'); }
    catch(e) { res('ERR:'+e.message); }
  });
  db.close();
  out.orphanDbs = indexedDB.databases ? (await indexedDB.databases()).map(d=>d.name).filter(n=>n&&n.endsWith('_gust_extensions')&&n!=='gust_extensions') : 'n/a';
  out.themeApplied = !!document.getElementById('gustThemeStyles') && document.getElementById('gustThemeStyles').textContent.includes('rgb(20,30,40)');
  return out;
}"""

def boot(pw, js_list):
    ctx = pw.chromium.launch_persistent_context(PROFILE, headless=True, args=["--no-sandbox"])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(GUST)
    page.wait_for_timeout(2500)  # let GustExt.init run (incl. migration)
    out = [page.evaluate(js) for js in js_list]
    page.wait_for_timeout(500)
    ctx.close()
    return out

with sync_playwright() as pw:
    # run 1: seed an orphan pre-fix DB (GUST also runs, opening the fixed DB)
    r1 = boot(pw, [SEED_ORPHAN])
    print("run1:", r1)
    # run 2: migration should sweep the orphan into the fixed DB and apply the theme
    (r2,) = boot(pw, [CHECK])
    print("run2:", r2)
    ok_migrated = isinstance(r2["rows"], list) and "orphanext" in r2["rows"]
    ok_swept = r2["orphanDbs"] == [] or r2["orphanDbs"] == "n/a"
    # run 3: still there on a third fresh launch + theme reapplied at boot
    (r3,) = boot(pw, [CHECK])
    print("run3:", r3)
    ok_persist = isinstance(r3["rows"], list) and "orphanext" in r3["rows"]
    ok_theme = r3["themeApplied"] is True
    for name, ok in [("migrate", ok_migrated), ("orphan-swept", ok_swept), ("persist", ok_persist), ("theme-reapplied", ok_theme)]:
        print(("PASS " if ok else "FAIL ") + name)
    sys.exit(0 if all([ok_migrated, ok_swept, ok_persist, ok_theme]) else 1)
