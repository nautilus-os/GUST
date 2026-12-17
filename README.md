<div align="center">

<img width="381" height="116" alt="image(1)" src="https://github.com/user-attachments/assets/2de50ea3-8caf-44da-b30e-a52f540ac30b" />

by [3124791](https://github.com/3124791)

![version](https://img.shields.io/badge/version-1.0-blue?style=flat-square)
![license](https://img.shields.io/badge/license-AGPLv3-green?style=flat-square)
![no service workers](https://img.shields.io/badge/service%20workers-absolutely%20not-red?style=flat-square)
![totally working svg](https://img.shields.io/badge/svg%20functionality-gorgeous%20and%20beautiful-blue?style=flat-square)

A fully featured web proxy that lives in a single HTML file, and the OG single-file proxy

</div>

## contents

- [release notes](#release-notes)
- [trailer](#trailer)
- [links](#links)
- [what is this](#what-is-this)
- [why schools cant block it](#why-schools-cant-block-it)
- [how it works](#how-it-works)
- [how the svg works](#how-the-svg-works)
- [alternative formats](#alternative-formats)
- [features](#features)
- [getting started](#getting-started)
- [tech stack](#tech-stack)
- [credits](#credits)
- [known bugs and limitations](#known-bugs-and-limitations)

## release notes

### latest update (vs. previous `main`)

**wizsper link — wizsper drop & watch party**
- **wizsper drop:** share tabs and links with nearby Wizsper users via auto-discovery or a 4-letter Drop code (MQTT-over-WebSocket) with toast notifications
- **watch party (co-browsing):** create or join rooms with a short code for synced URL navigation, live shared peer cursors, an on-screen drawing/annotation canvas, floating emoji reactions, and built-in party chat

**transport overhaul — bare v3, hybrid mode & adaptive pool**
- **bare server v3 (experimental):** plain HTTPS (`https://`) transport with zero WebSockets (`wss://`), supporting **hybrid mode** (WISP + Bare v3 simultaneously) and **bare-only mode** (locks strictly to Bare v3 with automatic failover)
- **adaptive AIMD pool scheduler:** replaces blind round-robin with live EWMA throughput/latency tracking, dynamic concurrency limits, and self-learning rate-limit (`429`) cooldowns across both WISP and Bare v3 servers
- **custom links & self-hosting guide:** added Custom WISP Links and Custom Bare v3 Links managers, unified WISP + Bare pool list importing, and an in-app **Make Your Own WISP Proxy (No-Coder Guide)** in Settings

**multi-provider ai assistant**
- expanded the AI sidebar beyond Pollinations to support **Pollinations (no key)**, **Groq**, **OpenRouter**, **Kilo AI Gateway**, and **custom OpenAI-compatible endpoints**, with live model catalog fetching and a quick model selector

**spotify web player (`open.spotify.com`)**
- added a dedicated `open.spotify.com` playback bridge that stubs `MediaSource` (avoiding encrypted CENC/Widevine `MEDIA_ERR_DECODE` errors in `file://` contexts), resolves tracks via YouTube InnerTube, and syncs audio playback and seeking with Spotify's UI
- seeded Spotify in the default bookmarks

**customization, skins & seasonal theme**
- **custom skin studio:** new `Custom` skin with a live-applying CSS editor and a **Draw Scribble → CSS Snippet** canvas pad (custom brush color/size, CSS `mask` auto-tinting, undo/clear/insert)
- **holiday theme (christmas):** opt-in festive theme with GPU-friendly batched snowfall (auto-paused when hidden), twinkling fairy lights, aurora skies, candy-cane accents, and interactive Easter eggs (clickable flying Santa sleigh, clickable gifts, jingle chimes/Jingle Bells, typing snowplow, secret codewords)
- **opera gx corner:** added a **Games to play** quick-launch section (`snake.io`, `agar.io`, `paperio.site`) and lazy on-demand SFX synthesis

**performance & engine upgrades**
- **off-main-thread `libcurl.wasm` Web Worker:** moved the ~2 MB `libcurl.js`/WASM networking stack into a Web Worker (with automatic main-thread fallback) and replaced fixed-interval polling with an adaptive idle-backoff scheduler
- **faster startup & JS rewriting:** deferred `acorn` parsing, loaded shell UI assets directly with automatic WISP fallback (keeping proxied page iframes strictly locked to `Wizsper_STRICT_FRAME_CSP`), added an LRU JS rewrite cache (128 entries / 16 MB), expanded the JS rewrite Worker pool, cached CSS `url()` data-URI rewrites, and lazy-initialized Wizsper+ UI
- **iGPU & UI responsiveness:** removed heavy `backdrop-filter: blur(...)` layers across modals/overlays/cards, added CSS `contain` hints, batched layout updates in `requestAnimationFrame`, deferred log DOM rendering, chunked `MutationObserver` scans, and throttled background timers when hidden
- **faster adblock & extension DNR matching:** added domain-indexed lookup and caching for extension `declarativeNetRequest` rules, plus compiled exact-host matching for built-in network filters

**web platform, caching & reliability fixes**
- **RFC 9111 HTTP caching:** added `stale-while-revalidate` background revalidation, `Last-Modified` heuristic freshness, `ETag`-only `304` revalidation, `Vary: Accept-Encoding` support for decoded payloads, unsafe-method (`POST`/`PUT`/`DELETE`/`PATCH`) cache invalidation, and batched IndexedDB writes
- **service worker emulation:** routed controlled page `fetch`/XHR requests through emulated SW `fetch` handlers (`FetchEvent`), added `Cache`/`CacheStorage` shims, `waitUntil` lifecycle tracking, scope-based `getRegistration()`, and registration persistence
- **iframe, redirect & beacon fixes:** queued early `postMessage` calls until proxied iframes finish loading, hardened `HTMLIFrameElement.prototype.contentWindow`, handled manual redirect chains (`redirect: 'manual'`) with per-hop `Set-Cookie` capture in streaming fetches, improved `navigator.sendBeacon` body/Content-Type handling, and fixed extension popup resize/close race conditions

## trailer

<div align="center">

<video src="https://raw.githubusercontent.com/3124791/Wizsper/main/wizsper_update_trailer.mp4" controls width="100%"></video>

[watch or download the Wizsper v4.0 update trailer](./wizsper_update_trailer.mp4) · 1080p · 128 BPM

</div>

## links

> **use the `index.html` in this repo instead of the links below.** the svg is many updates behind and much slower.

- [jsDelivr SVG](https://cdn.jsdelivr.net/gh/3124791/Wizsper@latest/svg/site.svg)

## what is this

Wizsper is a full-featured web proxy that lives entirely inside a single HTML file, which means no setup, no hosting, and no terminal access, just the ability to open an HTML file. It was built by the Nautilus Labs team as a replacement for every other proxy out there (which suffer from their links being able to be blocked) and to put an end to school blocking once and for all. It's also the original project that many proxies advertised as "single-file" or "HTML" are built off of, with Vertx, HORIZON, NEXUS, NLGEP, and more being forks of this repo right here.

## why schools cant block it

Most web proxies rely on a **service worker**, a background script that intercepts network requests before they reach the browser. Service workers always need a live server, so a traditional proxy only works at one specific URL. Blocking that URL and means hunting for another, which means Discord link bots, unblocked game sites, and the whole hassle. It's a cat-and-mouse game where someone posts a link, it works for a day or two, then gets blocked.

School filters, admin-installed extensions (Securly, Lightspeed Systems, Linewize, Blocksi, Deledao, iBoss, ContentKeeper, AristotleK12, are notable examples, among others), and managed browser policies are very good at blocking links. Schools keep blocklists that grow every day, and many filtering extensions use AI to scan screens in real time and read link metadata to spot proxy patterns and add them automatically. Many of them also control what can run in the background, which is the big weak spot for current proxy sites.

Wizsper doesn't use service workers at all, and most of these extensions can not scan local files. Here's what it does instead:

<img width="1440" height="1040" alt="Wizsper architecture diagram" src="https://github.com/user-attachments/assets/f5403020-c0b4-4d89-b795-cfa11b898c78" />

It uses **libcurl.js**, a full HTTP library compiled to WebAssembly, to make requests through a WebSocket tunnel called the **WISP protocol**. Thanks to Mercury Workshop for these. The whole proxy engine runs as plain JavaScript inside a single HTML file, which means:

- **it runs as a local file.** `file://` works, with no server and no domain to block.
- **it can be hosted anywhere static files work.** GitHub Pages, Vercel, Netlify, a USB drive, a Google Doc, a Google Site, and so on.
- **it can be hosted on jsDelivr or other CDNs.** The site loads through one SVG file.
- **there's no service worker to kill.** It never registered one.
- **it can be renamed, embedded in an iframe, or wrapped in another HTML file.**
- **it can be pasted into any WYSIWYG HTML editor.** It's just HTML with CSS and JS inlined.
- **it can be compiled into a `blob:` or `data:` URL** and opened that way.
- **it can be written to an `about:blank` page** and used from there.

The short version: most blockers can only block URLs. Wizsper is a file. Blocking a file means breaking a big part of the normal browsing experience for students, and HTML can be hosted or opened pretty much anywhere. No more whack-a-mole.

## screenshots

<details>
<summary>show screenshots</summary>

<br>

<table>
<tr>
<td><img width="100%" alt="Wizsper screenshot 1" src="https://github.com/user-attachments/assets/93db1bf0-2e4e-431e-a273-79f9229df4f4" /></td>
<td><img width="100%" alt="Wizsper screenshot 2" src="https://github.com/user-attachments/assets/fcc15a77-dde1-4d22-bfc7-d809acfe2891" /></td>
</tr>
<tr>
<td><img width="100%" alt="Wizsper screenshot 3" src="https://github.com/user-attachments/assets/c1388250-65a4-4878-9481-a2539c33079e" /></td>
<td><img width="100%" alt="Wizsper screenshot 4" src="https://github.com/user-attachments/assets/3d332a9f-7713-419d-9350-bbe6c104a892" /></td>
</tr>
<tr>
<td><img width="100%" alt="Wizsper screenshot 5" src="https://github.com/user-attachments/assets/3254ba60-0636-4ae9-962c-7173c0b358de" /></td>
<td><img width="100%" alt="Wizsper screenshot 6" src="https://github.com/user-attachments/assets/0914ae53-eb7c-432a-9566-55c6923818ed" /></td>
</tr>
<tr>
<td colspan="2"><img width="100%" alt="Wizsper screenshot 7" src="https://github.com/user-attachments/assets/17fb9ac8-15c8-4881-b65f-a0dc92324256" /></td>
</tr>
</table>

</details>

## how it works

When you type a URL, Wizsper fetches the full page through the WebAssembly HTTP client, rewrites every resource URL, injects a proxy runtime script, and renders the result in a sandboxed iframe. The iframe is there for sandboxing. The sites inside it have already been proxied.

Other low-quality "proxies" that work without a service worker often just point an iframe at the target URL, with no rewriting at all. That fails right away, because filters can see the request to the blocked domain. Wizsper fetches raw data through a WISP tunnel and rewrites every link and resource to point back at itself, so the only request a filter can see is one to the WISP server. The proxied site can run its own scripts and styles without breaking the Wizsper interface.

Here's what that looks like step by step:

<img width="1440" height="1178" alt="Wizsper request flow" src="https://github.com/user-attachments/assets/c2cbd934-4c5f-4341-95ae-190c9f66d828" />

Every page Wizsper loads gets a small script injected before anything else runs. It intercepts the ways a page can try to escape the proxy: `location.href`, `window.open`, form submissions, `XMLHttpRequest`, `fetch`, `WebSocket`, `Worker`, `EventSource`, history API pushes, anchor clicks, and the Navigation API used by modern SPAs. It also spoofs `document.cookie`, `localStorage`, `sessionStorage`, and IndexedDB so pages behave as if they're on their real origin.

All traffic flows through a WISP WebSocket server, so your real IP stays hidden from the sites you visit. The WISP server acts as a TCP/TLS relay, which means destination servers only ever see the relay's address. You can self-host a WISP server or use a public one, and Wizsper supports switching servers in settings.

## how the svg works

Wizsper was built to run in a single HTML file. For the SVG version, the assets are split into their own CSS and JS files. Then `<foreignObject>` in an `.svg` file loads the HTML inside it, using the HTML namespace that SVG already supports. Finally, all content is made XML-safe before it loads, which prevents JavaScript errors at runtime.

## alternative formats

Because Wizsper has no service worker, it doesn't have to live in an `.html` file at all. The [`alts/`](./alts/) folder packs the latest `index.html` into 30+ formats using a self-extracting gzipped payload (`DecompressionStream('gzip')`). Every build is byte-for-byte identical to `index.html`, and most shrink from about 4.1 MB down to about 1.7 MB.

| Category | Formats |
|---|---|
| Browser-native XML | `.svg`, `.svgz`, `.xml`, `.xhtml`, `.xht`, `.mml` (MathML), `.rss`, `.atom` |
| HTML launchers and cloakers | `wizsper-compact.html`, `.htm`, `.shtml`, `wizsper-blob-launcher.html`, `wizsper-about-blank.html`, `.hta` |
| Archives, packages, extensions | `.webarchive` (Safari), `.epub` (EPUB 3), `.scorm.zip` (LMS), `.wgt` (W3C Widget), `.nw` (NW.js), `wizsper-extension/` (Chrome/Edge MV3), `.xpi` (Firefox), `.mhtml` |
| URLs, shortcuts, notebooks | `wizsper-data-url.txt`, `wizsper-bookmarklet.txt`, `.url`, `.webloc`, `.desktop`, `.ipynb` (Jupyter), `.md` |
| Polyglots (valid as two formats) | `wizsper-polyglot.zip.html`, `wizsper-polyglot.gif.html`, `wizsper-polyglot.png.html`, `wizsper-polyglot.pdf.html` |

See [`alts/README.md`](./alts/README.md) for usage details and platform notes. To regenerate every format after editing `index.html`, run:

```bash
python3 alts/build_alts.py
```

## features

### browser
- multi-tab browsing with drag-to-reorder, mute, duplicate, reload, and reopen closed tab
- tab caching keeps background tabs loaded (turn it off to save memory)
- bookmarks bar you can show or hide, add and edit bookmarks, and favicons (optionally fetched through WISP)
- new tab page with favorites, a clock (12 or 24 hour), and a wallpaper you can pick at random, upload, or set by URL
- browsing history of up to 2,000 sites, stored locally
- address bar with a search engine picker: Brave, DuckDuckGo, DDG HTML, Bing, or a custom engine
- find in page, a site info popup (protocol, cookies, cache), fullscreen toggle, and a download progress indicator
- right-click menus for links, images, selected text, and tabs, including translate page and print
- spellcheck, with native browser suggestions available via Shift + right-click
- TikTok, Slither.io, Agar.io, and a whole other host of web games run flawlessly though Wizsper

### ai assistant (experimental)
- ask questions about the page you're on, or just chat
- the assistant asks permission before it reads a page's content, URL, and title
- attach images and it can read the text in them using browser OCR (Tesseract.js)
- requests go through pollinations.ai and can be routed through WISP
- the free tier has per-IP rate limits

### privacy and blocking
- ad and tracker blocker with a shield popup showing how many elements were blocked on the current page
- pause blocking for a specific site, with an editable list of paused sites
- custom CSS filter rules to hide elements by selector
- user-agent spoofing for both the request header and `navigator.userAgent`
- smart request headers that synthesize `Sec-Fetch-*` and `Referer` headers for CDNs and APIs that reject mismatched metadata
- WebRTC blocking to stop direct peer connections that could expose your real IP (off by default, since it can break video calls)
- console connection logging, off by default
- encrypted password vault: entries are encrypted locally with PBKDF2-SHA256 and AES-256-GCM, and nothing leaves your device
- optional Discord Anywhere redirect shim

### skins
- disguise Wizsper as Chrome, Opera GX, Firefox, or Zen: tabs, toolbar, menus, and extras are re-dressed to match
- optionally match the User-Agent to the active skin, so sites see the masked browser's string
- Opera GX extras: UI sound effects while the GX skin is on
- Wizsper+ mode mixes tab styles, sidebars, and home screens from different skins, then lets you repaint everything with a color lab
- Wizsper+ shape and type controls: corner radius, density, tab width, font size, and UI font
- Wizsper+ toolbar modules, where every button is its own switch
- copy and paste presets to share a setup

### developer tools
- real-time request log with filters (all, info, warn, error, stream), search, copy, and auto-scroll
- element inspector with a DOM tree, breadcrumbs, and styles, box model, and attributes panels
- element tools: copy selector, HTML, or text, scroll into view, hide, or zap an element
- browser metrics panel (heap, cache, network, page performance)
- drag-to-resize side panels, with a left or right position toggle

### community chat and diagnostics
- optional Cloudflare Worker + D1 chat with `#general`, `#help`, and `#ideas` channels, drawing on Vertx's channel-chat and moderation feature patterns
- report chat messages; administrators can review reports, delete messages, and ban or unban guest identities
- opt-in error reporting and a token-protected admin console for triaging browser errors

### file handling
- built-in PDF viewer (PDF.js, paginated, with zoom)
- built-in image viewer with zoom and pan
- built-in video and audio players
- built-in text and code viewer for plain text, JSON, XML, CSV, and source files
- range request support, so video seeking works on most sites
- optional auto-download for file types Wizsper can't display (zip, exe, and so on)
- file downloads are proxied through Wizsper

### settings
- WISP server: use a custom server, or enable a pool that rotates round-robin across benchmarked public servers
- import WISP server lists from `.csv`, `.json`, `.md`, or `.txt` (handles 5,000+ servers)
- refresh the pool with currently working community WISP servers from NLGEP-Wisp-servers each time Wizsper opens; automatically use its fastest-listed relay when no custom WISP is saved
- fallback WISP server with its own retry policy, triggered by 5xx errors, timeouts, or DNS failures
- concurrency controls for idle and active requests, parallel script processing, and image prefetching
- font size slider, remembered panel widths, and auto fullscreen on launch
- keyboard shortcut editor with a master on/off switch (Alt + key)
- preferences backup: export or import settings, WISP servers, bookmarks, cookies, and saved sessions
- language selection for the interface and spellcheck
- automatic update checks against the GitHub repo, with a one-click update that replaces the browser in place and keeps your settings
- an 18-step interactive tour
- full reset (for when things go wrong, which they sometimes do)

## getting started

1. **just open the file.** Download `index.html` and open it in any modern browser. That's the whole setup.
2. **host it.** Drop `index.html` on any static host: GitHub Pages, Vercel, Cloudflare Pages, Netlify, or that university free-hosting page that's been running since 2003. They all work fine.
3. **embed it.** Put it inside another HTML file as an `<iframe>`. It works from a Blob URL, from a data URI (though large), and basically from anywhere.

### community chat and Cloudflare backend

The Community button adds persistent `#general`, `#help`, and `#ideas` chat, message reports, opt-in browser error reports, and a token-protected admin console. It is separate from the existing Watch Party chat and Wizsper Drop. The optional backend is a Cloudflare Worker + D1 service; it uses no paid third-party database or chat provider. Guest nicknames and a random guest ID are stored in the user's browser. Messages are public to anyone using that backend, so do not share personal information. Error details stay in memory and are sent only after the user chooses **Send latest error report**; page URLs are stripped before submission.

To deploy your own backend, install Wrangler and run these commands from `workers/wizsper-api/`:

1. Create a D1 database with `npx wrangler d1 create wizsper-community`, then copy its database ID into `wrangler.toml`.
2. Apply the schema with `npx wrangler d1 migrations apply wizsper-community --remote`.
3. Set a strong admin secret with `npx wrangler secret put ADMIN_TOKEN` (use a randomly generated value of at least 32 characters; never put it in `wrangler.toml` or the HTML).
4. Set `APP_ORIGIN` in `wrangler.toml` to the exact origin hosting your Wizsper page, then deploy with `npx wrangler deploy`.
5. In Wizsper, open **Community Chat & Admin Console**, enter the Worker URL, and click **Connect**. Administrators can open **Admin console** and enter the secret to review/resolve errors and reports, delete reported messages, or ban senders.

Cloudflare's free Workers and D1 allocations are intended for light community use and have quotas; the free tier is not an unlimited service guarantee. Chat uses periodic polling to avoid requiring paid realtime infrastructure. This guest-based chat does not provide account recovery or strong identity verification, so a guest can reset local browser data and obtain a new identity. The admin token is shared by administrators and grants broad moderation access; rotate it in Cloudflare if exposed.

## tech stack

| Library | Version | Purpose |
|---------|---------|---------|
| libcurl.js | latest | HTTP client (WebAssembly) |
| WISP protocol | n/a | WebSocket TCP tunneling |
| PDF.js | 4.2.67 | In-browser PDF rendering |
| Font Awesome | 6.5.1 | Icons |
| JetBrains Mono | n/a | Monospace font |
| Space Grotesk | n/a | UI font |
| iso-639-1 | 2.1.11 | Language codes (for the language feature that is currently broken) |

## credits

| Person | What they did |
|--------|---------------|
| **dinguschan** (`dinguschan-owo`) | Primary maintainer (160+ commits) — redesigned the browser UI, rewrote large portions of the proxy engine, and built most of the ongoing features, skins, stealth tweaks, and site compatibility fixes |
| **lanefiedler** (`CompactAIOfficial`) | Built the original proxy framework and UI shell, disappears for months, then randomly spawns in out of nowhere to drop an 8,500-line mega-update (self-updater, 33 `alts/` formats, Bare v3 mode, custom skin studio, a whole 1080p trailer, CSP/MSE/Google Sign-In fixes, and a Santa hat) and vanishes again |
| **x8rr** | Ported Wizsper to SVG (`svg/`), expanded the README, plus bug reports and feedback |
| **jaysyrk** | Fixed LRU cache eviction and `cacheSize` tracking, spellcheck/area-link/navigation-escape bugs, `eval` → `new Function`, and the `noscript` fallback for JS-disabled `file://` environments |
| **CJTG999** | Wrote the contributing, forking/modifying, and WISP setup guides in `docs/` |
| **Jacob** | Updated the primary WISP server URL |
| **Mercury Workshop** | Created the WISP protocol, the WebSocket tunneling layer that makes this all possible |
| **ading2210** | Built libcurl.js, which is curl compiled to WebAssembly (absolute clutchup) |
| **Mozilla Foundation** | PDF.js. honestly, writing a whole PDF handler is too much, and this already exists |

## known bugs and limitations

- some complex web features can't be fully proxied: native WebSockets from within a page, WebRTC (blockable in settings), and service workers inside proxied pages
- some links can't be followed inside Wizsper. For now, drag the link to the omnibox
- the language and spellcheck feature is listed in settings and labeled `[BROKEN]`. we know. it'll be fixed eventually
- very JavaScript-heavy SPAs may have edge cases in navigation interception

<div align="center">

Made with ❤️ by Nautilus Labs

</div>
