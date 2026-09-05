import os, tempfile, time
from playwright.sync_api import sync_playwright
GUST="file:///home/lane/GUST/index.html"
P=os.path.join(tempfile.gettempdir(),"gust-gateskip")
def splash_seen(page, secs=8):
    t0=time.time()
    while time.time()-t0<secs:
        if page.evaluate("()=>!!document.querySelector('.boot-bench')"): return True
        time.sleep(0.05)
    return False
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context(P,headless=True,args=["--no-sandbox"])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(GUST)
    first=splash_seen(page)
    page.wait_for_function("()=>!document.querySelector('.boot-bench')",timeout=90000)
    page.fill('#url','example.com'); page.press('#url','Enter')
    page.wait_for_timeout(6000)
    page.reload()
    second=splash_seen(page)
    page.wait_for_timeout(9000)
    restored=page.evaluate("()=>document.querySelector('#url').value")
    marker=page.evaluate("()=>{for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&k.endsWith('gust:bootloading:v1'))return localStorage.getItem(k);}return null}")
    # simulate a crash mid-restore: marker left set for the restored url
    page.evaluate("""(u)=>{for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&k.endsWith('gust:tabs:v1')){}} const pfx=sessionStorage.getItem('__gust_inst__')+':'; localStorage.setItem(pfx+'gust:bootloading:v1', u);}""", restored)
    page.reload()
    page.wait_for_timeout(6000)
    ntActive=page.evaluate("()=>({nt:!!document.querySelector('#newtab.active'),url:document.querySelector('#url').value})")
    ctx.close()
    checks={"splashOnFirstBoot":first,"noSplashOnReload":not second,"restoredUrl":restored.startswith("https://example.com"),
            "markerClearedAfterLoad":marker is None, "crashLoopBroken":ntActive["nt"] and ntActive["url"].startswith("https://example.com")}
    print(checks, "marker:",marker,"after:",ntActive)
    print("ALL PASS" if all(checks.values()) else "FAIL")
