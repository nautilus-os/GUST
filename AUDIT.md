# GUST v4 — full audit

`index.html`, 3,824,996 bytes / 29,110 lines. Everything below was verified by
reading the file and by driving the real app in vanilla headless Chromium
(`--no-sandbox` only — per `gust-testing-needs-vanilla-chrome`, `--disable-web-security`
gives false passes).

## 0. Where the bytes are

| Region | Lines | Size | % |
|---|---|---|---|
| acorn + acorn-walk (vendored) | 8–23 | 119 KB | 3.2 |
| main CSS | 41–4320 | 117 KB | 3.1 |
| skinStyles CSS | 4321–5794 | 133 KB | 3.6 |
| body markup (shell + settings) | 5940–7856 | 152 KB | 4.1 |
| `discordTemplate` (a whole second app) | 7857–9247 | 91 KB | 2.4 |
| libcurl.js 0.7.4 inline | 9385–10911 | **2015 KB** | **54.1** |
| app script | 10912–28894 | **1069 KB** | **28.7** |
| v4 announce | 28895–29110 | 14 KB | 0.4 |

App-script breakdown (the part worth shrinking):

| Subsystem | Lines | Size |
|---|---|---|
| skins engine (chrome/zen/gx/brave/ff/plus) | 3230 | 220 KB |
| `makeProxyScript` — injected page runtime, one template literal | 2177 | 128 KB |
| `go()` — the renderer | 1380 | 90 KB |
| extensions runtime (`GustExt`) | 934 | 85 KB |
| init + settings wiring | 1440 | 81 KB |
| adblock UI / history / metrics | 1000 | 55 KB |
| modals / ctx menus / shortcuts / tutorial | 1090 | 53 KB |
| tabs | 790 | 40 KB |
| fetch queue + `doFetch` | 700 | 39 KB |
| viewers (pdf/img/video/audio/text/binary) | 560 | 37 KB |
| AI sidebar | 490 | 32 KB |
| element inspector | 500 | 29 KB |

Comments are 8% of the app script (112 KB). They are the institutional memory of
this project — every one records a bug that was paid for. **They are not bloat.**

---

## 1. The boot loop — root cause

`index.html:11071` derives the localStorage namespace from `_INST_ID`, read from
**sessionStorage**:

```js
_INST_ID = sessionStorage.getItem('__gust_inst__');
if (!_INST_ID) { _INST_ID = 'gi_' + Math.random()... ; sessionStorage.setItem(...) }
const _LS_PFX = _INST_ID + ':';
const ls = { getItem: k => localStorage.getItem(_LS_PFX + k), ... };
```

sessionStorage is per-tab and dies with the tab. **Every fresh launch mints a new
prefix and orphans every persisted key.** Measured — two `new_page()` loads of the
same file:

```
inst1 = gi_cr0tx3xj3gbmtoigs7b
inst2 = gi_85j5pbpjsu7mtoigvfi     same: false
localStorage keys: 5 → 9, under two distinct prefixes
```

Cascade:

1. `gust:wisp:health:v1` is never found → `wispHealthFresh()` is false → the boot
   gate at `index.html:21877` runs a **full pool benchmark on every launch**.
2. `probeWispPoolServer(url, attempts=10, ms=4000)` does up to **10 sequential**
   WebSocket handshakes per relay, over 15 relays. Measured on a fast home
   connection: **125 WebSocket handshakes and 120.7 s** before all 13 reachable
   relays have a health record (2 of 15 never complete at all). The gate races
   this against a **25 s** cap, and `saveWispHealth()` runs only after the *whole*
   loop finishes — so a boot cut off at 25 s persists nothing, and even the
   same-tab case re-benchmarks.
3. `gust:wisp:fastest:v1` is never found → always starts on the slow hardcoded relay.
4. `gust:bootloading:v1` is never found → **the crash-loop breaker at
   `index.html:21903` never fires.** The comment on it literally describes the
   symptom ("auto-loading it again just replays benchmark → load → die forever")
   and the guard is dead because it reads through `ls`.
