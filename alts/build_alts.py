#!/usr/bin/env python3
"""
Build script to convert Wizsper (index.html) into every imaginable runnable format
inside alts/.

Usage:
    python3 alts/build_alts.py
"""

from __future__ import annotations

import base64
import gzip
import io
import json
import os
import plistlib
import struct
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
SRC_HTML = ROOT / "index.html"
ALTS_DIR = ROOT / "alts"


def make_xml_bootstrap_js(b64_gz: str) -> str:
    """JS that gunzips embedded Wizsper HTML and replaces the XML doc via blob: URL."""
    return (
        "(async()=>{"
        f'const b=atob("{b64_gz}");'
        "const u=new Uint8Array(b.length);"
        "for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);"
        'const d=new DecompressionStream("gzip");'
        "const w=d.writable.getWriter();w.write(u);w.close();"
        "const h=await new Response(d.readable).text();"
        'const url=URL.createObjectURL(new Blob([h],{type:"text/html;charset=utf-8"}));'
        "try{location.replace(url);}catch(e){"
        'const f=document.createElementNS("http://www.w3.org/1999/xhtml","iframe");'
        'f.src=url;f.style.cssText="position:fixed;inset:0;width:100vw;height:100vh;border:0;";'
        "document.documentElement.appendChild(f);}"
        "})();"
    )


def make_html_bootstrap_js(b64_gz: str, mode: str = "write") -> str:
    """JS that gunzips embedded Wizsper HTML and boots it via write, blob, or about:blank."""
    decode = (
        f'const b=atob("{b64_gz}");'
        "const u=new Uint8Array(b.length);"
        "for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);"
        'const d=new DecompressionStream("gzip");'
        "const w=d.writable.getWriter();w.write(u);w.close();"
        "const h=await new Response(d.readable).text();"
    )
    if mode == "write":
        return f"(async()=>{{{decode}document.open();document.write(h);document.close();}})();"
    if mode == "blob":
        return (
            f"(async()=>{{{decode}"
            'const url=URL.createObjectURL(new Blob([h],{type:"text/html;charset=utf-8"}));'
            "location.replace(url);})();"
        )
    if mode == "about_blank":
        return (
            f"(async()=>{{{decode}"
            'const win=window.open("about:blank","_blank");'
            "if(win){win.document.open();win.document.write(h);win.document.close();"
            'document.body.innerHTML="<p style=\\"font-family:sans-serif;color:#ccc;padding:24px\\">'
            'Wizsper opened in an about:blank tab. You can close this tab.</p>";}'
            "else{"
            'const btn=document.getElementById("launch");'
            'if(btn){btn.style.display="inline-block";btn.onclick=()=>{'
            'const w2=window.open("about:blank","_blank");'
            "if(w2){w2.document.open();w2.document.write(h);w2.document.close();}"
            "else{document.open();document.write(h);document.close();}};}"
            "}})();"
        )
    raise ValueError(f"Unknown mode: {mode}")


def make_compressed_html(b64_gz: str, title: str = "Wizsper Browser", mode: str = "write") -> str:
    js = make_html_bootstrap_js(b64_gz, mode=mode)
    extra_btn = ""
    if mode == "about_blank":
        extra_btn = (
            '<button id="launch" style="display:none;margin-top:16px;padding:12px 24px;'
            'font-size:15px;font-weight:600;border:none;border-radius:8px;background:#38bdf8;'
            'color:#000;cursor:pointer;">Launch Wizsper in about:blank</button>'
        )
    return (
        "<!doctype html>"
        '<html lang="en"><head><meta charset="utf-8">'
        f"<title>{title}</title>"
        '<style>html,body{margin:0;height:100%;background:#0b0e14;color:#e5e7eb;'
        "font-family:system-ui,sans-serif;display:grid;place-items:center;text-align:center;}</style>"
        f"</head><body><div><div>Launching Wizsper...</div>{extra_btn}</div>"
        f"<script>{js}</script></body></html>"
    )


