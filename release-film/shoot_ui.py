#!/usr/bin/env python3
"""Capture the REAL GUST UI states. Each mask = fresh load with skin preset in localStorage."""
import os
from playwright.sync_api import sync_playwright

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui")
os.makedirs(OUT, exist_ok=True)
GUST = "file:///home/lane/GUST/index.html"

def page_with(p, skin=None, extra=""):
    b = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1920, "height": 1080})
    init = "try{localStorage.setItem('gust:v4-announce:seen:v1','1');"
    if skin:
        init += f"localStorage.setItem('gust:skin:v1','{skin}');"
    init += extra + "}catch(e){}"
    ctx.add_init_script(init)
    pg = ctx.new_page()
    pg.goto(GUST, wait_until="domcontentloaded")
    pg.wait_for_timeout(5000)
    return b, pg

with sync_playwright() as p:
    # default new tab
    b, pg = page_with(p)
    pg.screenshot(path=f"{OUT}/01-newtab-gust.png"); print("newtab")
    # skins settings grid (default skin, open settings)
    pg.click("#settingsBtn"); pg.wait_for_timeout(600)
    pg.click('.settings-nav-item[data-section="skins"]'); pg.wait_for_timeout(800)
    pg.screenshot(path=f"{OUT}/02-settings-skins.png"); print("skins grid")
    pg.evaluate("document.getElementById('plusStudioCard')?.scrollIntoView({block:'center'})")
    pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/07-gustplus-settings.png"); print("plus settings")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
    # extensions popup on default skin
    try:
        pg.click("#extPuzzleBtn", timeout=3000); pg.wait_for_timeout(800)
        pg.screenshot(path=f"{OUT}/09-ext-popup.png"); print("ext popup")
    except Exception as e:
        print("ext fail", e)
    # discord
    pg.evaluate("""() => { const u=document.getElementById('url'); u.focus(); u.value='gust://discord';
        u.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); }""")
    pg.wait_for_timeout(3500)
    pg.screenshot(path=f"{OUT}/10-discord.png"); print("discord")
    b.close()

    # each mask: fresh load, apply via the real settings tile, Escape to its NTP
    for skin, name in [("chrome","03-mask-chrome"), ("firefox","04-mask-firefox"),
                       ("brave","05-mask-brave"), ("operagx","06-mask-operagx"),
                       ("plus","08-gustplus-ntp")]:
        b, pg = page_with(p)
        pg.click("#settingsBtn"); pg.wait_for_timeout(600)
        pg.click('.settings-nav-item[data-section="skins"]'); pg.wait_for_timeout(600)
        pg.evaluate(f"document.querySelector('.skin-tile[data-skinval=\"{skin}\"]').click()")
        pg.wait_for_timeout(1000)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        # navigate to the mask's own new-tab page (the iconic look)
        pg.evaluate("""() => { const u=document.getElementById('url'); u.focus(); u.value='gust://newtab';
            u.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); }""")
        pg.wait_for_timeout(2200)   # let mask NTP (wallpaper fetch over WISP) settle
        pg.screenshot(path=f"{OUT}/{name}.png"); print(name)
        b.close()
print("done")