5. Tabs, bookmarks, favorites, settings and the chosen skin all reset per launch.
6. localStorage accumulates one dead keyset per launch. `file://` shares one
   storage bucket with a small quota, so eventually every `setItem` throws and is
   swallowed by the surrounding `try{}catch{}` — after which *nothing* persists,
   silently.

`test_bootloop.py` passes because it uses `page.reload()`, which keeps
sessionStorage and therefore the prefix. The bug only reproduces in a **new tab**.

Secondary: the boot gate is also **non-deterministic**. `wireSettingsEvents()`
kicks off a background `benchmarkWispPool()` at `index.html:21515`, before `init()`
reaches the gate. Depending on the race, `wispHealthFresh()` may already be true
and the splash never appears. Two boots of the same build behave differently.

---

## 2. Un-proxied network — the app touches the real network on every boot

Measured by listening for every `http(s)` request the *browser* makes (anything
Chromium itself fetches is by definition not through WISP).

**Every boot, 8 direct requests:**

```
cdnjs.cloudflare.com   ×4      fonts.gstatic.com     ×2
fonts.googleapis.com   ×1      cdn.jsdelivr.net      ×1
```

From `index.html:29–35` — `<link rel=preconnect/stylesheet>` for Google Fonts and
Font Awesome, `<script src>` for iso-639-1.

**During navigation:**

```
duckduckgo.com   ×7   4× DuckSans*.woff2, 3× _next/static/media/*.svg|gif
github.com       ×2   global-banner-disable-*.js, MonaSansVF-*.woff2
wikipedia.org    ×1   portal/.../sprite-e49fbf32.svg
```

Sources, in order of impact:

1. **Three separate CSS URL rewriters**, each with a fallback that emits the
   *real* URL:
   - `index.html:16918` runtime `rewriteCss` → `url("<real>")` on failure (16951, 16957)
   - `index.html:19759` parent, `<link>` sheets → `url("<real>")` (19787, 19790, **19793 unconditionally for any non-font/non-image extension**)
   - `index.html:19844` parent, inline `<style>` → **proxies fonts only**; every
     image, sprite and gradient URL in an inline `<style>` is emitted as the real
     URL (19869, 19872). This is the Wikipedia sprite leak.
2. `index.html:16896` — stylesheet-link proxy failure sets the real `href`.
3. `index.html:20045`/`20057` — ES-module cap exceeded, or module fetch failed →
   "let the browser try the real URL".
4. **Every viewer template** (`makePdfViewer`, `makeImageViewer`, `makeVideoViewer`,
   `makeAudioViewer`, `makeTextViewer`, `makeUnknownFilePage`, `makeBinaryDownloadPage`,
   `index.html:18632–19047`) inlines `<link href="cdnjs...font-awesome">`; the PDF
   viewer additionally `import`s pdf.js from cdnjs. **The error page
   (`index.html:12022–12024`) does the same** — so the page shown when the proxy
   fails makes two more un-proxied requests. That is the "it errors because it's
   trying to load via my network" report, exactly.
5. `discordTemplate` — `index.html:7863` Font Awesome from cdnjs;
   `index.html:8188` `import … from "https://cdn.jsdelivr.net/npm/@mercuryworkshop/epoxy-tls@…"`.
6. **The Worker shim** (`index.html:17676`) fetches worker source through the proxy
   but then runs it in a real `Worker` **with no proxy runtime inside**. Any
   `fetch`/`importScripts`/`XMLHttpRequest` from a worker goes out direct. Same for
   the SharedWorker shim.
7. `init()`'s "Continue anyways" button explicitly falls back to native fetch
   (`index.html:21866`).

**Consequence, proven:** route-abort those four CDN hosts (simulating a filtered
network) and the Chrome mask loses toolbar icons — the extensions puzzle piece and
the shields icon are Font Awesome glyphs and simply vanish. Space Grotesk and
JetBrains Mono fall back to a generic sans, so every mask's typography shifts.
**That is "all masks are slightly off."**