def build_xml_formats(b64_gz: str) -> list[Path]:
    created: list[Path] = []
    js = make_xml_bootstrap_js(b64_gz)

    # 1. SVG (image/svg+xml)
    svg_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%" '
        'style="background:#0b0e14">\n'
        '  <text x="50%" y="50%" fill="#e5e7eb" font-family="system-ui,sans-serif" '
        'font-size="16" text-anchor="middle" dominant-baseline="middle">Launching Wizsper...</text>\n'
        f"  <script><![CDATA[{js}]]></script>\n"
        "</svg>\n"
    )
    svg_path = ALTS_DIR / "wizsper.svg"
    svg_path.write_text(svg_content, encoding="utf-8")
    created.append(svg_path)

    # 2. SVGZ (gzipped SVG)
    svgz_path = ALTS_DIR / "wizsper.svgz"
    svgz_path.write_bytes(gzip.compress(svg_content.encode("utf-8"), compresslevel=9))
    created.append(svgz_path)

    # 3. XML (generic XML with XHTML namespace)
    xml_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<wizsper xmlns="http://www.w3.org/1999/xhtml">\n'
        '  <head><title>Wizsper Browser</title></head>\n'
        '  <body style="margin:0;background:#0b0e14;color:#e5e7eb;font-family:system-ui,sans-serif;'
        'display:grid;place-items:center;height:100vh;">Launching Wizsper...\n'
        f"    <script><![CDATA[{js}]]></script>\n"
        "  </body>\n"
        "</wizsper>\n"
    )
    xml_path = ALTS_DIR / "wizsper.xml"
    xml_path.write_text(xml_content, encoding="utf-8")
    created.append(xml_path)

    # 4 & 5. XHTML & XHT
    xhtml_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" lang="en">\n'
        "  <head>\n"
        '    <meta charset="UTF-8" />\n'
        "    <title>Wizsper Browser</title>\n"
        "  </head>\n"
        '  <body style="margin:0;background:#0b0e14;color:#e5e7eb;font-family:system-ui,sans-serif;'
        'display:grid;place-items:center;height:100vh;">\n'
        "    <div>Launching Wizsper...</div>\n"
        f"    <script><![CDATA[{js}]]></script>\n"
        "  </body>\n"
        "</html>\n"
    )
    for ext in ("wizsper.xhtml", "wizsper.xht"):
        p = ALTS_DIR / ext
        p.write_text(xhtml_content, encoding="utf-8")
        created.append(p)

    # 6. MathML (.mml)
    mml_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<math xmlns="http://www.w3.org/1998/Math/MathML" display="block">\n'
        "  <mtext>Launching Wizsper...</mtext>\n"
        f'  <script xmlns="http://www.w3.org/1999/xhtml"><![CDATA[{js}]]></script>\n'
        "</math>\n"
    )
    mml_path = ALTS_DIR / "wizsper.mml"
    mml_path.write_text(mml_content, encoding="utf-8")
    created.append(mml_path)

    # 7. RSS 2.0 (.rss)
    rss_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        "    <title>Wizsper Browser</title>\n"
        "    <link>https://wizsper-browser.vercel.app</link>\n"
        "    <description>Wizsper self-contained browser proxy</description>\n"
        "    <item><title>Launch Wizsper</title><description>Launching...</description></item>\n"
        f'    <script xmlns="http://www.w3.org/1999/xhtml"><![CDATA[{js}]]></script>\n'
        "  </channel>\n"
        "</rss>\n"
    )
    rss_path = ALTS_DIR / "wizsper.rss"
    rss_path.write_text(rss_content, encoding="utf-8")
    created.append(rss_path)

    # 8. Atom 1.0 (.atom)
    atom_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom">\n'
        "  <title>Wizsper Browser</title>\n"
        "  <id>urn:wizsper:browser</id>\n"
        "  <updated>2026-01-01T00:00:00Z</updated>\n"
        f'  <script xmlns="http://www.w3.org/1999/xhtml"><![CDATA[{js}]]></script>\n'
        "</feed>\n"
    )
    atom_path = ALTS_DIR / "wizsper.atom"
    atom_path.write_text(atom_content, encoding="utf-8")
    created.append(atom_path)

    # Validate every XML document with ElementTree
    for p in (svg_path, xml_path, ALTS_DIR / "wizsper.xhtml", mml_path, rss_path, atom_path):
        ET.fromstring(p.read_bytes())

    return created


