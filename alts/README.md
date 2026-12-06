# GUST Alternative Formats (`alts/`)

Every file in this directory is generated directly from [index.html](../index.html) using [build_alts.py](./build_alts.py).

Most formats embed a gzip-compressed, base64-encoded copy of `index.html` (~1.3 MB compressed vs ~4.1 MB raw) and unpack it at runtime using the browser's built-in `DecompressionStream('gzip')`, so they stay byte-for-byte identical to the latest `index.html`.

To regenerate everything after updating `index.html`:

```bash
python3 alts/build_alts.py
```

---

## Browser-Native XML Formats
Open directly in Chrome, Edge, Firefox, or Safari. Each uses XML/XHTML `<script>` execution to unpack and boot GUST via a `blob:` URL:

| File | Format | Notes |
| --- | --- | --- |
| `gust.svg` | SVG (`image/svg+xml`) | Self-contained SVG (no external `static/` folder needed) |
| `gust.svgz` | Gzipped SVG | Works when served over HTTP with `Content-Encoding: gzip` |
| `gust.xml` | Generic XML | Uses `xmlns="http://www.w3.org/1999/xhtml"` |
| `gust.xhtml` | Strict XHTML | Standard XML-serialized HTML |
| `gust.xht` | XHTML alias | Alternate `.xht` extension |
| `gust.mml` | MathML | `<math>` document embedding an XHTML `<script>` |
| `gust.rss` | RSS 2.0 feed | Executes when opened in a browser without a feed reader intercepting it |
| `gust.atom` | Atom 1.0 feed | Same trick as `.rss` |

## HTML Variants & Launchers

| File | Format | Notes |
| --- | --- | --- |
| `gust-compact.html` | Self-extracting HTML | ~1.7 MB instead of ~4.1 MB; unpacks in-place via `document.write()` |
| `gust.htm` | `.htm` alias | Identical to `gust-compact.html` |
| `gust.shtml` | `.shtml` alias | Identical to `gust-compact.html` |
| `gust-blob-launcher.html` | `blob:` launcher | Unpacks GUST and navigates to a `blob:` URL |
| `gust-about-blank.html` | `about:blank` cloaker | Opens GUST inside an `about:blank` tab (falls back to a click button if popups are blocked) |
| `gust.hta` | Windows HTA | Included for completeness; Windows `mshta.exe` uses legacy IE/Trident and cannot run modern WASM/`libcurl.js` |

## Archives, Packages & Extensions

| File | Format | Notes |
| --- | --- | --- |
| `gust.webarchive` | Apple Safari Web Archive | Binary plist; opens and runs natively in Safari (macOS/iOS) |
| `gust.epub` | EPUB 3.0 e-book | Valid EPUB with `properties="scripted"`; works in permissive JS-enabled EPUB readers |
| `gust.scorm.zip` | SCORM 1.2 LMS package | Valid `imsmanifest.xml` + `index.html` for LMS platforms (Canvas, Moodle, Blackboard) |
| `gust.wgt` | W3C Widget | `config.xml` + `index.html` for Tizen / widget runtimes |
| `gust.nw` | NW.js bundle | `package.json` + `index.html`; run with `nw gust.nw` |
| `gust-extension/` | Unpacked Browser Extension (MV3) | Load via `chrome://extensions` → **Load unpacked**; click toolbar icon to open GUST |
| `gust.xpi` | Firefox Extension | Same MV3 extension packaged as `.xpi` |
| `gust.mhtml` | MIME HTML Archive | Valid RFC 2557 archive; included for completeness (Chromium disables JS in `.mhtml` for security) |

## URLs, Shortcuts, Notebooks & Docs

| File | Format | Notes |
| --- | --- | --- |
| `gust-data-url.txt` | `data:text/html;base64,...` | Full self-extracting app encoded as a `data:` URL (some browsers cap address-bar paste length) |
| `gust-bookmarklet.txt` | `javascript:` bookmarklet | Save as a bookmark; clicking it prompts you to pick `index.html` and launches it in `about:blank` |
| `gust.url` | Windows Internet Shortcut | Points to the embedded `data:` URL |
| `gust.webloc` | macOS Web Location plist | Points to the embedded `data:` URL |
| `gust.desktop` | Linux `.desktop` launcher | Opens `../index.html` in your default browser |
| `gust.ipynb` | Jupyter Notebook | Run the Python cell to render a button that opens GUST in a new tab |
| `gust.md` | Markdown | Contains raw HTML + `<script>` (runs in permissive Markdown previewers) |

## Polyglots (Valid as Two Formats at Once)

| File | Dual Identity | Notes |
| --- | --- | --- |
| `gust-polyglot.zip.html` | **ZIP + HTML** | Passes `unzip -t` (contains `index.html`) *and* opens directly in a browser as HTML |
| `gust-polyglot.gif.html` | **GIF89a + HTML** | Valid 1×1 GIF image *and* runs GUST when opened as HTML |
| `gust-polyglot.png.html` | **PNG + HTML** | Valid 1×1 PNG (HTML stored in a CRC-valid `tEXt` chunk) *and* runs GUST when opened as HTML |
| `gust-polyglot.pdf.html` | **PDF 1.4 + HTML** | Valid 1-page PDF document *and* runs GUST when opened as HTML |