---

## 3. Masks — what's visibly wrong

Screenshotted every skin through the real selector UI at 1440×900.

**Cross-cutting, hits every mask:**

- `index.html:1380` — `.view { border: 1px solid var(--bd); border-radius: var(--radius-md); box-shadow: … }`.
  Real browsers render content flush to the toolbar. Every mask has a visible
  inset frame with rounded corners. This is the single most pervasive tell.
- GUST's own status pill ("Ready", "1 pending…") sits in the tab strip on **every**
  skin (`index.html:5986`). No real browser shows that.
- The reload button renders as a stop "✕" on an idle new tab (Firefox, Brave).
- A stray gear icon floats at the top of the NTP on Firefox and Brave.
- The `+` new-tab button carries a dashed placeholder border on Gust and Opera GX
  — a drag/drop-target style that is stuck on.
- Missing Font Awesome glyphs whenever cdnjs is blocked (see §2).

**Per skin:**

- **Zen — broken.** `renderZenNTP() { ntpEl.innerHTML = ''; }` (`index.html:26131`).
  The content area is literally blank. The sidebar also shows a stray
  "Space / ↓ Clear" row and two "New Tab" entries (the add-button and the tab).
- **Firefox** — generic GUST NTP tinted, no Firefox wordmark, no Pocket/shortcut row.
- **Brave** — no Brave wordmark; search + shortcuts pinned to the top instead of
  vertically centred; background credit reads "Lorem Picsum"; news renders as a
  floating bottom-right card instead of a full-width feed.
- **Chrome** — closest to right; missing the bookmarks bar and profile pill.
- **Opera GX** — sidebar top icons collide with the tab strip; the "Add Bookmark"
  bar is unstyled GUST chrome sitting inside GX chrome.

---

## 4. Correctness and performance bugs

**Dead work on the hot path** — `index.html:18296`:

```js
const b64 = toB64(r.buf);
const transferBuf = r.buf.slice(0);   // computed, never used — `transferBuf` occurs ONCE in the whole file
_replyTo?.postMessage({ t:'r', i, s, h, m, d: b64 }, '*');
```

Every proxied subresource pays a full JS base64 encode (+33% size, a large string
allocation) **plus** a full ArrayBuffer copy that is immediately garbage. A 5 MB
bundle costs ~6.7 MB of string and 5 MB of dead copy. `postMessage` structured-clones
ArrayBuffers and takes a transfer list; the receiving side (`req`, `fetchBlob`,
`rewriteCss`, both worker shims) immediately `Base64.decode`s back to a Uint8Array.
Prime suspect for the renderer OOM in `chatgpt-hydration-crash`.

**File uploads are broken** — `index.html:16519`:
`if (body instanceof FormData) body = new URLSearchParams(body).toString();`
Any multipart upload silently posts `[object File]`.

**Debug logging left in the shipped injected runtime** — `[REQDIAG-OUT]`,
`[REQDIAG-IN]`, `[REQDIAG-FETCH-ENTRY]` at `index.html:16254, 16410, 16507`. Fires
on every request in every proxied page.

**Chunking is still wired despite being measured harmful.** `_shouldChunk` /
`fetchChunked` (`index.html:11429–11483`) are live at `index.html:15541`. Per
`chunking-doesnt-help`: no speedup, 15% slower warm, 13× on a stalled chunk, and it
amplifies relay flakiness.

**Dead variables.** `currentDoc` (`index.html:11624`) is assigned `null` at eight
sites and **never read**. `cachedDoc` is set to `null` at four sites and never read.
The comment at 19467 says they were removed; the writes weren't.

**`doFetch`'s WISP-drop classifier matches almost anything** —
`index.html:15567–15578` treats a message containing any of `error`, `failed`,
`connection`, `network`, `operation` as a dropped tunnel, so genuine HTTP-layer
errors trigger a 3-attempt relay reconnect storm.