def build_html_variants(b64_gz: str) -> list[Path]:
    created: list[Path] = []
    compact_html = make_compressed_html(b64_gz, mode="write")

    for name in ("wizsper.htm", "wizsper.shtml", "wizsper-compact.html"):
        p = ALTS_DIR / name
        p.write_text(compact_html, encoding="utf-8")
        created.append(p)

    # Blob URL launcher
    p_blob = ALTS_DIR / "wizsper-blob-launcher.html"
    p_blob.write_text(make_compressed_html(b64_gz, mode="blob"), encoding="utf-8")
    created.append(p_blob)

    # about:blank cloaked launcher
    p_blank = ALTS_DIR / "wizsper-about-blank.html"
    p_blank.write_text(make_compressed_html(b64_gz, title="New Tab", mode="about_blank"), encoding="utf-8")
    created.append(p_blank)

    # Windows HTA (legacy Trident engine - included for completeness)
    hta_html = (
        '<!doctype html><html><head><meta charset="utf-8">'
        '<meta http-equiv="x-ua-compatible" content="ie=edge">'
        "<title>Wizsper Browser</title>"
        '<HTA:APPLICATION ID="Wizsper" APPLICATIONNAME="Wizsper Browser" '
        'BORDER="thick" CAPTION="yes" SHOWINTASKBAR="yes" SINGLEINSTANCE="yes" />'
        f"</head><body><script>{make_html_bootstrap_js(b64_gz, mode='write')}</script></body></html>"
    )
    p_hta = ALTS_DIR / "wizsper.hta"
    p_hta.write_text(hta_html, encoding="utf-8")
    created.append(p_hta)

    return created


