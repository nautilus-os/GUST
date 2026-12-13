
<div align="center">

# GUST, by [Nautilus Labs](https://github.com/nautilus-os)

![version](https://img.shields.io/badge/version-1.0-blue?style=flat-square)
![license](https://img.shields.io/badge/license-AGPLv3-green?style=flat-square)
![no service workers](https://img.shields.io/badge/service%20workers-absolutely%20not-red?style=flat-square)
![totally working svg](https://img.shields.io/badge/svg%20functionality-gorgeous%20and%20beautiful-blue?style=flat-square)

</div>

---

## Trailer

<div align="center">

[![Watch the GUST v4.0 Update Trailer](https://img.shields.io/badge/▶-Watch%20the%20GUST%20Update%20Trailer-red?style=for-the-badge)](https://raw.githubusercontent.com/nautilus-os/GUST/main/gust_update_trailer.mp4)

*[Watch / Download the GUST v4.0 Update Trailer (1080p, 128 BPM)](https://raw.githubusercontent.com/nautilus-os/GUST/main/gust_update_trailer.mp4)*

</div>

---

## Links

**PLEASE USE THE `index.html` FILE IN THIS REPOSITORY INSTEAD OF THE SVG LINK. THE SVG IS OUTDATED AND MUCH SLOWER.**

- [SVG Version](https://cdn.jsdelivr.net/gh/nautilus-os/GUST@latest/svg/site.svg)
- [GUST Browser](https://gust-browser.vercel.app)

**[Follow this guide](docs/wispguide.md) to make your own WISP protocol server to use!**

**[Documentation / Table of Contents](docs/toc.md)** — usage guide, forking & modifying, contributing, and more.

---

## What is this?

GUST is a full-featured web proxy that lives entirely inside a single HTML file, allowing you to use it without any setup, hosting, or terminal access.

It was built by the Nautilus Labs team to be a replacement for every single other proxy out there, and to put an end to school blocked proxies once and for all.

---

## Why schools can't block it

Every single web proxy out there relies on something called a **Service Worker**, a background script that intercepts network requests before they reach the browser.

It's an integral part of any other web proxy you use, allowing the proxy to communicate with its server and proxy your requests, but Service Workers ALWAYS require a live server to function.

That means traditional proxies only work when hosted at a specific URL. Block that URL, and the proxy is dead.

You're probably already familiar with the cat-and-mouse game between you and your admin, where someone makes a link, it gets used for a day or two, then gets blocked.

School network filters, admin-installed extensions (think Securly, Lightspeed Systems, Linewize, Blocksi, etc.) and admin-controlled browsers (like Chromebook MDM policies) are very good at exactly this.

Your school maintains blocklists, with specific sites added every day to this list of sites you can't access.

Many filtering extensions also have more advanced features, where they read a link's metadata to detect proxy patterns and automatically add them to the blocklist.

An even higher number of these extensions control what can run in the background, which is a big Achilles' heel for every single current proxy site available.

GUST doesn't use Service Workers at all. Here's what we came up with instead:

<img width="1440" height="1040" alt="GUST architecture diagram" src="https://github.com/user-attachments/assets/f5403020-c0b4-4d89-b795-cfa11b898c78" />

Instead, it uses **libcurl.js**, a full HTTP library compiled to WebAssembly, to make requests directly through a WebSocket tunnel called the WISP protocol. (Thanks to Mercury Workshop for these.)

The entire proxy engine runs as plain JavaScript inside a single HTML file.

This means:

- It can run as a local file (`file://`), with no server and no domain to block.
- It can be hosted anywhere static files work: GitHub Pages, Vercel, Netlify, a USB drive, a Google Doc, a Google Site, etc.
- It can be hosted on JSDelivr or CDN sites, because the site can be loaded through one SVG file.
- It has no Service Worker to kill, because it never registered one.
- It can be renamed, embedded in an iframe, or wrapped in another HTML file.
- It can be copy-pasted into any WYSIWYG HTML editor on the web, because again, it's just HTML with CSS and JS inlined.
- It can be compiled into a `blob:` or `data:` URL and opened that way.
- It can be written to an `about:blank` page and used from there.

The short version: most blockers can only block URLs. GUST is a file. You can't block a file without obliterating a crucial part of the student user experience, and even if they take that drastic step, well, HTML can be hosted or opened in literally anything.

It's the frame of the World Wide Web. No more whack-a-mole, cat-and-mouse game of finding unblocked links and your school blocking them!

---

## Pics

<img width="1920" height="1080" alt="GUST screenshot 1" src="https://github.com/user-attachments/assets/93db1bf0-2e4e-431e-a273-79f9229df4f4" />

<img width="1919" height="969" alt="GUST screenshot 2" src="https://github.com/user-attachments/assets/fcc15a77-dde1-4d22-bfc7-d809acfe2891" />

<img width="1920" height="973" alt="GUST screenshot 3" src="https://github.com/user-attachments/assets/c1388250-65a4-4878-9481-a2539c33079e" />

<img width="1920" height="1080" alt="GUST screenshot 4" src="https://github.com/user-attachments/assets/3d332a9f-7713-419d-9350-bbe6c104a892" />

<img width="1920" height="973" alt="GUST screenshot 5" src="https://github.com/user-attachments/assets/3254ba60-0636-4ae9-962c-7173c0b358de" />

<img width="1920" height="973" alt="GUST screenshot 6" src="https://github.com/user-attachments/assets/0914ae53-eb7c-432a-9566-55c6923818ed" />

<img width="1920" height="973" alt="GUST screenshot 7" src="https://github.com/user-attachments/assets/17fb9ac8-15c8-4881-b65f-a0dc92324256" />

---

## How it works

When you type a URL, GUST fetches the entire page through a WebAssembly HTTP client, rewrites every resource URL, injects a proxy runtime script, and renders the result in a sandboxed iframe.

It's important to note that the iframe is purely for sandboxing, and the sites you visit inside GUST have already been proxied.

In other low-quality "proxies" that present themselves as able to work without a Service Worker, an iframe is often used to simply point to another URL (e.g., `<iframe src="https://blocked-site.com">`), with no additional rewriting or proxying at all.

This fails immediately because filters can see the request to the blocked domain and block it.

Inside GUST, GUST fetches raw data through a WISP tunnel and scrubs the code to redirect every link and resource back to itself. It then injects that modified payload into the iframe as a sandboxed environment.

This ensures the proxied site can run its own scripts and styles without breaking the GUST interface or leaking your real activity to the network filter.

Here's what that looks like step by step:

<img width="1440" height="1178" alt="GUST request flow diagram" src="https://github.com/user-attachments/assets/c2cbd934-4c5f-4341-95ae-190c9f66d828" />

Every page GUST loads gets a small script injected before anything else runs.

This script intercepts virtually every way a page can try to navigate or make requests, including:

- `location.href`
- `window.open`
- Form submissions
- `XMLHttpRequest`
- `fetch`
- `WebSocket`
- `Worker`
- `EventSource`
- History API pushes
- Anchor clicks
- The Navigation API used by modern SPAs

It also spoofs `document.cookie`, `localStorage`, `sessionStorage`, and IndexedDB so pages behave as if they're on their real origin.

All network traffic also flows through a WISP WebSocket server. The WISP server acts as a TCP/TLS relay, and the destination server sees the relay's address rather than your direct connection address.

You can self-host a WISP server or use a public one, and GUST supports server switching in settings.

---

## How the SVG works

As you know, GUST was built to run in a single HTML file.

With this logic, we can split the assets to fit in their own files, being CSS and JS respectively.

Then, we use foreign objects in an `.svg` file to load the HTML inside the SVG, also utilizing the HTML schema used for SVGs.

Finally, we make sure that all content is XML-safe before being loaded, which prevents errors during JavaScript execution.

---

## Alternative formats (`alts/`)

Because GUST is completely self-contained with no Service Worker, it doesn't have to live in an `.html` file at all.

The [`alts/`](./alts/) folder packs the latest `index.html` into 30+ alternative formats using a self-extracting gzipped payload (`DecompressionStream('gzip')`).

This keeps every build byte-for-byte identical to `index.html` while shrinking most files from ~4.1 MB down to ~1.7 MB.

**Supported formats:**

- **Browser-native XML:** `.svg`, `.svgz`, `.xml`, `.xhtml`, `.xht`, `.mml` (MathML), `.rss`, `.atom`
- **HTML launchers & cloakers:** `gust-compact.html`, `.htm`, `.shtml`, `gust-blob-launcher.html`, `gust-about-blank.html`, `.hta`
- **Archives, packages & extensions:** `.webarchive` (Safari), `.epub` (EPUB 3), `.scorm.zip` (LMS), `.wgt` (W3C Widget), `.nw` (NW.js), `gust-extension/` (Chrome/Edge MV3), `.xpi` (Firefox), `.mhtml`
- **URLs, shortcuts & notebooks:** `gust-data-url.txt`, `gust-bookmarklet.txt`, `.url`, `.webloc`, `.desktop`, `.ipynb` (Jupyter), `.md`
- **Polyglots (valid as two formats at once):** `gust-polyglot.zip.html`, `gust-polyglot.gif.html`, `gust-polyglot.png.html`, `gust-polyglot.pdf.html`

See [`alts/README.md`](./alts/README.md) for usage details and platform notes.

To regenerate all formats after editing `index.html`, run:

```bash
python3 alts/build_alts.py
```

---

## Features

GUST ships with more features than a proxy arguably needs, but we wanted your proxy browser experience to be as close to your normal one as possible.

### Browser UX

- Multi-tab browsing with drag-to-reorder, mute, and tab caching
- Bookmarks bar with favicon support
- New tab page with favorites, clock, and customizable wallpaper
- Recent browser history (stored locally)
- Address bar with search engine integration (Brave, Bing)
- All expected navigation buttons
- AI assistant

### Privacy & blocking

- Built-in ad and tracker blocker with cosmetic filtering and customizable CSS filter rules
- User-agent spoofing (request headers and `navigator.userAgent`)
- WebRTC blocking to prevent IP leaks
- Cookie jar isolation per origin

### Developer tools

- Real-time request log with filtering, search, and type badges
- DOM element inspector with styles, box model, element zapping, and attributes panels
- Browser metrics panel (heap, cache, network, page performance)
- Drag-to-resize side panels, left/right panel position toggle

### File handling

- Built-in PDF viewer (PDF.js, paginated with zoom)
- Built-in image viewer (zoom, pan, download)
- Built-in video and audio players
- Built-in text/code viewer with syntax highlighting
- Range request support for video seeking
- File downloading is proxied through GUST

### Settings

- WISP server configuration with per-instance storage isolation
- Concurrent request thread controls
- Font size slider, panel width persistence
- Bookmarks bar toggle, clock format (12/24h)
- Keyboard shortcut editor
- Full reset option (for when things go wrong, which they sometimes do)
- A whole ton of options dude, just look at it yourself.

Also, TikTok works sometimes, so that's pretty cool.

---

## Getting started

### Option 1: Just open the file

Download `index.html` and open it in any modern browser.

That's it. That's the whole setup.

### Option 2: Host it

Drop `index.html` on any static host.

GitHub Pages, Vercel, Cloudflare Pages, Netlify, your university's free web hosting that's been running since 2003. They all work fine.

### Option 3: Embed it

Put it inside another HTML file as an `<iframe>`.

Works from a Blob URL. Works from a data URI (though large). Basically works from anywhere.

---

## Tech stack

| Library | Version | Purpose |
|---------|---------|---------|
| libcurl.js | latest | HTTP client (WebAssembly) |
| WISP protocol | — | WebSocket TCP tunneling |
| PDF.js | 4.2.67 | In-browser PDF rendering |
| Font Awesome | 6.5.1 | Icons |
| JetBrains Mono | — | Monospace font |
| Space Grotesk | — | UI font |
| iso-639-1 | 2.1.11 | Language codes (for the language feature that is currently broken) |

---

## Credits

| Person | What they actually did |
|--------|----------------------|
| **lanefiedler** | Built the original proxy framework and UI shell, which was built upon to become the proxy you see today |
| **dinguschan** | Redesigned the browser interface, rewrote large portions of the proxy JS, added most of the current features |
| **x8rr** | Ported GUST to SVG, bug reports, feedback, light assistance, and parts of this README |
| **Mercury Workshop** | Created the WISP protocol, the WebSocket tunneling layer that makes this all possible |
| **ading2210** | Built libcurl.js, which is curl compiled to WebAssembly (absolute clutch-up) |
| **Mozilla Foundation** | PDF.js. Honestly dude, I can't write an entire PDF handler; that's just too much, and this already exists. |

---

## Known bugs and limitations

- Some complex web features can't be fully proxied: native WebSockets from within a page, WebRTC (intentionally blockable via settings), and Service Workers inside proxied pages.
- Some links can't be followed inside GUST. For now, just drag the link to the omnibox :/.
- The language/spellcheck feature is listed in settings and labeled `[BROKEN]`. We know. It'll be fixed eventually.
- Very JavaScript-heavy SPAs may have edge cases in navigation interception.

---

<div align="center">

Made with ❤️ by Nautilus Labs

</div>