---

## 5. Redundancy — what can collapse

| Duplicated thing | Where | Collapse to |
|---|---|---|
| **Three transports** | libcurl+WISP; Epoxy (Discord, from a CDN); native fetch ("Continue anyways") | one |
| **Two relay pools** | `WISP_POOL_DEFAULTS` (13) at `11155`; `WISPS` (3) hardcoded in the Discord template at `8198` | one |
| **Three CSS URL rewriters** | `16918`, `19759`, `19844` — different behaviour, different bugs | one |
| **Two Base64 implementations** | `10924` parent (~120 hand-rolled lines), plus a second minified copy compiled into `makeProxyScript` at `15966` | drop both; the transfer-list fix removes the need |
| **Five error-page call sites** | `renderErrorPage` + ~25 lines of identical "set tab error state, push history, update chip, renderTabs" copy-pasted 4× inside `go()` | one `showError(url, …)` |
| **Seven viewer builders** | `18620–19078`, each with its own full HTML document, its own cdnjs `<link>`, its own CSS | one builder + a per-type body |
| **Two `shouldSkip`, three `closePanel`, two each of `setStatus`, `openPanel`, `notify`, `fmtBytes`, `fmtTime`, `applyTheme`, `highlightElementInPage`** | parent vs injected runtime vs skins | scope properly |
| **Settings** | 1422 lines of hand-written markup (`6434–7856`) + ~700 lines of hand-written wiring for 14 sections | one schema array → generated DOM + generated wiring (~250 lines) |
| **Skins** | 3230 lines of JS + 1473 lines of CSS, with per-skin menu builders, per-skin NTP renderers, per-skin panels that are 80% the same shape | one skin descriptor (tokens + menu tree + NTP spec) + shared builders |
| **`discordTemplate`** | 91 KB reimplementation of Discord with its own transport, relay list, state store and UI | delete; route `discord.com` through the proxy like every other site |

---

## 6. Structural hazards

- **`makeProxyScript` is a 2177-line template literal.** Every regex escape must be
  doubled (`\\s`), which already cost one shipped bug (`makeproxyscript-template-escaping`).
  Nothing in the editor or the browser will catch the next one.
  Fix: put the runtime in `<script type="text/plain" id="gust-runtime">` as real JS
  and inject config by replacing a single `"__GUST_CONFIG__"` token. Zero escaping,
  syntax highlighting, and it can be linted.
- **549 unique element ids** in one document, wired by `$('literalString')`.
- **`go()` is 1380 lines** doing routing, internal pages, error pages, file-type
  interception, HTML rewriting, CSS rewriting, module graph walking, script
  proxying, image proxying, iframe proxying, fallback retries and history.
- **The whole app is one IIFE** with ~200 closure-scoped functions and cross-scope
  escapes via `window.renderGXWispList`, `window.__gustRewriteJs`, `window._onLibcurlInitDone`.
- `BAKED_TOKEN` in the Discord template invites pasting a plaintext Discord token
  into a file that gets shared.

---

## 7. Architecture ceiling (do not try to fix by patching)

GUST runs from `file://`. Service workers are unavailable, and any child frame
(blob:, data:, srcdoc, about:blank) gets an **opaque origin**. `window.location` is
`[[Unforgeable]]` and cannot be redefined even same-origin, so an SPA router always
reads blob garbage unless its source is rewritten. The existing acorn-based
`rewriteLocationRefs` is the right answer; the ceiling is that it is applied
**unevenly** — initial-HTML scripts and `qjs`-injected scripts get it, worker
source and `eval`/`new Function` bodies do not.

The correct generalisation is a single rewrite function applied at exactly one
choke point (every byte of JS that enters the frame, from any path), covering
`location` plus `document.cookie`, `fetch`, `XMLHttpRequest`, `WebSocket`,
`EventSource`, `Worker`, `importScripts`, `postMessage` targets and `history`.