def build_archives_and_packages(raw_html: bytes, b64_gz: str) -> list[Path]:
    created: list[Path] = []
    compact_html = make_compressed_html(b64_gz, mode="write").encode("utf-8")

    # 1. Safari .webarchive (binary plist)
    webarchive_obj = {
        "WebMainResource": {
            "WebResourceData": raw_html,
            "WebResourceFrameName": "",
            "WebResourceMIMEType": "text/html",
            "WebResourceTextEncodingName": "UTF-8",
            "WebResourceURL": "file:///wizsper.html",
        }
    }
    p_wa = ALTS_DIR / "wizsper.webarchive"
    p_wa.write_bytes(plistlib.dumps(webarchive_obj, fmt=plistlib.FMT_BINARY))
    created.append(p_wa)

    # 2. EPUB 3.0 (.epub)
    p_epub = ALTS_DIR / "wizsper.epub"
    epub_js = make_xml_bootstrap_js(b64_gz)
    epub_page = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!DOCTYPE html>\n"
        '<html xmlns="http://www.w3.org/1999/xhtml" lang="en">\n'
        "<head><meta charset=\"UTF-8\" /><title>Wizsper Browser</title></head>\n"
        '<body style="margin:0;background:#0b0e14;color:#e5e7eb;font-family:sans-serif;">\n'
        "<p>Launching Wizsper...</p>\n"
        f"<script><![CDATA[{epub_js}]]></script>\n"
        "</body></html>\n"
    )
    nav_xhtml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!DOCTYPE html>\n"
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">\n'
        "<head><title>Navigation</title></head>\n"
        '<body><nav epub:type="toc"><h1>Wizsper</h1><ol><li><a href="wizsper.xhtml">Wizsper Browser</a></li></ol></nav></body>\n'
        "</html>\n"
    )
    container_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        "  <rootfiles>\n"
        '    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>\n'
        "  </rootfiles>\n"
        "</container>\n"
    )
    content_opf = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">\n'
        '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        '    <dc:identifier id="uid">urn:uuid:wizsper-browser-epub</dc:identifier>\n'
        "    <dc:title>Wizsper Browser</dc:title>\n"
        "    <dc:language>en</dc:language>\n"
        '    <meta property="dcterms:modified">2026-01-01T00:00:00Z</meta>\n'
        "  </metadata>\n"
        "  <manifest>\n"
        '    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>\n'
        '    <item id="wizsper" href="wizsper.xhtml" media-type="application/xhtml+xml" properties="scripted"/>\n'
        "  </manifest>\n"
        '  <spine><itemref idref="wizsper"/></spine>\n'
        "</package>\n"
    )
    with zipfile.ZipFile(p_epub, "w") as zf:
        # EPUB spec requires mimetype to be first and uncompressed
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", content_opf, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/wizsper.xhtml", epub_page, compress_type=zipfile.ZIP_DEFLATED)
    created.append(p_epub)

    # 3. SCORM 1.2 LMS package (.scorm.zip)
    p_scorm = ALTS_DIR / "wizsper.scorm.zip"
    imsmanifest = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<manifest identifier="Wizsper_SCORM" version="1.0" '
        'xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2" '
        'xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2">\n'
        '  <organizations default="ORG1">\n'
        '    <organization identifier="ORG1">\n'
        "      <title>Wizsper Browser</title>\n"
        '      <item identifier="ITEM1" identifierref="RES1"><title>Wizsper</title></item>\n'
        "    </organization>\n"
        "  </organizations>\n"
        "  <resources>\n"
        '    <resource identifier="RES1" type="webcontent" adlcp:scormtype="sco" href="index.html">\n'
        '      <file href="index.html"/>\n'
        "    </resource>\n"
        "  </resources>\n"
        "</manifest>\n"
    )
    with zipfile.ZipFile(p_scorm, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr("imsmanifest.xml", imsmanifest)
        zf.writestr("index.html", raw_html)
    created.append(p_scorm)

    # 4. W3C Widget (.wgt)
    p_wgt = ALTS_DIR / "wizsper.wgt"
    wgt_config = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<widget xmlns="http://www.w3.org/ns/widgets" id="https://wizsper-browser.vercel.app" version="1.0">\n'
        "  <name>Wizsper Browser</name>\n"
        "  <description>Single-file web proxy browser</description>\n"
        '  <content src="index.html"/>\n'
        "</widget>\n"
    )
    with zipfile.ZipFile(p_wgt, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr("config.xml", wgt_config)
        zf.writestr("index.html", raw_html)
    created.append(p_wgt)

    # 5. NW.js app bundle (.nw)
    p_nw = ALTS_DIR / "wizsper.nw"
    nw_pkg = json.dumps(
        {
            "name": "wizsper-browser",
            "version": "1.0.0",
            "main": "index.html",
            "window": {"title": "Wizsper Browser", "width": 1280, "height": 800},
        },
        indent=2,
    )
    with zipfile.ZipFile(p_nw, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr("package.json", nw_pkg)
        zf.writestr("index.html", raw_html)
    created.append(p_nw)

    # 6. Browser Extension (unpacked dir + .xpi for Firefox + .zip for Chrome)
    ext_dir = ALTS_DIR / "wizsper-extension"
    ext_dir.mkdir(parents=True, exist_ok=True)
    ext_manifest = json.dumps(
        {
            "manifest_version": 3,
            "name": "Wizsper Browser",
            "version": "1.0.0",
            "description": "Launch Wizsper self-contained browser proxy in a new tab.",
            "action": {"default_title": "Open Wizsper"},
            "background": {"service_worker": "background.js", "scripts": ["background.js"]},
            "browser_specific_settings": {
                "gecko": {"id": "wizsper-browser@nautilus-labs.local"}
            },
        },
        indent=2,
    )
    ext_bg = (
        'const api = typeof browser !== "undefined" ? browser : chrome;\n'
        'api.action.onClicked.addListener(() => {\n'
        '  api.tabs.create({ url: api.runtime.getURL("index.html") });\n'
        "});\n"
    )
    (ext_dir / "manifest.json").write_text(ext_manifest, encoding="utf-8")
    (ext_dir / "background.js").write_text(ext_bg, encoding="utf-8")
    (ext_dir / "index.html").write_bytes(raw_html)
    created.append(ext_dir)

    p_xpi = ALTS_DIR / "wizsper.xpi"
    with zipfile.ZipFile(p_xpi, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr("manifest.json", ext_manifest)
        zf.writestr("background.js", ext_bg)
        zf.writestr("index.html", raw_html)
    created.append(p_xpi)

    # 7. MHTML (.mhtml) — valid RFC 2557 archive (note: Chromium disables JS in MHTML)
    boundary = "----=_Wizsper_MHTML_BOUNDARY_001"
    b64_compact = base64.b64encode(compact_html).decode("ascii")
    wrapped_b64 = "\r\n".join(b64_compact[i : i + 76] for i in range(0, len(b64_compact), 76))
    mhtml_content = (
        "From: <Saved by Wizsper>\r\n"
        "Subject: Wizsper Browser\r\n"
        "Date: Sat, 05 Dec 2026 00:00:00 +0000\r\n"
        "MIME-Version: 1.0\r\n"
        f'Content-Type: multipart/related; type="text/html"; boundary="{boundary}"\r\n'
        "\r\n"
        f"--{boundary}\r\n"
        'Content-Type: text/html; charset="utf-8"\r\n'
        "Content-Transfer-Encoding: base64\r\n"
        "Content-Location: file:///wizsper.html\r\n"
        "\r\n"
        f"{wrapped_b64}\r\n"
        f"--{boundary}--\r\n"
    )
    p_mhtml = ALTS_DIR / "wizsper.mhtml"
    p_mhtml.write_text(mhtml_content, encoding="utf-8")
    created.append(p_mhtml)

    return created


def build_urls_notebooks_and_shortcuts(b64_gz: str) -> list[Path]:
    created: list[Path] = []
    compact_html = make_compressed_html(b64_gz, mode="write")
    data_url = "data:text/html;charset=utf-8;base64," + base64.b64encode(
        compact_html.encode("utf-8")
    ).decode("ascii")

    # 1. Data URL (.txt)
    p_data = ALTS_DIR / "wizsper-data-url.txt"
    p_data.write_text(data_url + "\n", encoding="utf-8")
    created.append(p_data)

    # 2. Bookmarklet (.txt) — opens a file picker for index.html and boots into about:blank
    bookmarklet_picker = (
        "javascript:(()=>{const i=document.createElement('input');i.type='file';"
        "i.accept='.html,.htm';i.onchange=async()=>{const h=await i.files[0].text();"
        "const w=window.open('about:blank','_blank');if(w){w.document.open();"
        "w.document.write(h);w.document.close();}};i.click();})();"
    )
    p_bm = ALTS_DIR / "wizsper-bookmarklet.txt"
    p_bm.write_text(
        "# Wizsper about:blank File-Picker Bookmarklet\n"
        "# Copy the line below into a browser bookmark URL, click it, and pick index.html:\n\n"
        f"{bookmarklet_picker}\n",
        encoding="utf-8",
    )
    created.append(p_bm)

    # 3. Windows .url shortcut (pointing to local wizsper-compact.html via relative/file note)
    p_url = ALTS_DIR / "wizsper.url"
    p_url.write_text(
        "[InternetShortcut]\r\n"
        f"URL={data_url}\r\n",
        encoding="utf-8",
    )
    created.append(p_url)

    # 4. macOS .webloc shortcut
    p_webloc = ALTS_DIR / "wizsper.webloc"
    p_webloc.write_bytes(plistlib.dumps({"URL": data_url}, fmt=plistlib.FMT_XML))
    created.append(p_webloc)

    # 5. Linux .desktop launcher
    p_desktop = ALTS_DIR / "wizsper.desktop"
    p_desktop.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Wizsper Browser\n"
        "Comment=Launch Wizsper single-file web proxy\n"
        'Exec=sh -c \'xdg-open "$(dirname "$1")/../index.html"\' _ %k\n'
        "Terminal=false\n"
        "Categories=Network;WebBrowser;\n",
        encoding="utf-8",
    )
    os.chmod(p_desktop, 0o755)
    created.append(p_desktop)

    # 6. Jupyter Notebook (.ipynb)
    p_ipynb = ALTS_DIR / "wizsper.ipynb"
    nb = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
        },
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# Wizsper Browser (Jupyter Notebook)\n",
                    "Run the cell below to launch Wizsper in a new tab or inline iframe.\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "import base64, gzip\n",
                    "from IPython.display import HTML, display\n",
                    f'B64_GZ = "{b64_gz}"\n',
                    "html = gzip.decompress(base64.b64decode(B64_GZ)).decode('utf-8')\n",
                    "b64_html = base64.b64encode(html.encode('utf-8')).decode('ascii')\n",
                    "display(HTML(f'''\n",
                    "  <button onclick=\"const w=window.open('about:blank','_blank');"
                    "w.document.open();w.document.write(atob('{b64_html}'));w.document.close();\" "
                    "style=\"padding:10px 18px;font-size:15px;cursor:pointer;\">Open Wizsper in New Tab</button>\n",
                    "'''))\n",
                ],
            },
        ],
    }
    p_ipynb.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    created.append(p_ipynb)

    # 7. Markdown with embedded HTML/JS (.md)
    p_md = ALTS_DIR / "wizsper.md"
    p_md.write_text(
        "# Wizsper Browser (Markdown)\n\n"
        "In Markdown viewers that allow raw HTML + `<script>`, Wizsper launches automatically below:\n\n"
        f"<script>{make_html_bootstrap_js(b64_gz, mode='write')}</script>\n",
        encoding="utf-8",
    )
    created.append(p_md)

    return created


def build_polyglots(raw_html: bytes, b64_gz: str) -> list[Path]:
    created: list[Path] = []
    compact_html = make_compressed_html(b64_gz, mode="write").encode("utf-8")

    # 1. ZIP + HTML polyglot:
    # Valid HTML from the start, valid ZIP from the end (with exact offsets so `unzip -t` passes!).
    buf = io.BytesIO()
    prefix = compact_html + b"\n<!--"
    buf.write(prefix)
    with zipfile.ZipFile(buf, "a", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr("index.html", raw_html)
        zf.comment = b"-->"
    p_zip_poly = ALTS_DIR / "wizsper-polyglot.zip.html"
    p_zip_poly.write_bytes(buf.getvalue())
    created.append(p_zip_poly)

    # 2. GIF89a + HTML polyglot:
    # Starts with a valid 1x1 GIF89a image, followed by an HTML/JS payload.
    # Valid GIF in image viewers; runs Wizsper when opened as HTML!
    gif_1x1 = (
        b"GIF89a"
        b"\x01\x00\x01\x00\x80\x00\x00"
        b"\x0b\x0e\x14\xff\xff\xff"
        b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00"
        b"\x02\x02\x44\x01\x00"
        b"\x3b"  # GIF Trailer
    )
    gif_html = (
        gif_1x1
        + b"<!--\n-->"
        + compact_html
    )
    p_gif_poly = ALTS_DIR / "wizsper-polyglot.gif.html"
    p_gif_poly.write_bytes(gif_html)
    created.append(p_gif_poly)

    # 3. PNG + HTML polyglot:
    # 100% valid 1x1 PNG with Wizsper embedded in a valid PNG tEXt chunk (valid CRC32).
    # Opens as a valid PNG image; runs Wizsper when opened as HTML!
    def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

    png_sig = b"\x89PNG\r\n\x1a\n"
    ihdr = png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    idat = png_chunk(b"IDAT", zlib.compress(b"\x00\x0b\x0e\x14"))
    # tEXt chunk carrying the HTML payload (with leading comment close / clean script)
    text_payload = b"Comment\x00" + compact_html + b"<!--"
    text_chunk = png_chunk(b"tEXt", text_payload)
    iend = png_chunk(b"IEND", b"")
    p_png_poly = ALTS_DIR / "wizsper-polyglot.png.html"
    p_png_poly.write_bytes(png_sig + ihdr + idat + text_chunk + iend)
    created.append(p_png_poly)

    # 4. PDF + HTML polyglot:
    # Valid PDF 1.4 document with HTML embedded inside a PDF comment/object stream.
    # Opens cleanly in any PDF viewer AND runs Wizsper when opened in a browser as HTML!
    pdf_parts: list[bytes] = []
    offsets: list[int] = []

    def add(b: bytes) -> None:
        pdf_parts.append(b)

    def pos() -> int:
        return sum(len(x) for x in pdf_parts)

    add(b"%PDF-1.4\n")
    # Obj 1: Catalog
    offsets.append(pos())
    add(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    # Obj 2: Pages
    offsets.append(pos())
    add(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    # Obj 3: Page
    offsets.append(pos())
    add(
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
    )
    # Obj 4: Visible PDF page text
    page_stream = (
        b"BT /F1 18 Tf 50 720 Td (Wizsper Polyglot PDF + HTML) Tj "
        b"0 -30 Td /F1 12 Tf (Open this file as .html in a browser to launch Wizsper.) Tj ET\n"
    )
    offsets.append(pos())
    add(
        f"4 0 obj\n<< /Length {len(page_stream)} >>\nstream\n".encode("ascii")
        + page_stream
        + b"endstream\nendobj\n"
    )
    # Obj 5: Font
    offsets.append(pos())
    add(b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
    # Obj 6: Embedded HTML stream (valid PDF stream object; browser executes the <script>!)
    html_stream = b"\n" + compact_html + b"\n<!--\n"
    offsets.append(pos())
    add(
        f"6 0 obj\n<< /Length {len(html_stream)} >>\nstream\n".encode("ascii")
        + html_stream
        + b"endstream\nendobj\n"
    )
    xref_pos = pos()
    add(f"xref\n0 {len(offsets) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets:
        add(f"{off:010d} 00000 n \n".encode("ascii"))
    add(
        f"trailer\n<< /Size {len(offsets) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n-->\n".encode("ascii")
    )
    p_pdf_poly = ALTS_DIR / "wizsper-polyglot.pdf.html"
    p_pdf_poly.write_bytes(b"".join(pdf_parts))
    created.append(p_pdf_poly)

    return created


def main() -> None:
    if not SRC_HTML.exists():
        raise SystemExit(f"Source file not found: {SRC_HTML}")

    ALTS_DIR.mkdir(parents=True, exist_ok=True)
    raw_html = SRC_HTML.read_bytes()
    gz_html = gzip.compress(raw_html, compresslevel=9)
    b64_gz = base64.b64encode(gz_html).decode("ascii")

    print(f"Source: {SRC_HTML.name} ({len(raw_html):,} bytes -> {len(gz_html):,} bytes gzipped)")

    all_created: list[Path] = []
    all_created.extend(build_xml_formats(b64_gz))
    all_created.extend(build_html_variants(b64_gz))
    all_created.extend(build_archives_and_packages(raw_html, b64_gz))
    all_created.extend(build_urls_notebooks_and_shortcuts(b64_gz))
    all_created.extend(build_polyglots(raw_html, b64_gz))

    print(f"\nGenerated {len(all_created)} entries in {ALTS_DIR}:")
    for p in sorted(all_created, key=lambda x: x.name):
        if p.is_dir():
            sz = sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
            print(f"  {p.name + '/':<28} {sz:>10,} bytes (dir)")
        else:
            print(f"  {p.name:<28} {p.stat().st_size:>10,} bytes")


if __name__ == "__main__":
    main()
